
from pathlib import Path
import wakeword_trainer as wwt

DATASET = Path(
    r"E:\AI\ICEROAST\Voice\WakeWord\positive"
)

OUTPUT = Path(
    r"E:\AI\ICEROAST\Voice\WakeWord\Models\Roast"
)

print("ICEROAST: Training custom wake word")
print("=" * 45)

trainer = wwt.WakeWordTrainer(
    word="Roast",
    dataset=DATASET,
    output_dir=OUTPUT,
    preset="quick",

    # Use locally recorded negative audio. No external downloads.
    negatives=Path(
        r"E:\AI\ICEROAST\Voice\WakeWord\negative"
    ),
    download_negatives=False,

    # Training configuration
    steps=4000,
    batch_size=48,
    device="cpu",
    num_threads=4,
    val_every=500,
    checkpoint_every=500,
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
)

print("Configuration loaded.")
print("Starting training...\n")

result = trainer.train(
    export=True,
    export_tflite=False,
    resume=False
)

print("\nTraining finished.")
print(result)
