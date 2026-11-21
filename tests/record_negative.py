
import sounddevice as sd
import soundfile as sf
import time
from pathlib import Path

OUTPUT = Path(r"E:\AI\ICEROAST\Voice\WakeWord\negative")

MIC_DEVICE = 1
SAMPLE_RATE = 16000
DURATION = 10
SAMPLES = 12

OUTPUT.mkdir(parents=True, exist_ok=True)

print("ICEROAST NEGATIVE AUDIO COLLECTION")
print("Do NOT say the wake word 'Roast'.")
print("Speak naturally, type, move around, or leave room noise.")

for i in range(SAMPLES):
    input(f"\nRecording {i + 1}/{SAMPLES}. Press ENTER when ready...")

    print("Recording for 10 seconds...")
    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE
    )

    sd.wait()

    filename = OUTPUT / f"negative_{i + 1:03d}.wav"
    sf.write(str(filename), audio, SAMPLE_RATE)

    print(f"Saved: {filename.name}")

print("\nNegative recording collection complete.")
