
import os
import numpy as np
import soundfile as sf

from wakeword_trainer import WakeWordDetector

MODEL = r"E:\AI\ICEROAST\Voice\WakeWord\Models\Roast\roast.onnx"
AUDIO = r"E:\AI\ICEROAST\Voice\WakeWord\negative_test.wav"
OUTPUT = r"E:\AI\ICEROAST\Voice\WakeWord\FalsePositiveClips"

SAMPLE_RATE = 16000
WINDOW = 2 * SAMPLE_RATE
HOP = int(0.08 * SAMPLE_RATE)

os.makedirs(OUTPUT, exist_ok=True)

audio, sr = sf.read(AUDIO, dtype="float32")

detector = WakeWordDetector(
    MODEL,
    threshold=0.04,
    num_threads=2
)

results = []

print("Scanning recording...")

for start in range(0, len(audio) - WINDOW + 1, HOP):
    segment = audio[start:start + WINDOW]
    score = detector.score_audio(segment, sample_rate=sr)
    results.append((score, start, segment))

results.sort(key=lambda x: x[0], reverse=True)

print("\nExtracting highest scoring clips:")

for index, (score, start, segment) in enumerate(results[:10], 1):
    timestamp = start / SAMPLE_RATE
    filename = f"clip_{index:02d}_score_{score:.4f}_{timestamp:.2f}s.wav"
    path = os.path.join(OUTPUT, filename)

    sf.write(path, segment, SAMPLE_RATE)
    print(f"{index:02d}. {timestamp:.2f}s | score={score:.4f} | {path}")

print("\nDone. Listen to these ten clips.")
