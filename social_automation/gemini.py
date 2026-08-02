from google import genai
from google.genai import errors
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
