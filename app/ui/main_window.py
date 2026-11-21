from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QScrollArea,
    QFrame, QSizePolicy, QListWidget, QListWidgetItem,
)

from app.llm.ollama_client import OllamaClient
from app.database.database import Database
from app.core.system_prompt import SYSTEM_PROMPT
from app.ui.project_workspace import ProjectWorkspace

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

        self.setWindowTitle("ICEROAST")
        self.resize(1200, 760)
        self.setup_ui()
        self.initialize_conversation()
        self.check_connection()
    def open_project_workspace(self):
        if self.project_window is None:
            self.project_window = ProjectWorkspace()

        self.project_window.show()
        self.project_window.raise_()
        self.project_window.activateWindow()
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
            self.status.setText("● LOCAL MODEL CONNECTED")
        else:
            self.status.setText("● OLLAMA UNAVAILABLE")

    # Message generation

    def send_message(self):
        text = self.message_input.text().strip()
        if not text:
            return
        if self.worker and self.worker.isRunning():
            return
        if not self.active_conversation_id:
            self.new_conversation()

        self.messages.append({"role": "user", "content": text})
        self.db.add_message(self.active_conversation_id, "user", text)
        self.add_message("You", text)
        self.message_input.clear()
        self.current_response = ""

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
        self.current_card.set_content(self.current_response)
        self.scroll_to_bottom()

    def response_completed(self, response):
        self.current_card.set_content(response, markdown=True)
        self.messages.append({"role": "assistant", "content": response})
        self.db.add_message(
            self.active_conversation_id,
            "assistant",
            response,
        )
        self.finish_generation()

    def response_failed(self, error):
        self.current_card.set_content(f"Error: {error}")
        self.finish_generation()

    def finish_generation(self):
        self.processing.clear()
        self.set_chat_controls_enabled(True)
        self.message_input.setFocus()
        self.scroll_to_bottom()
        self.refresh_history()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.wait(3000)
        event.accept()
