
import time
import wave
import sounddevice as sd
import soundfile as sf
from piper import PiperVoice

MODEL = r"E:\AI\ICEROAST\Voice\Piper\en_US-lessac-medium.onnx"
OUTPUT = "data/piper_test.wav"

text = (
    "Hello. I am ICEROAST, your local engineering systems companion. "
    "I can help you with avionics, embedded systems, and rocketry."
)

print("Loading Piper voice...")
start = time.time()

voice = PiperVoice.load(MODEL)

print(f"Voice loaded in {time.time() - start:.2f} seconds.")

print("\nGenerating speech...")
start = time.time()

with wave.open(OUTPUT, "wb") as wav_file:
    voice.synthesize_wav(text, wav_file)

print(f"Speech generated in {time.time() - start:.2f} seconds.")

audio, sample_rate = sf.read(OUTPUT, dtype="float32")

print(f"Sample rate: {sample_rate} Hz")
print(f"Duration: {len(audio) / sample_rate:.2f} seconds")

print("\nPlaying through default output...")
sd.play(audio, sample_rate)
sd.wait()

print("Playback complete.")
