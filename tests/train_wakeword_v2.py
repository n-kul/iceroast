
from pathlib import Path
import wakeword_trainer as wwt

ROOT = Path(r"E:\AI\ICEROAST\Voice\WakeWord")

DATASET = ROOT / "positive"
OUTPUT = ROOT / "Models" / "Roast_v2"
OUTPUT = ROOT / "Models" / "Roast_v2_benchmark"
OUTPUT.mkdir(parents=True, exist_ok=True)

trainer = wwt.WakeWordTrainer(
    word="Roast",
    dataset=DATASET,
    output_dir=OUTPUT,
    preset="quick",
    negatives=ROOT / "negative_v2",
    download_negatives=False,

    # Training configuration
    steps=500,
    batch_size=48,
    device="cpu",
    num_threads=2,
    val_every=100,
    checkpoint_every=100,
    early_stop_patience=5,

    # Model configuration
    layer_dim=32,
    n_blocks=1,
    dropout=0.1,

    # Audio configuration
    sample_rate=16000,
    clip_seconds=2.0,
    trim_silence=True,

    # Evaluation configuration
    target_fp_per_hour=1.0,
    threshold_steps=99,

    # Explicit language metadata
    language="en",
)

print("Starting Roast v2 training...")

result = trainer.train(
    export=True,
    export_tflite=False,
    resume=False
)

print("\nTRAINING COMPLETE")
print("Best step:", result.best_step)
print("Training duration:", result.duration_seconds)
print("Best metrics:", result.best_metrics)
print("Test metrics:", result.test_metrics)
print("Operating point:", result.operating_point)
