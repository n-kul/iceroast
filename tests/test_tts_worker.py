import sys

from PySide6.QtCore import QCoreApplication, QTimer

from app.voice.tts_worker import TTSWorker


app = QCoreApplication(sys.argv)

tts = TTSWorker()


def on_state(state):
    print(f"[STATE] {state}")


def on_error(error):
    print(f"[ERROR] {error}")


def on_started(text):
    print(f"[SPEAKING] {text}")


def on_finished(text):
    print("[FINISHED] Playback complete.")
    QTimer.singleShot(500, app.quit)


tts.state_changed.connect(on_state)
tts.error_occurred.connect(on_error)
tts.speech_started.connect(on_started)
tts.speech_finished.connect(on_finished)

print("Starting TTS worker...")
tts.start()


def queue_test():
    if tts.isRunning():
        print("Queueing test speech...")
        tts.speak(
            "ICEROAST text to speech is working. "
            "The local Piper voice is ready."
        )


QTimer.singleShot(1500, queue_test)

# Safety timeout: exit after 30 seconds if something goes wrong.
QTimer.singleShot(30000, app.quit)

app.exec()

print("Shutting down TTS...")
tts.shutdown()

print("Test complete.")