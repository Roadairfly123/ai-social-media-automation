import json
from botocore.exceptions import ClientError
import boto3


class R2Storage:
    def __init__(self, endpoint_url: str, access_key: str, secret_key: str, bucket: str, public_base_url: str):
        self.bucket = bucket
        self.public_base_url = public_base_url.rstrip("/")
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name="auto",
        )

    def upload_image(self, key: str, content: bytes) -> str:
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content,
            ContentType="image/jpeg",
            CacheControl="public, max-age=31536000, immutable",
        )
        return f"{self.public_base_url}/{key}"

    def load_json(self, key: str) -> dict:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"NoSuchKey", "404"}:
                return {}
            raise
        return json.loads(response["Body"].read().decode("utf-8"))

    def save_json(self, key: str, value: dict) -> None:
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8"),
            ContentType="application/json",
            CacheControl="no-store",
        )

