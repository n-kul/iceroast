
import time
import numpy as np
import sounddevice as sd

from wakeword_trainer import WakeWordDetector, StreamingDetector


MODEL_PATH = r"E:\AI\ICEROAST\Voice\WakeWord\Models\Roast\roast.onnx"

# Previously verified microphone device
MICROPHONE_DEVICE = 1

SAMPLE_RATE = 16000
BLOCK_SIZE = 1280  # 80 ms at 16 kHz

THRESHOLD = 0.04


def main():
    print("Loading Roast wake-word model...")

    detector = WakeWordDetector(
        MODEL_PATH,
        threshold=THRESHOLD,
        num_threads=2
    )

    streaming = StreamingDetector(
        detector,
        hop_seconds=0.08
    )

    print("Model loaded.")
    print(f"Threshold: {detector.threshold}")
    print("\nListening. Say 'Roast' clearly.")
    print("Press Ctrl+C to stop.\n")

    last_detection = 0
    cooldown = 2.0

    def audio_callback(indata, frames, time_info, status):
        nonlocal last_detection

        if status:
            print("Audio status:", status)

        # Convert float microphone samples to int16
        samples = np.clip(
            indata[:, 0] * 32767,
            -32768,
            32767
        ).astype(np.int16)

        score = streaming.push(samples)

        if score is None:
            return

        now = time.monotonic()

        if score >= detector.threshold and now - last_detection >= cooldown:
            last_detection = now
            print(f"\nROAST DETECTED! Score: {score:.4f}")
        elif score >= detector.threshold:
            print(f"Detection suppressed by cooldown. Score: {score:.4f}")

    try:
        with sd.InputStream(
            device=MICROPHONE_DEVICE,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=BLOCK_SIZE,
            callback=audio_callback
        ):
            while True:
                time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nStopped listening.")


if __name__ == "__main__":
    main()
