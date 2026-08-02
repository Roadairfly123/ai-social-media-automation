from pathlib import Path

from .http import retrying_session


class TelegramReviewer:
    def __init__(self, bot_token: str, chat_id: str):
        self.base = f"https://api.telegram.org/bot{bot_token}"
        self.chat_id = chat_id
        self.session = retrying_session()

    def _result(self, response) -> dict:
        response.raise_for_status()
        payload = response.json()
        if not payload.get("ok"):
            raise RuntimeError(f"Telegram API error: {payload.get('description', 'unknown error')}")
        return payload["result"]

    def send_review(self, image_path: Path, caption: str, image_prompt: str, run_date: str) -> dict:
        photo_caption = f"DRAFT • {run_date}\n\n{caption}"[:1024]
        with image_path.open("rb") as image_file:
            photo = self._result(
                self.session.post(
                    f"{self.base}/sendPhoto",
                    data={"chat_id": self.chat_id, "caption": photo_caption},
                    files={"photo": (image_path.name, image_file, "image/jpeg")},
                    timeout=(10, 120),
                )
            )
        prompt_message = self._result(
            self.session.post(
                f"{self.base}/sendMessage",
                data={"chat_id": self.chat_id, "text": f"Image prompt used:\n\n{image_prompt}"[:4096]},
                timeout=(10, 60),
            )
        )
        return {
            "photo_message_id": str(photo["message_id"]),
            "prompt_message_id": str(prompt_message["message_id"]),
        }
