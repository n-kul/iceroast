
import csv
import queue
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import sounddevice as sd

from wakeword_trainer import WakeWordDetector, StreamingDetector


# V2 configuration
MODEL_PATH = (
    r"E:\AI\ICEROAST\Voice\WakeWord\Models"
    r"\Roast_v2_benchmark\roast.onnx"
)

MICROPHONE_DEVICE = 1
SAMPLE_RATE = 16000
BLOCK_SIZE = 1280

THRESHOLD = 0.18
COOLDOWN = 2.0

LOG_DIR = Path(r"E:\AI\ICEROAST\Voice\WakeWord\Evaluation")


def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    print("\nICEROAST WAKE-WORD EVALUATION")
    print("=============================")

    phase = input(
        "Test phase (negative / positive): "
    ).strip().lower()

    if phase not in ("negative", "positive"):
        print("Invalid phase.")
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOG_DIR / f"{phase}_{timestamp}.csv"

    print("\nLoading Roast V2...")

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
    print("Model:", MODEL_PATH)
    print("Threshold:", detector.threshold)
    print("Phase:", phase)
    print("Microphone:", MICROPHONE_DEVICE)
    print("Cooldown:", COOLDOWN, "seconds")
    print("\nPress Ctrl+C to stop.\n")

    score_queue = queue.Queue(maxsize=10000)
    status_queue = queue.Queue()

    dropped_records = 0

    def audio_callback(indata, frames, time_info, status):
        nonlocal dropped_records

        if status:
            try:
                status_queue.put_nowait(str(status))
            except queue.Full:
                pass

        samples = np.clip(
            indata[:, 0] * 32767,
            -32768,
            32767
        ).astype(np.int16)

        score = streaming.push(samples)

        if score is None:
            return

        try:
            score_queue.put_nowait(
                (time.monotonic(), float(score))
            )
        except queue.Full:
            dropped_records += 1

    start_time = time.monotonic()
    last_detection = 0.0

    total_scores = 0
    detections = 0
    suppressed = 0

    print("Opening microphone...")

    try:
        with open(log_path, "w", newline="", encoding="utf-8") as csv_file:

            writer = csv.writer(csv_file)

            writer.writerow([
                "elapsed_seconds",
                "score",
                "threshold",
                "event"
            ])

            with sd.InputStream(
                device=MICROPHONE_DEVICE,
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=BLOCK_SIZE,
                callback=audio_callback
            ):

                print("Listening continuously...\n")

                while True:
                    try:
                        event_time, score = score_queue.get(
                            timeout=0.1
                        )
                    except queue.Empty:
                        while not status_queue.empty():
                            print(
                                "Audio status:",
                                status_queue.get_nowait()
                            )
                        continue

                    elapsed = event_time - start_time
                    total_scores += 1

                    event = ""

                    if score >= detector.threshold:

                        if event_time - last_detection >= COOLDOWN:
                            last_detection = event_time
                            detections += 1
                            event = "DETECTION"

                            print(
                                f"[{elapsed:8.2f}s] "
                                f"ROAST DETECTED "
                                f"score={score:.4f}"
                            )

                        else:
                            suppressed += 1
                            event = "SUPPRESSED"

                    writer.writerow([
                        round(elapsed, 3),
                        round(score, 6),
                        detector.threshold,
                        event
                    ])

                    if total_scores % 100 == 0:
                        csv_file.flush()

    except KeyboardInterrupt:
        print("\n\nEvaluation stopped.")

    except Exception as error:
        print("\nEvaluation error:", error)

    finally:
        duration = time.monotonic() - start_time
        hours = duration / 3600

        false_activation_rate = (
            detections / hours if hours > 0 else 0
        )

        print("\nEVALUATION SUMMARY")
        print("==================")
        print("Phase:", phase)
        print("Duration:", round(duration, 2), "seconds")
        print("Scores recorded:", total_scores)
        print("Detections:", detections)
        print("Cooldown-suppressed scores:", suppressed)
        print("Dropped records:", dropped_records)

        if phase == "negative":
            print(
                "False activations/hour:",
                round(false_activation_rate, 2)
            )
        else:
            print(
                "Candidate detections recorded:",
                detections
            )
            print(
                "Note: Wake-word recall requires a separately "
                "counted number of spoken trials."
            )

        print("\nCSV log:", log_path)


if __name__ == "__main__":
    main()
