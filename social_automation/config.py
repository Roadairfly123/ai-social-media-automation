import json
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


@dataclass(frozen=True)
class Settings:
    dry_run: bool
    offline_dry_run: bool
    log_level: str
    brand_name: str
    business_type: str
    target_location: str
    target_audience: str
    brand_tone: str
    primary_color: str
    secondary_color: str
    phone: str
    website: str
    call_to_action: str
    hashtags: str
    seo_primary_keyword: str
    logo_path: Path
    brand_config: dict
    telegram_review_enabled: bool
    telegram_bot_token: str
    telegram_chat_id: str
    gemini_api_key: str
    gemini_text_model: str
    content_ai_provider: str
    quality_gate_enabled: bool
    quality_min_score: float
    quality_max_attempts: int
    cloudflare_account_id: str
    cloudflare_api_token: str
    cloudflare_image_model: str
    cloudflare_vision_model: str
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket_name: str
    r2_public_base_url: str
    r2_endpoint_url: str
    meta_graph_version: str
    meta_access_token: str
    facebook_page_id: str
    instagram_account_id: str

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        dry_run = _bool("DRY_RUN", True)
        offline = _bool("OFFLINE_DRY_RUN", False)
        brand_path = Path(os.getenv("BRAND_CONFIG_PATH", "config/brand.json"))
        brand_config = json.loads(brand_path.read_text(encoding="utf-8"))

        def maybe_required(name: str, needed: bool) -> str:
            return _required(name) if needed else os.getenv(name, "").strip()

        ai_needed = not offline
        content_ai_provider = os.getenv("CONTENT_AI_PROVIDER", "cloudflare").strip().lower()
        if content_ai_provider not in {"cloudflare", "gemini"}:
            raise ValueError("CONTENT_AI_PROVIDER must be 'cloudflare' or 'gemini'")
        publish_needed = not dry_run
        telegram_enabled = _bool("TELEGRAM_REVIEW_ENABLED", False)
        return cls(
            dry_run=dry_run,
            offline_dry_run=offline,
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            brand_name=_required("BRAND_NAME"),
            business_type=_required("BUSINESS_TYPE"),
            target_location=_required("TARGET_LOCATION"),
            target_audience=_required("TARGET_AUDIENCE"),
            brand_tone=_required("BRAND_TONE"),
            primary_color=os.getenv("PRIMARY_COLOR", "#0B1F3A"),
            secondary_color=os.getenv("SECONDARY_COLOR", "#FFFFFF"),
            phone=_required("PHONE"),
            website=_required("WEBSITE"),
            call_to_action=os.getenv("CALL_TO_ACTION", "BOOK NOW"),
            hashtags=os.getenv("HASHTAGS", ""),
            seo_primary_keyword=_required("SEO_PRIMARY_KEYWORD"),
            logo_path=Path(os.getenv("LOGO_PATH", "assets/logo.jpg")),
            brand_config=brand_config,
            telegram_review_enabled=telegram_enabled,
            telegram_bot_token=maybe_required("TELEGRAM_BOT_TOKEN", telegram_enabled),
            telegram_chat_id=maybe_required("TELEGRAM_CHAT_ID", telegram_enabled),
            gemini_api_key=maybe_required("GEMINI_API_KEY", ai_needed and content_ai_provider == "gemini"),
            gemini_text_model=os.getenv("GEMINI_TEXT_MODEL") or "gemini-3.6-flash",
            content_ai_provider=content_ai_provider,
            quality_gate_enabled=_bool("QUALITY_GATE_ENABLED", True),
            quality_min_score=float(os.getenv("QUALITY_MIN_SCORE", "8.0")),
            quality_max_attempts=max(1, min(5, int(os.getenv("QUALITY_MAX_ATTEMPTS", "3")))),
            cloudflare_account_id=maybe_required("CLOUDFLARE_ACCOUNT_ID", ai_needed),
            cloudflare_api_token=maybe_required("CLOUDFLARE_API_TOKEN", ai_needed),
            cloudflare_image_model=os.getenv("CLOUDFLARE_IMAGE_MODEL") or "@cf/black-forest-labs/flux-1-schnell",
            cloudflare_vision_model=os.getenv("CLOUDFLARE_VISION_MODEL") or "@cf/meta/llama-3.2-11b-vision-instruct",
            r2_access_key_id=maybe_required("R2_ACCESS_KEY_ID", publish_needed),
            r2_secret_access_key=maybe_required("R2_SECRET_ACCESS_KEY", publish_needed),
            r2_bucket_name=maybe_required("R2_BUCKET_NAME", publish_needed),
            r2_public_base_url=maybe_required("R2_PUBLIC_BASE_URL", publish_needed).rstrip("/"),
            r2_endpoint_url=maybe_required("R2_ENDPOINT_URL", publish_needed),
            meta_graph_version=os.getenv("META_GRAPH_VERSION", "v23.0"),
            meta_access_token=maybe_required("META_ACCESS_TOKEN", publish_needed),
            facebook_page_id=maybe_required("META_FACEBOOK_PAGE_ID", publish_needed),
            instagram_account_id=maybe_required("META_INSTAGRAM_ACCOUNT_ID", publish_needed),
        )
