
import wakeword_trainer as wwt

positive = r"E:\AI\ICEROAST\Voice\WakeWord\positive"
negative = r"E:\AI\ICEROAST\Voice\WakeWord\negative"

for name, folder in [
    ("POSITIVE", positive),
    ("NEGATIVE", negative),
]:
    print(f"\n{'=' * 50}")
    print(f"INSPECTING {name} DATASET")
    print("=" * 50)

    report = wwt.inspect_dataset(folder)

    print(report.summary())
    print(f"Valid dataset: {report.ok}")
