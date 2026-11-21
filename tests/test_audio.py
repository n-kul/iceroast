
import sounddevice as sd

print("AVAILABLE AUDIO DEVICES")
print("=" * 50)

devices = sd.query_devices()

for index, device in enumerate(devices):
    print(
        f"\nDevice {index}: {device['name']}"
        f"\n  Inputs: {device['max_input_channels']}"
        f"\n  Outputs: {device['max_output_channels']}"
        f"\n  Sample rate: {device['default_samplerate']}"
    )

print("\nDEFAULT DEVICES")
print(sd.default.device)
