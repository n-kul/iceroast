
from pathlib import Path
import soundfile as sf
import numpy as np

ROOT = Path(r"E:\AI\ICEROAST\Voice\WakeWord")

def audit(folder_name):
    folder = ROOT / folder_name
    files = sorted(folder.glob("*.wav"))

    print(f"\n{folder_name.upper()} RECORDINGS")
    print("=" * 45)
    print(f"Files found: {len(files)}")

    total_duration = 0
    errors = 0

    for file in files:
        try:
            audio, sr = sf.read(file, dtype="float32")
            duration = len(audio) / sr
            peak = float(np.max(np.abs(audio)))
            rms = float(np.sqrt(np.mean(audio ** 2)))

            total_duration += duration

            if sr != 16000 or audio.ndim != 1:
                print(f"WARNING: {file.name}: {sr} Hz, shape={audio.shape}")
                errors += 1

            if rms < 0.001:
                print(f"WARNING: Very quiet recording: {file.name}")
                errors += 1

            if peak >= 0.999:
                print(f"WARNING: Possible clipping: {file.name}")
                errors += 1

        except Exception as exc:
            print(f"ERROR: {file.name}: {exc}")
            errors += 1

    print(f"Total duration: {total_duration:.1f} seconds")
    print(f"Validation warnings/errors: {errors}")

audit("positive")
audit("negative")
