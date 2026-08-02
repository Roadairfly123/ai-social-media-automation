import base64
import io

from google import genai
from google.genai import errors
from PIL import Image
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


class GeminiAI:
    """Gemini text and image generation through Google's current GenAI SDK."""

    def __init__(self, api_key: str, text_model: str, image_model: str):
        self.client = genai.Client(api_key=api_key)
        self.text_model = text_model
        self.image_model = image_model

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
    def generate_image(self, prompt: str) -> Image.Image:
        interaction = self.client.interactions.create(
            model=self.image_model,
            input=prompt,
            response_format={
                "type": "image",
                "mime_type": "image/jpeg",
                "aspect_ratio": "1:1",
                "image_size": "1K",
            },
        )
        output_image = interaction.output_image
        if output_image is None or not output_image.data:
            raise RuntimeError("Gemini returned no image")
        raw = base64.b64decode(output_image.data)
        image = Image.open(io.BytesIO(raw))
        image.load()
        return image.convert("RGB")
