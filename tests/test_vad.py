
import time
import numpy as np

from app.voice.vad_listener import VADListener


MICROPHONE_DEVICE = 1  # Intel microphone array


def on_speech(audio):
    duration = len(audio) / 16000
    peak = int(np.max(np.abs(audio.astype(np.int32))))
    rms = float(np.sqrt(np.mean(audio.astype(np.float32) ** 2)))

    print("\n" + "=" * 45)
    print("SPEECH SEGMENT CAPTURED")
    print(f"Duration : {duration:.2f} seconds")
    print(f"Peak     : {peak}")
    print(f"RMS      : {rms:.1f}")
    print("=" * 45)


def on_state(state):
    print(f"[VAD] {state}")


def main():
    listener = VADListener(
        on_speech=on_speech,
        on_state=on_state,
        device=MICROPHONE_DEVICE,
        aggressiveness=2,
    )

    print("\nICEROAST VAD TEST")
    print("Speak normally, pause between sentences.")
    print("Press Ctrl+C to stop.\n")

    try:
        listener.start()

        while True:
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nStopping VAD test...")

    finally:
        listener.stop()
        print("Test finished.")


if __name__ == "__main__":
    main()
