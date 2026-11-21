
from faster_whisper import WhisperModel
from pathlib import Path
import time

AUDIO_FILE = Path("data/mic_test.wav")
MODEL_DIR = r"E:\AI\ICEROAST\Voice\Whisper"

if not AUDIO_FILE.exists():
    raise FileNotFoundError(f"Recording not found: {AUDIO_FILE}")

print("Loading Faster-Whisper...")
start = time.time()

model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8",
    download_root=MODEL_DIR
)

print(f"Model loaded in {time.time() - start:.2f} seconds.")
print("\nTranscribing audio...")

start = time.time()

segments, info = model.transcribe(
    str(AUDIO_FILE),
    beam_size=5,
    language="en",
    vad_filter=True
)

transcription = []

for segment in segments:
    text = segment.text.strip()
    transcription.append(text)
    print(f"[{segment.start:.2f}s - {segment.end:.2f}s] {text}")

print("\n" + "=" * 45)
print("FINAL TRANSCRIPTION")
print("=" * 45)
print(" ".join(transcription))

print(f"\nTranscription time: {time.time() - start:.2f} seconds")
print(f"Detected language: {info.language}")
print(f"Language probability: {info.language_probability:.2f}")
