from pathlib import Path

from social_automation.telegram import TelegramReviewer


class FakeResponse:
    def __init__(self, message_id):
        self.message_id = message_id

    def raise_for_status(self):
        return None

    def json(self):
        return {"ok": True, "result": {"message_id": self.message_id}}


class FakeSession:
    def __init__(self):
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return FakeResponse(len(self.calls))


def test_sends_photo_caption_and_prompt(tmp_path: Path):
    image_path = tmp_path / "post.jpg"
    image_path.write_bytes(b"image")
    reviewer = TelegramReviewer("token", "123")
    reviewer.session = FakeSession()

    result = reviewer.send_review(
        image_path, "caption", "prompt", "2026-08-02",
        {"enabled": True, "passed": True, "score": 8.7, "attempts": 2, "issues": []},
    )

    assert result == {"photo_message_id": "1", "prompt_message_id": "2"}
    assert reviewer.session.calls[0][0].endswith("/sendPhoto")
    assert reviewer.session.calls[1][0].endswith("/sendMessage")
    assert reviewer.session.calls[0][1]["data"]["chat_id"] == "123"
    assert "Quality: PASS | 8.7/10 | 2 attempt(s)" in reviewer.session.calls[0][1]["data"]["caption"]
