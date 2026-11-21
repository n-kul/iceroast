
import sounddevice as sd
import soundfile as sf
import time
from pathlib import Path

OUTPUT = Path(r"E:\AI\ICEROAST\Voice\WakeWord\negative")

MIC_DEVICE = 1
SAMPLE_RATE = 16000
DURATION = 10
SAMPLES = 30

OUTPUT.mkdir(parents=True, exist_ok=True)

for i in range(SAMPLES):
    number = i + 13

    input(f"\nRecording {number}/42. Press ENTER when ready...")

    print("Recording for 10 seconds.")
    print("Do NOT say 'Roast'.")

    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE
    )

    sd.wait()

    filename = OUTPUT / f"negative_{number:03d}.wav"
    sf.write(str(filename), audio, SAMPLE_RATE)

    print(f"Saved {filename.name}")

print("\nNegative dataset expansion complete.")
