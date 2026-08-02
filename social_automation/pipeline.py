import hashlib
import io
import logging
import random
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw

from .cloudflare import WorkersAI
from .config import Settings
from .gemini import GeminiAI
from .meta import MetaPublisher
from .overlay import apply_brand_overlay
from .storage import R2Storage
from .telegram import TelegramReviewer

LOGGER = logging.getLogger(__name__)
STATE_KEY = "automation/post-state.json"


def _theme(settings: Settings, run_date: date) -> str:
    themes = settings.brand_config.get("content_themes") or [settings.business_type]
    seed = int(hashlib.sha256(run_date.isoformat().encode()).hexdigest()[:8], 16)
    return random.Random(seed).choice(themes)


def _vehicle(settings: Settings, run_date: date) -> str:
    fleet = settings.brand_config.get("approved_fleet") or []
    if not fleet:
        return "a realistic premium self-drive car"
    seed = int(hashlib.sha256(f"vehicle:{run_date.isoformat()}".encode()).hexdigest()[:8], 16)
    return random.Random(seed).choice(fleet)


def _location(settings: Settings, run_date: date) -> str:
    locations = settings.brand_config.get("content_locations") or [settings.target_location]
    seed = int(hashlib.sha256(f"location:{run_date.isoformat()}".encode()).hexdigest()[:8], 16)
    return random.Random(seed).choice(locations)


def _prompts(settings: Settings, run_date: date) -> tuple[str, str]:
    theme = _theme(settings, run_date)
    vehicle = _vehicle(settings, run_date)
    visual_location = _location(settings, run_date)
    benefits = ", ".join(settings.brand_config.get("verified_benefits", []))
    banned = ", ".join(settings.brand_config.get("prohibited_claims", []))
    image_style = settings.brand_config.get("image_style", "realistic premium photography, no text")
    image_prompt_request = (
        f"Write one production-ready English text-to-image prompt for a square social post for "
        f"{settings.brand_name}, a {settings.business_type} business in {settings.target_location}. Theme: {theme}. "
        f"Feature this approved fleet vehicle: {vehicle}, photographed in {visual_location}. Audience: "
        f"{settings.target_audience}. Required style: "
        f"{image_style}. Make the vehicle visually recognizable with realistic proportions and correct body style, "
        f"and describe the location, "
        f"composition, camera angle, lighting, and premium color mood. Position the complete vehicle on the right half "
        f"with clean white-friendly negative space on the left and keep the lower area uncluttered for a professional "
        f"infographic overlay. Do not request text, typography, logos, watermarks, people with distorted "
        f"features, impossible vehicle details, or unsafe driving. Return only the final image prompt."
    )
    caption_prompt = (
        f"Act as a local social-media SEO copywriter. Write one natural, conversion-focused caption under 700 "
        f"characters for {settings.brand_name}. Promote {theme} in {settings.target_location} to "
        f"{settings.target_audience}. Feature this available fleet vehicle naturally: {vehicle}. "
        f"Only these service benefits are verified and may be mentioned when relevant: {benefits}. "
        f"Do not state its price, model year, fuel, transmission, availability dates, free delivery, or no security deposit. "
        f"Tone: {settings.brand_tone}. Use the exact primary keyword "
        f"'{settings.seo_primary_keyword}' once, naturally, within the first two sentences. Use closely related "
        f"travel and service keywords without keyword stuffing. "
        f"Make no unverifiable price, ranking, safety, availability, or service claims. Include this exact call to "
        f"action: '{settings.call_to_action}'. Include phone {settings.phone} and website {settings.website}. "
        f"End with these hashtags: {settings.hashtags}. Return only the finished caption, with no heading, notes, "
        f"quotation marks, or markdown. Never use claims such as: {banned}."
    )
    return image_prompt_request, caption_prompt


def _offline_content(settings: Settings, run_date: date) -> tuple[Image.Image, str]:
    image = Image.new("RGB", (1080, 1080), settings.primary_color)
    draw = ImageDraw.Draw(image)
    draw.text((70, 400), f"DRY RUN\n{settings.brand_name}\n{_theme(settings, run_date)}", fill=settings.secondary_color)
    caption = (
        f"Explore {_theme(settings, run_date)} with {settings.brand_name}. {settings.call_to_action}. "
        f"Call {settings.phone} or visit {settings.website}. {settings.hashtags}"
    )
    return image, caption


def run(settings: Settings, run_date: date | None = None) -> dict:
    run_date = run_date or date.today()
    day = run_date.isoformat()
    image_prompt_request, caption_prompt = _prompts(settings, run_date)
    vehicle = _vehicle(settings, run_date)
    LOGGER.info("Starting daily post", extra={"event": "run_started", "run_date": day})

    storage = None
    state = {}
    record = {}
    if not settings.dry_run:
        storage = R2Storage(
            settings.r2_endpoint_url, settings.r2_access_key_id, settings.r2_secret_access_key,
            settings.r2_bucket_name, settings.r2_public_base_url,
        )
        state = storage.load_json(STATE_KEY)
        record = state.get(day, {})
        if record.get("facebook_post_id") and record.get("instagram_media_id"):
            LOGGER.info("Post already completed", extra={"event": "duplicate_skipped", "run_date": day})
            return {"status": "skipped", "reason": "already_published", **record}

    if settings.offline_dry_run:
        source, caption = _offline_content(settings, run_date)
        image_prompt = image_prompt_request
        quality_report = {"enabled": False, "passed": True, "score": None, "attempts": 0, "issues": []}
    else:
        cloudflare = WorkersAI(
            settings.cloudflare_account_id, settings.cloudflare_api_token,
            settings.cloudflare_image_model, settings.cloudflare_vision_model,
        )
        if settings.content_ai_provider == "gemini":
            content_ai = GeminiAI(settings.gemini_api_key, settings.gemini_text_model)
        else:
            content_ai = cloudflare
        caption = content_ai.generate_caption(caption_prompt)
        image_prompt = content_ai.generate_image_prompt(image_prompt_request)
        if settings.quality_gate_enabled:
            best = None
            reviews = []
            current_prompt = image_prompt
            for attempt in range(1, settings.quality_max_attempts + 1):
                candidate = cloudflare.generate_image(current_prompt)
                review = content_ai.evaluate_image(candidate, current_prompt, settings.quality_min_score)
                review["attempt"] = attempt
                reviews.append(review)
                LOGGER.info(
                    "Image quality reviewed",
                    extra={
                        "event": "quality_reviewed", "run_date": day, "attempt": attempt,
                        "score": review["score"], "passed": review["passed"],
                    },
                )
                if best is None or review["score"] > best[1]["score"]:
                    best = (candidate, review, current_prompt)
                if review["passed"]:
                    break
                current_prompt = review["improved_prompt"]
            assert best is not None
            source, selected_review, image_prompt = best
            quality_report = {
                "enabled": True,
                "passed": selected_review["passed"],
                "score": selected_review["score"],
                "attempts": len(reviews),
                "issues": selected_review["issues"],
            }
        else:
            source = cloudflare.generate_image(image_prompt)
            quality_report = {"enabled": False, "passed": True, "score": None, "attempts": 1, "issues": []}

    caption = record.get("caption") or caption
    final_image = apply_brand_overlay(
        source, settings.brand_name, vehicle, settings.call_to_action, settings.phone, settings.website,
        settings.primary_color, settings.secondary_color, settings.logo_path,
    )
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    local_path = output_dir / f"post-{day}.jpg"
    final_image.save(local_path, "JPEG", quality=92, optimize=True)

    if settings.dry_run:
        telegram_result = {}
        if settings.telegram_review_enabled:
            telegram_result = TelegramReviewer(
                settings.telegram_bot_token, settings.telegram_chat_id
            ).send_review(local_path, caption, image_prompt, day, quality_report)
            LOGGER.info(
                "Sent review to Telegram",
                extra={"event": "telegram_review_sent", "run_date": day},
            )
        LOGGER.info("Dry run complete", extra={"event": "dry_run_complete", "run_date": day})
        return {
            "status": "dry_run",
            "image": str(local_path),
            "caption": caption,
            "image_prompt": image_prompt,
            "quality": quality_report,
            **telegram_result,
        }

    assert storage is not None
    object_key = f"posts/{day}/{hashlib.sha256(image_prompt.encode()).hexdigest()[:12]}.jpg"
    buffer = io.BytesIO()
    final_image.save(buffer, "JPEG", quality=92, optimize=True)
    image_url = record.get("image_url") or storage.upload_image(object_key, buffer.getvalue())
    record.update({"image_url": image_url, "caption": caption, "object_key": object_key})
    state[day] = record
    storage.save_json(STATE_KEY, state)

    publisher = MetaPublisher(
        settings.meta_graph_version, settings.meta_access_token,
        settings.facebook_page_id, settings.instagram_account_id,
    )
    if not record.get("facebook_post_id"):
        record["facebook_post_id"] = publisher.publish_facebook(image_url, caption)
        state[day] = record
        storage.save_json(STATE_KEY, state)
        LOGGER.info("Published to Facebook", extra={"event": "published", "platform": "facebook", "post_id": record["facebook_post_id"]})
    if not record.get("instagram_media_id"):
        record["instagram_media_id"] = publisher.publish_instagram(image_url, caption)
        state[day] = record
        storage.save_json(STATE_KEY, state)
        LOGGER.info("Published to Instagram", extra={"event": "published", "platform": "instagram", "post_id": record["instagram_media_id"]})
    return {"status": "published", **record}
