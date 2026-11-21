
import sounddevice as sd
import soundfile as sf
import time
from pathlib import Path

OUTPUT = Path(r"E:\AI\ICEROAST\Voice\WakeWord\positive")

MIC_DEVICE = 1
SAMPLE_RATE = 16000
DURATION = 2
SAMPLES = 30

OUTPUT.mkdir(parents=True, exist_ok=True)

for i in range(SAMPLES):
    number = i + 21

    input(f"\nSample {number}/50. Press ENTER when ready...")

    print("Get ready...")
    time.sleep(1)

    print("SPEAK: ROAST")

    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE
    )

    sd.wait()

    filename = OUTPUT / f"roast_{number:03d}.wav"
    sf.write(str(filename), audio, SAMPLE_RATE)

    print(f"Saved {filename.name}")

print("\n50 positive recordings collected.")
