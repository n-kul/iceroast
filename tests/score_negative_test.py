
import numpy as np
from wakeword_trainer import WakeWordDetector
from wakeword_trainer.audio.io import load_audio

MODEL = r"E:\AI\ICEROAST\Voice\WakeWord\Models\Roast_v2_benchmark\roast.onnx"
AUDIO = r"E:\AI\ICEROAST\Voice\WakeWord\negative_test.wav"

SAMPLE_RATE = 16000
WINDOW_SECONDS = 2.0
HOP_SECONDS = 0.08
THRESHOLD = 0.18

detector = WakeWordDetector(
    MODEL,
    threshold=THRESHOLD,
    num_threads=2
)

audio = load_audio(AUDIO)

window_frames = 16
hop_frames = 1

print("Extracting audio features...")
features = detector.extractor.embeddings(audio)

print("Feature shape:", features.shape)
print("Scoring overlapping windows...")

windows = np.stack([
    features[start:start + window_frames]
    for start in range(
        0,
        len(features) - window_frames + 1,
        hop_frames
    )
])

scores = detector.score_features(windows)
timestamps = np.arange(len(scores)) * HOP_SECONDS

print("\nROAST V2 NEGATIVE TEST")
print("----------------------")
print("Threshold:", THRESHOLD)
print("Windows:", len(scores))
print("Duration:", round(len(audio) / SAMPLE_RATE, 2), "seconds")
print("Maximum:", round(float(np.max(scores)), 4))
print("Mean:", round(float(np.mean(scores)), 4))
print("Median:", round(float(np.median(scores)), 4))
print("95th percentile:", round(float(np.percentile(scores, 95)), 4))
print("99th percentile:", round(float(np.percentile(scores, 99)), 4))

print("\nThreshold crossings:")
for threshold in [0.05, 0.10, 0.15, 0.18, 0.20, 0.30, 0.50, 0.90]:
    count = int(np.sum(scores >= threshold))
    print(f"{threshold:.2f}: {count}/{len(scores)}")

print("\nHighest 15 scoring windows:")
for i in np.argsort(scores)[-15:][::-1]:
    print(f"{timestamps[i]:6.2f}s  score={scores[i]:.4f}")
