
import time
import numpy as np

from faster_whisper import WhisperModel
from app.voice.vad_listener import VADListener


MICROPHONE_DEVICE = 1
MODEL_SIZE = "base"
WHISPER_PATH = r"E:\AI\ICEROAST\Voice\Whisper"


print("Loading Faster-Whisper...")
model = WhisperModel(
    MODEL_SIZE,
    device="cpu",
    compute_type="int8",
    download_root=WHISPER_PATH,
)
print("Whisper ready.")


def on_speech(audio):
    duration = len(audio) / 16000

    print(f"\n[ASR] Processing {duration:.2f}s of audio...")

    segments, info = model.transcribe(
        audio.astype(np.float32) / 32768.0,
        language="en",
        beam_size=3,
        vad_filter=False,
    )

    transcript = " ".join(
        segment.text.strip() for segment in segments
    ).strip()

    print(f"[ASR] Language: {info.language}")
    print(f"[ASR] Transcript: {transcript or '[EMPTY]'}")


def on_state(state):
    print(f"[VAD] {state}")


def main():
    listener = VADListener(
        on_speech=on_speech,
        on_state=on_state,
        device=MICROPHONE_DEVICE,
        aggressiveness=2,
    )

    print("\nICEROAST VAD + WHISPER TEST")
    print("Speak naturally. Pause between sentences.")
    print("Also test silence and background noise.")
    print("Press Ctrl+C to stop.\n")

    try:
        listener.start()

        while True:
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nStopping...")

    finally:
        listener.stop()


if __name__ == "__main__":
    main()
