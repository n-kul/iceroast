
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

    def chat_stream(self, messages, temperature=0.4):
        payload = {
            "model": self.model,
            "messages": messages,
            "think": False,
            "stream": True,
            "keep_alive": "30m",
            "options": {
                "temperature": temperature,
                "num_ctx": 4096
            }
        }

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
                    break
