import base64
import io
from typing import Any

from PIL import Image

from .http import retrying_session


class WorkersAI:
    def __init__(self, account_id: str, token: str, image_model: str, text_model: str):
        self.base = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run"
        self.image_model = image_model
        self.text_model = text_model
        self.session = retrying_session()
        self.session.headers.update({"Authorization": f"Bearer {token}"})

    def _post(self, model: str, payload: dict[str, Any]):
        response = self.session.post(f"{self.base}/{model}", json=payload, timeout=(10, 120))
        response.raise_for_status()
        return response

    def generate_caption(self, prompt: str) -> str:
        response = self._post(self.text_model, {"prompt": prompt, "max_tokens": 250})
        data = response.json()
        result = data.get("result", data)
        text = result.get("response") if isinstance(result, dict) else None
        if not text or not text.strip():
            raise RuntimeError("Workers AI returned an empty caption")
        return text.strip()

    def generate_image(self, prompt: str) -> Image.Image:
        response = self._post(self.image_model, {"prompt": prompt, "num_steps": 8})
        content_type = response.headers.get("content-type", "")
        if content_type.startswith("image/"):
            raw = response.content
        else:
            data = response.json()
            result = data.get("result", data)
            encoded = result.get("image") if isinstance(result, dict) else result
            if not isinstance(encoded, str):
                raise RuntimeError("Workers AI response did not contain image data")
            raw = base64.b64decode(encoded)
        image = Image.open(io.BytesIO(raw))
        image.load()
        return image.convert("RGB")

