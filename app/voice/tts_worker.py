import io
import queue
import threading
import wave

import sounddevice as sd
import soundfile as sf
from PySide6.QtCore import QThread, Signal
from piper import PiperVoice


class TTSWorker(QThread):
    """Persistent Piper worker accepting sentence-sized streaming chunks."""

    state_changed = Signal(str)
    error_occurred = Signal(str)
    response_started = Signal()
    response_finished = Signal()
    speech_started = Signal(str)
    speech_finished = Signal(str)

    def __init__(
        self,
        model_path=r"E:\AI\ICEROAST\Voice\Piper\en_US-lessac-medium.onnx",
        output_device=None,
        parent=None,
    ):
        super().__init__(parent)
        self.model_path = model_path
        self.output_device = output_device
        self._queue = queue.Queue()
        self._shutdown = threading.Event()
        self._lock = threading.RLock()
        self._voice = None
        self._response_active = False
        self._response_announced = False
        self._playing = False

    def run(self):
        try:
            self.state_changed.emit("Loading Piper voice")
            self._voice = PiperVoice.load(self.model_path)
            self.state_changed.emit("TTS ready")

            while not self._shutdown.is_set():
                try:
                    text = self._queue.get(timeout=0.1)
                except queue.Empty:
                    self._finish_response_if_ready()
                    continue

                try:
                    with self._lock:
                        self._playing = True
                    if text is None or self._shutdown.is_set():
                        break

                    self.state_changed.emit("Generating speech")
                    buffer = io.BytesIO()
                    with wave.open(buffer, "wb") as wav_file:
                        self._voice.synthesize_wav(text, wav_file)

                    buffer.seek(0)
                    audio, sample_rate = sf.read(buffer, dtype="float32")
                    if self._shutdown.is_set():
                        break

                    self.speech_started.emit(text)
                    self.state_changed.emit("Speaking")
                    with self._lock:
                        if self._shutdown.is_set():
                            break
                        sd.play(audio, sample_rate, device=self.output_device)

                    sd.wait()
                    if not self._shutdown.is_set():
                        self.speech_finished.emit(text)
                        self.state_changed.emit("TTS ready")

                except Exception as exc:
                    self.error_occurred.emit(str(exc))
                    self.state_changed.emit("TTS error")
                finally:
                    with self._lock:
                        self._playing = False
                    self._queue.task_done()

                self._finish_response_if_ready()

        except Exception as exc:
            self.error_occurred.emit(str(exc))
            self.state_changed.emit("TTS unavailable")
        finally:
            try:
                sd.stop()
            except Exception:
                pass
            self._voice = None
            self.state_changed.emit("TTS stopped")

    def begin_response(self):
        if self._shutdown.is_set() or not self.isRunning():
            return False
        with self._lock:
            self._response_active = True
            self._response_announced = True
        self.response_started.emit()
        return True

    def speak(self, text):
        text = str(text).strip()
        if not text or self._shutdown.is_set() or not self.isRunning():
            return False
        self._queue.put(text)
        return True

    def end_response(self):
        with self._lock:
            self._response_active = False
        self._finish_response_if_ready()

    def _finish_response_if_ready(self):
        emit_finished = False
        with self._lock:
            if (self._response_announced and not self._response_active
                    and not self._playing and self._queue.empty()):
                self._response_announced = False
                emit_finished = True
        if emit_finished:
            self.response_finished.emit()
            self.state_changed.emit("TTS ready")

    def interrupt(self, clear_pending=True):
        if clear_pending:
            with self._lock:
                self._response_active = False
                self._response_announced = False
            while True:
                try:
                    self._queue.get_nowait()
                    self._queue.task_done()
                except queue.Empty:
                    break
        try:
            sd.stop()
        except Exception as exc:
            self.error_occurred.emit(str(exc))
        self.state_changed.emit("Speech interrupted")

    def shutdown(self, timeout=5000):
        self._shutdown.set()
        with self._lock:
            self._response_active = False
            self._response_announced = False
        try:
            sd.stop()
        except Exception:
            pass
        while True:
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                break
        if self.isRunning():
            self.wait(timeout)
