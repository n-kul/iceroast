
import json
import requests


class OllamaClient:
    def __init__(
        self,
        model="qwen3.5:4b",
        base_url="http://localhost:11434"
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = 300

    def is_available(self):
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            response.raise_for_status()
            return True
        except requests.RequestException:
            return False

    def list_models(self):
        response = requests.get(
            f"{self.base_url}/api/tags",
            timeout=10
        )
        response.raise_for_status()

        return [
            model["name"]
            for model in response.json().get("models", [])
        ]

    def warm_model(self):
        """Load the configured model and keep it resident in memory."""

        response = requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": "",
                "stream": False,
                "keep_alive": -1,
                "think": False,
            },
            timeout=self.timeout
        )

        response.raise_for_status()
        return response.json()

    def chat_stream(self, messages, temperature=0.4):
        payload = {
            "model": self.model,
            "messages": messages,
            "think": False,
            "stream": True,
            "keep_alive": -1,
            "options": {
                "temperature": temperature,
                "num_ctx": 4096
            }
        }
        print("[OLLAMA DEBUG] Model:", self.model)
        print("[OLLAMA DEBUG] Last user message:", messages[-1]["content"])
        print("[OLLAMA DEBUG] Message count:", len(messages))

        with requests.post(
            f"{self.base_url}/api/chat",
            json=payload,
            stream=True,
            timeout=self.timeout
        ) as response:

            response.raise_for_status()

            for line in response.iter_lines():
                if not line:
                    continue

                data = json.loads(line)

                if data.get("error"):
                    raise RuntimeError(data["error"])

                content = data.get("message", {}).get("content", "")

                if content:
                    yield content

                if data.get("done", False):
                    print("\n[OLLAMA DEBUG]")
                    print("Done reason:", data.get("done_reason"))
                    print("Generated tokens:", data.get("eval_count"))
                    print("Total response characters:", len(
                        "".join(
                            msg.get("content", "")
                            for msg in messages
                            if msg.get("role") == "user"
                        )
                    ))
                    break