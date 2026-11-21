
import sounddevice as sd
import soundfile as sf
import time
from pathlib import Path

OUTPUT = Path(r"E:\AI\ICEROAST\Voice\WakeWord\positive")
MIC_DEVICE = 1

SAMPLE_RATE = 16000
DURATION = 2
SAMPLES = 20

OUTPUT.mkdir(parents=True, exist_ok=True)

print("ICEROAST WAKE WORD DATA COLLECTION")
print("Wake word: ROAST")
print(f"Recording {SAMPLES} samples.")
print("Speak naturally, with slight variations in tone and distance.")
print("Keep each recording to the word ROAST only.")

for i in range(SAMPLES):
    input(f"\nSample {i + 1}/{SAMPLES}: Press ENTER when ready...")

    print("Get ready...")
    time.sleep(1)

    print("SPEAK NOW: ROAST")
    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE
    )

    sd.wait()

    filename = OUTPUT / f"roast_{i + 1:03d}.wav"
    sf.write(str(filename), audio, SAMPLE_RATE)

    print(f"Saved: {filename.name}")

print("\nCollection complete.")
print(f"Total recordings: {len(list(OUTPUT.glob('*.wav')))}")
