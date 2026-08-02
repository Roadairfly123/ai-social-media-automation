import time

from .http import retrying_session


class MetaPublisher:
    def __init__(self, graph_version: str, token: str, page_id: str, instagram_id: str):
        self.base = f"https://graph.facebook.com/{graph_version}"
        self.token = token
        self.page_id = page_id
        self.instagram_id = instagram_id
        self.session = retrying_session()

    def _post(self, path: str, data: dict) -> dict:
        response = self.session.post(
            f"{self.base}/{path}", data={**data, "access_token": self.token}, timeout=(10, 60)
        )
        response.raise_for_status()
        payload = response.json()
        if "error" in payload:
            raise RuntimeError(f"Meta API error: {payload['error'].get('message', 'unknown error')}")
        return payload

    def publish_facebook(self, image_url: str, caption: str) -> str:
        payload = self._post(f"{self.page_id}/photos", {"url": image_url, "caption": caption, "published": "true"})
        return str(payload.get("post_id") or payload["id"])

    def publish_instagram(self, image_url: str, caption: str) -> str:
        creation = self._post(f"{self.instagram_id}/media", {"image_url": image_url, "caption": caption})
        container_id = str(creation["id"])
        self._wait_until_ready(container_id)
        published = self._post(f"{self.instagram_id}/media_publish", {"creation_id": container_id})
        return str(published["id"])

    def _wait_until_ready(self, container_id: str) -> None:
        for _ in range(12):
            response = self.session.get(
                f"{self.base}/{container_id}",
                params={"fields": "status_code,status", "access_token": self.token},
                timeout=(10, 30),
            )
            response.raise_for_status()
            status = response.json().get("status_code")
            if status == "FINISHED":
                return
            if status in {"ERROR", "EXPIRED"}:
                raise RuntimeError(f"Instagram container failed with status {status}")
            time.sleep(5)
        raise TimeoutError("Instagram media container was not ready within 60 seconds")

