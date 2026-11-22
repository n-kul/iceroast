
from pathlib import Path
import shutil
import soundfile as sf
import wakeword_trainer as wwt

ROOT = Path(r"E:\AI\ICEROAST\Voice\WakeWord")

POSITIVE = ROOT / "positive"
ORIGINAL_NEGATIVE = ROOT / "negative"
HARD_NEGATIVE = ROOT / "hard_negative"

COMBINED_NEGATIVE = ROOT / "negative_v2"
PREPARED = ROOT / "Prepared_v2"

# Create a fresh combined negative dataset.
COMBINED_NEGATIVE.mkdir(parents=True, exist_ok=True)

def copy_recordings(source, prefix):
    files = sorted(source.glob("*.wav"))

    for index, file in enumerate(files, 1):
        destination = COMBINED_NEGATIVE / f"{prefix}_{index:03d}.wav"

        if destination.exists():
            raise FileExistsError(destination)

        shutil.copy2(file, destination)

    return len(files)

original_count = copy_recordings(ORIGINAL_NEGATIVE, "original")
hard_count = copy_recordings(HARD_NEGATIVE, "hard")

print("NEGATIVE DATASET")
print("Original recordings:", original_count)
print("Hard negatives:", hard_count)
print("Combined:", original_count + hard_count)

# Validate all copied audio.
for file in COMBINED_NEGATIVE.glob("*.wav"):
    info = sf.info(file)

    if info.samplerate != 16000 or info.channels != 1:
        raise ValueError(f"Invalid audio format: {file}")

print("\nPreparing Roast v2...")

report = wwt.prepare_dataset(
    dataset=POSITIVE,
    output_dir=PREPARED,
    word="Roast",
    negatives=COMBINED_NEGATIVE,
    download_negatives=False,
    preset="quick"
)

print("\nDataset preparation complete.")
print("Prepared dataset:", PREPARED)
print(report)
