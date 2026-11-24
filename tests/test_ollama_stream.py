import json
import requests

URL = "http://localhost:11434/api/chat"

payload = {
    "model": "qwen3.5:4b",
    "messages": [
        {
            "role": "user",
            "content": "Explain SPI communication in embedded systems in three complete sentences."
        }
    ],
    "think": False,
    "stream": True,
    "keep_alive": -1,
    "options": {
        "temperature": 0.4,
        "num_ctx": 4096,
        "num_predict": 512
    }
}

print("Testing Ollama streaming directly...\n")

full_response = ""

with requests.post(
    URL,
    json=payload,
    stream=True,
    timeout=300
) as response:

    response.raise_for_status()

    for line in response.iter_lines():
        if not line:
            continue

        data = json.loads(line)

        if data.get("error"):
            print("OLLAMA ERROR:", data["error"])
            break

        message = data.get("message", {})
        content = message.get("content", "")

        if content:
            print(content, end="", flush=True)
            full_response += content

        if data.get("done"):
            print("\n\n--- STREAM FINISHED ---")
            print("Done reason:", data.get("done_reason"))
            print("Prompt tokens:", data.get("prompt_eval_count"))
            print("Generated tokens:", data.get("eval_count"))
            break

print("\nComplete response:")
print(repr(full_response))
print("\nCharacter count:", len(full_response))