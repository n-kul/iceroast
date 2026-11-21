
import sounddevice as sd
import soundfile as sf
import numpy as np

# Laptop microphone
MIC_DEVICE = 1

SAMPLE_RATE = 16000
DURATION = 5

print("ICEROAST MICROPHONE TEST")
print("Speak normally for 5 seconds...")

recording = sd.rec(
    int(DURATION * SAMPLE_RATE),
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="float32",
    device=MIC_DEVICE
)

sd.wait()

sf.write("data/mic_test.wav", recording, SAMPLE_RATE)

peak = np.max(np.abs(recording))
rms = np.sqrt(np.mean(recording ** 2))

print("\nRecording complete.")
print(f"Peak amplitude: {peak:.4f}")
print(f"RMS amplitude: {rms:.4f}")
print("Saved to data/mic_test.wav")

if peak < 0.005:
    print("WARNING: Very low microphone signal.")
else:
    print("Microphone signal detected.")
