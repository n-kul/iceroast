
import time
import numpy as np
from wakeword_trainer.audio.features import FeatureExtractor

SAMPLES = 32000
BATCH_SIZE = 48

audio = np.zeros((BATCH_SIZE, SAMPLES), dtype=np.float32)

for threads in (1, 2, 4, 8):
    print(f"\nTesting {threads} ONNX threads...")

    extractor = FeatureExtractor(num_threads=threads)

    # Warm-up
    extractor.embeddings(audio[:1])

    start = time.perf_counter()
    extractor.embeddings(audio)
    elapsed = time.perf_counter() - start

    print(f"48 clips: {elapsed:.3f} seconds")
    print(f"Per clip: {elapsed / BATCH_SIZE:.4f} seconds")

    del extractor

print("\nBenchmark complete.")
