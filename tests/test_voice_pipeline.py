
import time

from app.voice.vad_listener import VADListener
from app.voice.asr_worker import ASRWorker


MICROPHONE_DEVICE = 1


def on_transcript(result):
    print("\n" + "=" * 50)
    print("TRANSCRIPTION RESULT")
    print(f"Text           : {result['text']}")
    print(f"Duration       : {result['duration']:.2f}s")
    print(f"Language       : {result['language']}")
    print(f"Average logprob: {result['avg_logprob']}")
    print(f"No-speech prob : {result['no_speech_prob']}")
    print("=" * 50)


def on_asr_state(state):
    print(f"[ASR] {state}")


def on_vad_state(state):
    print(f"[VAD] {state}")


def main():
    asr = ASRWorker(
        on_transcript=on_transcript,
        on_state=on_asr_state,
        model_size="base",
    )

    vad = VADListener(
        on_speech=asr.submit,
        on_state=on_vad_state,
        device=MICROPHONE_DEVICE,
        aggressiveness=2,
    )

    print("\nICEROAST VOICE PIPELINE TEST")
    print("Speak naturally and pause between sentences.")
    print("Try a few engineering questions.")
    print("Press Ctrl+C to stop.\n")

    try:
        # Start ASR first so the queue is ready.
        asr.start()

        # Wait for Whisper to finish loading.
        while asr.thread.is_alive() and asr.model is None:
            time.sleep(0.2)

        if asr.model is None:
            raise RuntimeError("Whisper failed to initialize.")

        vad.start()

        while True:
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nStopping voice pipeline...")

    finally:
        vad.stop()

        # Finish queued transcriptions before stopping ASR.
        print("Waiting for pending transcriptions...")
        asr.audio_queue.join()

        asr.stop()
        print(f"Dropped ASR segments: {asr.dropped_segments}")
        print("Voice pipeline stopped.")


if __name__ == "__main__":
    main()
