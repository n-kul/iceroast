
import sounddevice as sd
import soundfile as sf
import numpy as np
import os
import time

OUTPUT = r"E:\AI\ICEROAST\Voice\WakeWord\hard_negative"
os.makedirs(OUTPUT, exist_ok=True)

DEVICE = 1
SAMPLE_RATE = 16000

phrases = [
    "Norwegian",
    "Launch launch",
    "Gloves",
    "Rose",
    "Most",
    "Toast",
    "Post",
    "Lost",
    "Host",
    "Ghost",
    "I launched the rocket yesterday",
    "The payload is ready",
    "Check the flight computer",
    "Let's test the telemetry",
    "The rocket is ready for launch",
    "Can you check the power supply",
    "The system is working properly",
    "We need to inspect the PCB",
    "The sensor readings look good",
    "Please start the test procedure",
]

print("Hard-negative recording session")
print("Speak each displayed phrase naturally.")
print("Press ENTER after each recording to continue.")
print("Type q to stop.\n")

for i, phrase in enumerate(phrases, 1):
    print(f"\nPhrase {i}/{len(phrases)}: {phrase}")
    command = input("Press ENTER to record, or q to quit: ")

    if command.lower() == "q":
        break

    print("Recording in 2 seconds...")
    time.sleep(2)

    audio = sd.rec(
        int(3 * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=DEVICE
    )
    sd.wait()

    filename = f"hard_negative_{i:03d}.wav"
    path = os.path.join(OUTPUT, filename)

    sf.write(path, audio, SAMPLE_RATE)
    print("Saved:", path)

print("\nRecording session complete.")
