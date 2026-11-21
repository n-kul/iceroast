
import json
from pathlib import Path
import wakeword_trainer as wwt

POSITIVE = Path(r"E:\AI\ICEROAST\Voice\WakeWord\positive")
NEGATIVE = Path(r"E:\AI\ICEROAST\Voice\WakeWord\negative")
OUTPUT = Path(r"E:\AI\ICEROAST\Voice\WakeWord\Models\Roast")

OUTPUT.mkdir(parents=True, exist_ok=True)

print("Preparing Roast wake-word dataset...")

result = wwt.prepare_dataset(
    dataset=POSITIVE,
    output_dir=OUTPUT,
    word="Roast",
    negatives=NEGATIVE,
    download_negatives=False,
    preset="balanced"
)

print("\nPreparation complete.")
print(json.dumps(result, indent=2, default=str))
