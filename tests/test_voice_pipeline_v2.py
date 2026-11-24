
import time

from app.voice.vad_listener import VADListener
from app.voice.asr_worker import ASRWorker
from app.voice.segment_aggregator import SegmentAggregator


MICROPHONE_DEVICE = 1


def on_transcript(result):
    print("\n" + "=" * 55)
    print("FINAL UTTERANCE TRANSCRIPT")
    print(f"Text           : {result['text']}")
    print(f"Duration       : {result['duration']:.2f}s")
    print(f"Average logprob: {result['avg_logprob']}")
    print(f"No-speech prob : {result['no_speech_prob']}")
    print("=" * 55)


def main():
    asr = ASRWorker(
        on_transcript=on_transcript,
        model_size="base",
    )

    aggregator = SegmentAggregator(
        on_utterance=asr.submit,
        merge_gap=1.2,
        max_duration=20.0,
    )

    vad = VADListener(
        on_speech=aggregator.submit,
        device=MICROPHONE_DEVICE,
        aggressiveness=2,
    )

    print("\nICEROAST AGGREGATED VOICE PIPELINE")
    print("Speak a sentence, pause briefly, then continue.")
    print("Try pauses shorter and longer than 1.2 seconds.")
    print("Press Ctrl+C to stop.\n")

    try:
        asr.start()

        while asr.thread.is_alive() and asr.model is None:
            time.sleep(0.2)

        if asr.model is None:
            raise RuntimeError("Whisper failed to initialize.")

        aggregator.start()
        vad.start()

        while True:
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nStopping pipeline...")

    finally:
        vad.stop()
        aggregator.stop()

        print("Waiting for ASR queue...")
        asr.audio_queue.join()
        asr.stop()

        print(f"Aggregated utterances: {aggregator.utterance_count}")
        print(f"Dropped VAD segments: {aggregator.dropped_segments}")
        print(f"Dropped ASR segments: {asr.dropped_segments}")
        print("Pipeline stopped.")


if __name__ == "__main__":
    main()
