
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.llm.ollama_client import OllamaClient


client = OllamaClient()

print("Checking Ollama connection...")

if not client.is_available():
    raise SystemExit("ERROR: Ollama is unavailable.")

print("Ollama connected.")

print("\nAvailable models:")
for model in client.list_models():
    print("-", model)

print("\nTesting Qwen...")
answer = client.chat([
    {
        "role": "user",
        "content": "Explain SPI in exactly three sentences."
    }
])

print("\nICEROAST:")
print(answer)
