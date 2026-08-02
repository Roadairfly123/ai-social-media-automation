import base64
import io
import json
import re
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
        self._vision_license_accepted = False

    def _post(self, model: str, payload: dict[str, Any]):
        response = self.session.post(f"{self.base}/{model}", json=payload, timeout=(10, 120))
        if (
            model == self.text_model
            and not self._vision_license_accepted
            and response.status_code in {400, 403}
            and any(word in response.text.lower() for word in ("license", "acceptable use", "agree"))
        ):
            acceptance = self.session.post(
                f"{self.base}/{model}", json={"prompt": "agree"}, timeout=(10, 120)
            )
            acceptance.raise_for_status()
            self._vision_license_accepted = True
            response = self.session.post(f"{self.base}/{model}", json=payload, timeout=(10, 120))
        response.raise_for_status()
        return response

    def generate_caption(self, prompt: str) -> str:
        response = self._post(
            self.text_model,
            {"messages": [{"role": "user", "content": prompt}], "max_tokens": 900, "temperature": 0.4},
        )
        data = response.json()
        result = data.get("result", data)
        text = result.get("response") if isinstance(result, dict) else None
        if not text or not text.strip():
            raise RuntimeError("Workers AI returned an empty caption")
        return text.strip()

    def generate_image_prompt(self, prompt: str) -> str:
        return self.generate_caption(prompt)

    def evaluate_image(self, image: Image.Image, original_prompt: str, threshold: float) -> dict:
        buffer = io.BytesIO()
        review_image = image.convert("RGB")
        review_image.thumbnail((768, 768), Image.Resampling.LANCZOS)
        review_image.save(buffer, "JPEG", quality=82, optimize=True)
        review_prompt = (
            "You are a strict quality-control reviewer for a premium car-rental advertisement. "
            "Inspect the attached AI-generated source image before any text overlay. Score it from 0 to 10. "
            "Reject distorted wheels, impossible body panels, duplicated parts, blur, low detail, the wrong "
            "vehicle model or body style, random text, logos, watermarks, CGI/plastic appearance, unsafe driving, "
            "awkward cropping, malformed people, or insufficient clean space near the bottom. "
            f"The intended prompt was: {original_prompt}\nIt passes only when score >= {threshold}. "
            "Return JSON only with score (number), passed (boolean), issues (array of short strings), and "
            "improved_prompt (a complete replacement prompt)."
        )
        response = self._post(
            self.text_model,
            {
                "prompt": review_prompt,
                "image": list(buffer.getvalue()),
                "max_tokens": 900,
                "temperature": 0.1,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "type": "object",
                        "properties": {
                            "score": {"type": "number"},
                            "passed": {"type": "boolean"},
                            "issues": {"type": "array", "items": {"type": "string"}},
                            "improved_prompt": {"type": "string"},
                        },
                        "required": ["score", "passed", "issues", "improved_prompt"],
                    },
                },
            },
        )
        data = response.json()
        result = data.get("result", data)
        raw = result.get("response") if isinstance(result, dict) else None
        if not raw:
            raise RuntimeError("Workers AI returned an empty image review")
        parsed = None
        try:
            if isinstance(raw, dict):
                parsed = raw
            else:
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                if not cleaned.startswith("{") and "{" in cleaned and "}" in cleaned:
                    cleaned = cleaned[cleaned.find("{"):cleaned.rfind("}") + 1]
                parsed = json.loads(cleaned)
            score = max(0.0, min(10.0, float(parsed["score"])))
        except (KeyError, TypeError, ValueError, json.JSONDecodeError, AttributeError):
            raw_text = str(raw)
            score_match = re.search(
                r"(?i)(?:score\s*[:=-]?\s*)?(10(?:\.0+)?|[0-9](?:\.[0-9]+)?)\s*(?:/\s*10|out\s+of\s+10)",
                raw_text,
            )
            score = float(score_match.group(1)) if score_match else 0.0
            parsed = {
                "score": score,
                "passed": score >= threshold,
                "issues": [raw_text[:500]],
                "improved_prompt": (
                    f"{original_prompt} Correct every visible vehicle defect; preserve the exact model and "
                    "photorealistic commercial automotive appearance."
                ),
            }
        return {
            "score": score,
            "passed": score >= threshold and bool(parsed.get("passed")),
            "issues": [str(item)[:160] for item in parsed.get("issues", [])][:8],
            "improved_prompt": str(parsed.get("improved_prompt") or original_prompt).strip(),
        }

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

