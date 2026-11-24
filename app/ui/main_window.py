from PySide6.QtCore import QThread, Signal, Qt, QObject
import re
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QScrollArea,
    QFrame, QSizePolicy, QListWidget, QListWidgetItem,
)

from app.llm.ollama_client import OllamaClient
from app.database.database import Database
from app.core.system_prompt import SYSTEM_PROMPT
from app.ui.project_workspace import ProjectWorkspace
from app.voice.vad_listener import VADListener
from app.voice.asr_worker import ASRWorker
from app.voice.segment_aggregator import SegmentAggregator
from app.voice.tts_worker import TTSWorker


class VoiceSignals(QObject):
    transcript_received = Signal(str)
    state_changed = Signal(str)


class ChatWorker(QThread):
    token_received = Signal(str)
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, client, messages):
        super().__init__()
        self.client = client
        self.messages = messages

    def run(self):
        result = ""
        try:
            for token in self.client.chat_stream(self.messages):
                result += token
                self.token_received.emit(token)
            print(
                f"[DEBUG ChatWorker] "
                f"Characters: {len(result)}, "
                f"Response: {result!r}"
            )
            self.completed.emit(result)
        except Exception as error:
            self.failed.emit(str(error))


class MessageCard(QFrame):
    def __init__(self, sender, content=""):
        super().__init__()
        self.sender = sender
        self.content = content
        self.setObjectName("messageCard")
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        self.heading = QLabel(sender.upper())
        self.heading.setObjectName("messageHeading")

        self.body = QLabel()
        self.body.setObjectName("messageBody")
        self.body.setWordWrap(True)
        self.body.setTextFormat(Qt.TextFormat.PlainText)
        self.body.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.body.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )

        layout.addWidget(self.heading)
        layout.addWidget(self.body)
        self.set_content(content)

    def set_content(self, content, markdown=False):
        self.content = content
        self.body.setTextFormat(
            Qt.TextFormat.MarkdownText
            if markdown else Qt.TextFormat.PlainText
        )
        self.body.setText(content)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project_window = None
        self.client = OllamaClient()
        self.db = Database()
        self.messages = []
        self.active_conversation_id = None
        self.worker = None
        self.current_card = None
        self.current_response = ""
        self.speech_buffer = ""

        # Voice system
        self.voice_enabled = False
        self.vad_listener = None
        self.asr_worker = None
        self.segment_aggregator = None
        self.voice_signals = VoiceSignals()
        self.voice_signals.transcript_received.connect(
            self.submit_user_message
        )
        self.voice_signals.state_changed.connect(
            self.update_voice_status
        )

        # Piper text-to-speech worker.
        self.tts_worker = None
        self.voice_paused_for_tts = False

        self.setWindowTitle("ICEROAST")
        self.resize(1200, 760)
        self.setup_ui()
        self.initialize_conversation()
        self.check_connection()
        self.initialize_tts()
    def initialize_tts(self):
        """Start Piper in the background and keep its voice model loaded."""
        try:
            self.tts_worker = TTSWorker()
            self.tts_worker.state_changed.connect(self.on_tts_state)
            self.tts_worker.error_occurred.connect(self.on_tts_error)
            self.tts_worker.response_started.connect(self.pause_voice_for_tts)
            self.tts_worker.response_finished.connect(self.resume_voice_after_tts)
            self.tts_worker.start()
        except Exception as exc:
            self.tts_worker = None
            print(f"[ICEROAST TTS] Could not start Piper: {exc}")

    def on_tts_state(self, state):
        print(f"[ICEROAST TTS] {state}")

    def on_tts_error(self, error):
        print(f"[ICEROAST TTS] Error: {error}")
        self.processing.setText(f"TTS error: {error}")

    @staticmethod
    def prepare_speech_text(text):
        """Remove common Markdown formatting and code before speaking."""
        text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
        text = re.sub(r"`([^`]*)`", r"\1", text)
        text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", text)
        text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.MULTILINE)
        text = re.sub(r"[*_~]{1,3}", "", text)
        text = re.sub(r"^\s*[-+*]\s+", "", text, flags=re.MULTILINE)
        text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.MULTILINE)
        return re.sub(r"\s+", " ", text).strip()

    def queue_complete_speech_sentences(self, final=False):
        """Queue complete sentences as soon as they arrive from Ollama."""
        if not self.tts_worker:
            self.speech_buffer = ""
            return

        while True:
            match = re.search(r"""[.!?]["')\]]*\s+""", self.speech_buffer)
            if not match:
                break
            sentence = self.speech_buffer[:match.end()].strip()
            self.speech_buffer = self.speech_buffer[match.end():]
            speech_text = self.prepare_speech_text(sentence)
            if speech_text:
                self.tts_worker.speak(speech_text)

        if final and self.speech_buffer.strip():
            speech_text = self.prepare_speech_text(self.speech_buffer)
            self.speech_buffer = ""
            if speech_text:
                self.tts_worker.speak(speech_text)

    def pause_voice_for_tts(self):
        """Stop mic capture during playback to prevent the assistant hearing itself."""
        if not self.voice_enabled or self.voice_paused_for_tts:
            return

        self.voice_paused_for_tts = True

        if self.vad_listener:
            self.vad_listener.stop()
            self.vad_listener = None

        if self.segment_aggregator:
            self.segment_aggregator.stop()
            self.segment_aggregator = None

        self.update_voice_status("Paused for speech")

    def resume_voice_after_tts(self):
        """Restart microphone capture after playback, if voice mode is enabled."""
        if not self.voice_paused_for_tts:
            return

        self.voice_paused_for_tts = False
        if not self.voice_enabled:
            return

        try:
            self.segment_aggregator = SegmentAggregator(
                on_utterance=self.asr_worker.submit,
                merge_gap=1.2,
                max_duration=20.0,
            )
            self.segment_aggregator.start()

            self.vad_listener = VADListener(
                on_speech=self.segment_aggregator.submit,
                on_state=self.on_voice_state,
                device=1,
                aggressiveness=2,
            )
            self.vad_listener.start()
            self.update_voice_status("Listening")
        except Exception as exc:
            self.update_voice_status("Error")
            self.processing.setText(f"Voice resume error: {exc}")

    def open_project_workspace(self):
        if self.project_window is None:
            self.project_window = ProjectWorkspace()

        self.project_window.show()
        self.project_window.raise_()
        self.project_window.activateWindow()


    def on_voice_transcript(self, result):
        text = result.get("text", "").strip()
        if not text:
            return

        print(f"[ICEROAST Voice] Recognized: {text}")
        self.voice_signals.transcript_received.emit(text)

    def on_voice_state(self, state):
        self.voice_signals.state_changed.emit(state)

    def update_voice_status(self, state):
        self.voice_status.setText(f"VOICE: {state.upper()}")

    def toggle_voice(self, checked):
        if checked:
            self.enable_voice()
        else:
            self.disable_voice()

    def enable_voice(self):
        try:
            # Load Whisper once and keep it resident while voice is disabled.
            if self.asr_worker is None:
                self.asr_worker = ASRWorker(
                    on_transcript=self.on_voice_transcript,
                    on_state=self.on_voice_state,
                )
                self.asr_worker.start()

            self.segment_aggregator = SegmentAggregator(
                on_utterance=self.asr_worker.submit,
                merge_gap=1.2,
                max_duration=20.0,
            )
            self.segment_aggregator.start()

            self.vad_listener = VADListener(
                on_speech=self.segment_aggregator.submit,
                on_state=self.on_voice_state,
                device=1,
                aggressiveness=2,
            )
            self.vad_listener.start()

            self.voice_enabled = True
            self.voice_button.setText("Disable Voice")
            self.update_voice_status("Starting")

        except Exception as exc:
            self.voice_enabled = False

            if self.vad_listener:
                self.vad_listener.stop()
                self.vad_listener = None

            if self.segment_aggregator:
                self.segment_aggregator.stop()
                self.segment_aggregator = None

            self.voice_button.setChecked(False)
            self.voice_button.setText("Enable Voice")
            self.update_voice_status("Error")
            self.processing.setText(f"Voice error: {exc}")

    def disable_voice(self):
        self.voice_enabled = False

        if self.vad_listener:
            self.vad_listener.stop()
            self.vad_listener = None

        if self.segment_aggregator:
            self.segment_aggregator.stop()
            self.segment_aggregator = None

        self.voice_button.setText("Enable Voice")
        self.update_voice_status("Disabled")


    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(14)

        # Left sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(245)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 16, 12, 12)
        sidebar_layout.setSpacing(12)

        sidebar_title = QLabel("ICEROAST")
        sidebar_title.setObjectName("appTitle")
        sidebar_subtitle = QLabel("ENGINEERING COMPANION")
        sidebar_subtitle.setObjectName("subtitle")
        sidebar_layout.addWidget(sidebar_title)
        sidebar_layout.addWidget(sidebar_subtitle)

        self.new_chat_button = QPushButton("+ New Chat")
        self.new_chat_button.clicked.connect(self.new_conversation)
        sidebar_layout.addWidget(self.new_chat_button)
        self.projects_button = QPushButton("Engineering Projects")
        self.projects_button.clicked.connect(self.open_project_workspace)
        sidebar_layout.addWidget(self.projects_button)

        self.voice_button = QPushButton("Enable Voice")
        self.voice_button.setCheckable(True)
        self.voice_button.clicked.connect(self.toggle_voice)
        sidebar_layout.addWidget(self.voice_button)

        self.voice_status = QLabel("VOICE: DISABLED")
        self.voice_status.setObjectName("voiceStatus")
        sidebar_layout.addWidget(self.voice_status)
        history_label = QLabel("RECENT CONVERSATIONS")
        history_label.setObjectName("historyLabel")
        sidebar_layout.addWidget(history_label)

        self.history_list = QListWidget()
        self.history_list.setObjectName("historyList")
        self.history_list.itemClicked.connect(self.select_conversation)
        sidebar_layout.addWidget(self.history_list, 1)
        root.addWidget(sidebar)

        # Right chat panel
        chat_panel = QWidget()
        chat_layout = QVBoxLayout(chat_panel)
        chat_layout.setContentsMargins(4, 0, 4, 0)
        chat_layout.setSpacing(14)

        header = QHBoxLayout()
        self.chat_title = QLabel("New Conversation")
        self.chat_title.setObjectName("chatTitle")
        self.status = QLabel("Checking Ollama...")
        self.status.setObjectName("status")
        header.addWidget(self.chat_title)
        header.addStretch()
        header.addWidget(self.status)
        chat_layout.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(8, 8, 8, 8)
        self.chat_layout.setSpacing(14)
        self.chat_layout.addStretch()
        self.scroll.setWidget(self.chat_container)
        chat_layout.addWidget(self.scroll, 1)

        self.processing = QLabel("")
        self.processing.setObjectName("processing")
        chat_layout.addWidget(self.processing)
        input_layout = QHBoxLayout()
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Message ICEROAST...")
        self.message_input.returnPressed.connect(self.send_message)
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_message)
        input_layout.addWidget(self.message_input, 1)
        input_layout.addWidget(self.send_button)
        chat_layout.addLayout(input_layout)

        root.addWidget(chat_panel, 1)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #101116;
                color: #e7e9ee;
                font-family: Segoe UI;
            }
            QFrame#sidebar {
                background-color: #15171e;
                border: 1px solid #30343d;
                border-radius: 14px;
            }
            QLabel#appTitle {
                font-size: 23px;
                font-weight: bold;
            }
            QLabel#subtitle {
                color: #858b98;
                font-size: 9px;
                letter-spacing: 2px;
            }
            QLabel#chatTitle {
                font-size: 17px;
                font-weight: bold;
            }
            QLabel#historyLabel {
                color: #858b98;
                font-size: 10px;
                font-weight: bold;
                padding-top: 10px;
            }
            QLabel#status {
                color: #4ade80;
                font-size: 11px;
            }
            QLabel#processing {
                color: #e99553;
                padding-left: 12px;
            }
            QLabel#voiceStatus {
                color: #858b98;
                font-size: 10px;
                font-weight: bold;
                padding: 5px;
            }
            QScrollArea {
                background: #15171e;
                border: 1px solid #30343d;
                border-radius: 14px;
            }
            QFrame#messageCard {
                background: #20232b;
                border: 1px solid #343946;
                border-radius: 12px;
            }
            QLabel#messageHeading {
                color: #e99553;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
            }
            QLabel#messageBody {
                background: transparent;
                color: #e7e9ee;
                font-size: 14px;
                padding: 0px;
            }
            QListWidget#historyList {
                background: transparent;
                border: none;
                outline: none;
                color: #c8cbd3;
                font-size: 12px;
            }
            QListWidget#historyList::item {
                padding: 11px 8px;
                border-radius: 7px;
                margin-bottom: 3px;
            }
            QListWidget#historyList::item:hover {
                background: #252832;
            }
            QListWidget#historyList::item:selected {
                background: #34303a;
                color: #ffffff;
                border-left: 3px solid #df7d35;
            }
            QLineEdit {
                background: #20232b;
                border: 1px solid #383d48;
                border-radius: 10px;
                padding: 14px;
                color: white;
                font-size: 14px;
            }
            QPushButton {
                background: #df7d35;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 13px 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #ed9149;
            }
            QPushButton:disabled {
                background: #55545a;
            }
        """)

    # Conversation and database management

    def initialize_conversation(self):
        conversations = self.db.list_conversations()
        if conversations:
            self.active_conversation_id = conversations[0]["id"]
            self.load_conversation(self.active_conversation_id)
        else:
            self.new_conversation()
        self.refresh_history()

    def clear_chat_display(self):
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def load_conversation(self, conversation_id):
        self.active_conversation_id = conversation_id
        self.clear_chat_display()
        stored_messages = self.db.get_messages(conversation_id)
        self.messages = []

        for message in stored_messages:
            role = message["role"]
            content = message["content"]
            self.messages.append({"role": role, "content": content})

            if role == "user":
                self.add_message("You", content)
            elif role == "assistant":
                self.add_message("ICEROAST", content, markdown=True)

        self.update_chat_title()
        self.refresh_history()
        self.scroll_to_bottom()

    def new_conversation(self):
        if self.worker and self.worker.isRunning():
            return

        self.active_conversation_id = self.db.create_conversation()
        self.messages = []
        self.clear_chat_display()
        self.processing.clear()
        self.message_input.clear()
        self.update_chat_title()
        self.refresh_history()
        self.message_input.setFocus()

    def refresh_history(self):
        self.history_list.clear()
        conversations = self.db.list_conversations()

        for conversation in conversations:
            item = QListWidgetItem(conversation["title"])
            item.setData(
                Qt.ItemDataRole.UserRole,
                conversation["id"],
            )
            self.history_list.addItem(item)
            if conversation["id"] == self.active_conversation_id:
                self.history_list.setCurrentItem(item)

        self.update_chat_title()

    def update_chat_title(self):
        for conversation in self.db.list_conversations():
            if conversation["id"] == self.active_conversation_id:
                self.chat_title.setText(conversation["title"])
                return
        self.chat_title.setText("New Conversation")

    def select_conversation(self, item):
        if self.worker and self.worker.isRunning():
            return
        conversation_id = item.data(Qt.ItemDataRole.UserRole)
        if conversation_id != self.active_conversation_id:
            self.load_conversation(conversation_id)

    def set_chat_controls_enabled(self, enabled):
        self.send_button.setEnabled(enabled)
        self.message_input.setEnabled(enabled)
        self.new_chat_button.setEnabled(enabled)
        self.history_list.setEnabled(enabled)

    # Chat UI

    def add_message(self, sender, content="", markdown=False):
        card = MessageCard(sender, content)
        if markdown:
            card.set_content(content, markdown=True)
        self.chat_layout.insertWidget(
            self.chat_layout.count() - 1,
            card,
        )
        self.scroll_to_bottom()
        return card

    def scroll_to_bottom(self):
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def check_connection(self):
        if self.client.is_available():
            self.status.setText("â— LOCAL MODEL CONNECTED")
        else:
            self.status.setText("â— OLLAMA UNAVAILABLE")

    # Message generation

    def send_message(self):
        text = self.message_input.text().strip()
        self.message_input.clear()
        self.submit_user_message(text)

    def submit_user_message(self, text):
        text = text.strip()

        if not text:
            return

        if self.worker and self.worker.isRunning():
            return

        if not self.active_conversation_id:
            self.new_conversation()

        self.messages.append({"role": "user", "content": text})
        self.db.add_message(self.active_conversation_id, "user", text)
        self.add_message("You", text)

        self.current_response = ""
        self.speech_buffer = ""
        if self.tts_worker:
            self.tts_worker.begin_response()
        self.current_card = self.add_message("ICEROAST", "Thinking...")
        self.processing.setText("Generating response...")
        self.set_chat_controls_enabled(False)
        self.refresh_history()

        model_messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *self.messages,
        ]

        self.worker = ChatWorker(self.client, model_messages)
        self.worker.token_received.connect(self.receive_token)
        self.worker.completed.connect(self.response_completed)
        self.worker.failed.connect(self.response_failed)
        self.worker.start()

    def receive_token(self, token):
        self.current_response += token
        self.speech_buffer += token
        self.queue_complete_speech_sentences()
        print(
            f"[DEBUG GUI] Received total: "
            f"{len(self.current_response)} characters"
        )
        self.current_card.set_content(self.current_response)
        self.scroll_to_bottom()

    def response_completed(self, response):
        print(
            f"[DEBUG COMPLETED] "
            f"Characters: {len(response)}, "
            f"Response: {response!r}"
        )
        self.current_card.set_content(response, markdown=True)
        self.queue_complete_speech_sentences(final=True)
        if self.tts_worker:
            self.tts_worker.end_response()
        self.messages.append({"role": "assistant", "content": response})
        self.db.add_message(
            self.active_conversation_id,
            "assistant",
            response,
        )
        self.finish_generation()

    def response_failed(self, error):
        self.current_card.set_content(f"Error: {error}")
        self.speech_buffer = ""
        if self.tts_worker:
            self.tts_worker.end_response()
        self.finish_generation()

    def finish_generation(self):
        self.processing.clear()
        self.set_chat_controls_enabled(True)
        self.message_input.setFocus()
        self.scroll_to_bottom()
        self.refresh_history()

    def closeEvent(self, event):
        if self.voice_enabled:
            self.disable_voice()
        if self.worker and self.worker.isRunning():
            self.worker.wait(3000)
        if self.tts_worker:
            self.tts_worker.shutdown()
        if self.asr_worker and self.asr_worker.isRunning():
            self.asr_worker.stop()
        event.accept()
