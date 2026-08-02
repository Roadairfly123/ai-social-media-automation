import io
import json

from google import genai
from google.genai import errors, types
from PIL import Image
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


class GeminiAI:
    """Gemini caption and image-prompt generation through Google's GenAI SDK."""

    def __init__(self, api_key: str, text_model: str):
        self.client = genai.Client(api_key=api_key)
        self.text_model = text_model

    @retry(
        retry=retry_if_exception_type((errors.ServerError, TimeoutError, ConnectionError)),
        wait=wait_exponential(multiplier=1, min=1, max=16),
        stop=stop_after_attempt(5),
        reraise=True,
    )
    def generate_caption(self, prompt: str) -> str:
        interaction = self.client.interactions.create(
            model=self.text_model,
            input=prompt,
            generation_config={"thinking_level": "low"},
        )
        text = interaction.output_text
        if not text or not text.strip():
            raise RuntimeError("Gemini returned an empty caption")
        return text.strip()

    @retry(
        retry=retry_if_exception_type((errors.ServerError, TimeoutError, ConnectionError)),
        wait=wait_exponential(multiplier=1, min=1, max=16),
        stop=stop_after_attempt(5),
        reraise=True,
    )
    def generate_image_prompt(self, prompt: str) -> str:
        interaction = self.client.interactions.create(
            model=self.text_model,
            input=prompt,
            generation_config={"thinking_level": "low"},
        )
        text = interaction.output_text
        if not text or not text.strip():
            raise RuntimeError("Gemini returned an empty image prompt")
        return text.strip()

    @retry(
        retry=retry_if_exception_type((errors.ServerError, TimeoutError, ConnectionError)),
        wait=wait_exponential(multiplier=1, min=1, max=16),
        stop=stop_after_attempt(5),
        reraise=True,
    )
    def evaluate_image(self, image: Image.Image, original_prompt: str, threshold: float) -> dict:
        """Score a generated source image and suggest a corrected prompt when it fails."""
        buffer = io.BytesIO()
        image.convert("RGB").save(buffer, "JPEG", quality=90)
        review_prompt = (
            "You are a strict quality-control reviewer for a premium car-rental advertisement. "
            "Inspect the attached AI-generated source image before any logo or text overlay. "
            "Score it from 0 to 10. Reject distorted wheels, impossible body panels, duplicated parts, "
            "blur, low detail, the wrong vehicle model or body style, random text, logos, watermarks, "
            "unsafe driving, awkward cropping, people "
            "with malformed features, or insufficient clean space near the bottom for a brand panel. "
            f"The intended generation prompt was: {original_prompt}\n"
            f"It passes only when score >= {threshold}. Return JSON only with exactly these fields: "
            '"score" (number), "passed" (boolean), "issues" (array of short strings), and '
            '"improved_prompt" (a complete replacement text-to-image prompt that fixes the issues).'
        )
        response = self.client.models.generate_content(
            model=self.text_model,
            contents=[review_prompt, types.Part.from_bytes(data=buffer.getvalue(), mime_type="image/jpeg")],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        raw = (response.text or "").strip()
        if raw.startswith("```"):
            raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            result = json.loads(raw)
            score = max(0.0, min(10.0, float(result["score"])))
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError("Gemini returned an invalid image quality review") from exc
        issues = [str(item)[:160] for item in result.get("issues", [])][:8]
        return {
            "score": score,
            "passed": score >= threshold and bool(result.get("passed")),
            "issues": issues,
            "improved_prompt": str(result.get("improved_prompt") or original_prompt).strip(),
        }
