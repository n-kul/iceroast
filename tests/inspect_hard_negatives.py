from pathlib import Path
import soundfile as sf

folder = Path(r"E:\AI\ICEROAST\Voice\WakeWord\hard_negative")

files = sorted(folder.glob("*.wav"))

print("Files:", len(files))

for file in files:
    info = sf.info(file)
    print(
        f"{file.name}: "
        f"{info.duration:.2f}s, "
        f"{info.samplerate}Hz, "
        f"{info.channels} channel(s)"
    )