
import numpy as np
import soundfile as sf
from pathlib import Path
from wakeword_trainer import WakeWordDetector
from wakeword_trainer.audio.io import load_audio

MODEL = r"E:\AI\ICEROAST\Voice\WakeWord\Models\Roast_v2_benchmark\roast.onnx"
AUDIO = r"E:\AI\ICEROAST\Voice\WakeWord\negative_test.wav"
OUTPUT = Path(r"E:\AI\ICEROAST\Voice\WakeWord\FalsePositiveClips_v2")

SAMPLE_RATE = 16000
WINDOW_SECONDS = 2.0
HOP_SECONDS = 0.08
THRESHOLD = 0.18

OUTPUT.mkdir(parents=True, exist_ok=True)

detector = WakeWordDetector(
    MODEL,
    threshold=THRESHOLD,
    num_threads=2
)

audio = load_audio(AUDIO)
features = detector.extractor.embeddings(audio)

windows = np.stack([
    features[i:i + 16]
    for i in range(len(features) - 15)
])

scores = detector.score_features(windows)

# Select the 10 highest-scoring windows, avoiding near-duplicates.
selected = []

for index in np.argsort(scores)[::-1]:
    timestamp = index * HOP_SECONDS

    if all(abs(timestamp - t) >= 1.0 for t in selected):
        selected.append(timestamp)

    if len(selected) == 10:
        break

for number, timestamp in enumerate(selected, start=1):
    start = int(timestamp * SAMPLE_RATE)
    end = start + int(WINDOW_SECONDS * SAMPLE_RATE)

    clip = audio[start:end]
    path = OUTPUT / f"false_positive_{number:02d}_{timestamp:.2f}s.wav"

    sf.write(path, clip, SAMPLE_RATE)

    print(
        f"{number:02d}. {timestamp:.2f}s "
        f"score={scores[int(timestamp / HOP_SECONDS)]:.4f} "
        f"{path}"
    )

print("\nExtraction complete:", OUTPUT)
