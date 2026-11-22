
import numpy as np
from wakeword_trainer import WakeWordDetector
from wakeword_trainer.audio.io import load_audio

MODEL = r"E:\AI\ICEROAST\Voice\WakeWord\Models\Roast\roast.onnx"
AUDIO = r"E:\AI\ICEROAST\Voice\WakeWord\negative_test.wav"

SAMPLE_RATE = 16000
WINDOW_SECONDS = 2.0
HOP_SECONDS = 0.08

detector = WakeWordDetector(
    MODEL,
    threshold=0.04,
    num_threads=2
)

audio = load_audio(AUDIO)

window = int(WINDOW_SECONDS * SAMPLE_RATE)
hop = int(HOP_SECONDS * SAMPLE_RATE)

scores = []
timestamps = []

print("Evaluating raw audio windows...")

for start in range(0, len(audio) - window + 1, hop):
    segment = audio[start:start + window]
    score = detector.score_audio(segment)

    scores.append(score)
    timestamps.append(start / SAMPLE_RATE)

scores = np.asarray(scores)

print("\nLIVE-EQUIVALENT NEGATIVE TEST")
print("-----------------------------")
print("Windows:", len(scores))
print("Duration:", len(audio) / SAMPLE_RATE)
print("Maximum:", round(float(np.max(scores)), 4))
print("Mean:", round(float(np.mean(scores)), 4))
print("Median:", round(float(np.median(scores)), 4))
print("95th percentile:", round(float(np.percentile(scores, 95)), 4))
print("99th percentile:", round(float(np.percentile(scores, 99)), 4))

print("\nThreshold crossings:")
for threshold in [0.04, 0.1, 0.3, 0.5, 0.7, 0.9, 0.99]:
    count = int(np.sum(scores >= threshold))
    print(f"{threshold:.2f}: {count}/{len(scores)}")

print("\nHighest 15 scoring windows:")
for i in np.argsort(scores)[-15:][::-1]:
    print(f"{timestamps[i]:6.2f}s  score={scores[i]:.4f}")
