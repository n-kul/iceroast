
import sounddevice as sd
import soundfile as sf

OUTPUT = r"E:\AI\ICEROAST\Voice\WakeWord\negative_test.wav"

print("Recording 60 seconds.")
print("Do NOT say Roast. Speak normally, move around,")
print("type, play background audio, etc.")
print("Starting in 3 seconds...")

sd.sleep(3000)

audio = sd.rec(
    int(60 * 16000),
    samplerate=16000,
    channels=1,
    dtype="float32",
    device=1
)

sd.wait()

sf.write(OUTPUT, audio, 16000)
print(f"Saved: {OUTPUT}")
