from datetime import date
from pathlib import Path

from social_automation.config import Settings
from social_automation.pipeline import _prompts, _vehicle, run


def settings(tmp_path: Path) -> Settings:
    return Settings(
        dry_run=True, offline_dry_run=True, log_level="INFO", brand_name="Road Air Fly India",
        business_type="car rental", target_location="Chandigarh", target_audience="families",
        brand_tone="professional", primary_color="#0B1F3A", secondary_color="#FFFFFF",
        phone="+91 123", website="https://example.com", call_to_action="Book today",
        hashtags="#Travel", seo_primary_keyword="self drive cars in Chandigarh", logo_path=tmp_path / "missing.png",
        brand_config={
            "content_themes": ["airport transfers"], "prohibited_claims": ["cheapest"],
            "approved_fleet": ["Hyundai Creta"],
        },
        telegram_review_enabled=False, telegram_bot_token="", telegram_chat_id="",
        gemini_api_key="", gemini_text_model="gemini-3.6-flash",
        content_ai_provider="cloudflare",
        quality_gate_enabled=True, quality_min_score=8.0, quality_max_attempts=3,
        cloudflare_account_id="", cloudflare_api_token="", cloudflare_image_model="image",
        cloudflare_vision_model="vision",
        r2_access_key_id="", r2_secret_access_key="",
        r2_bucket_name="", r2_public_base_url="", r2_endpoint_url="", meta_graph_version="v23.0",
        meta_access_token="", facebook_page_id="", instagram_account_id="",
    )


def test_prompts_are_deterministic(tmp_path):
    value = settings(tmp_path)
    assert _prompts(value, date(2026, 8, 2)) == _prompts(value, date(2026, 8, 2))


def test_approved_vehicle_is_used_in_both_prompts(tmp_path):
    value = settings(tmp_path)
    image_prompt, caption_prompt = _prompts(value, date(2026, 8, 2))
    assert _vehicle(value, date(2026, 8, 2)) == "Hyundai Creta"
    assert "Hyundai Creta" in image_prompt
    assert "Hyundai Creta" in caption_prompt
    assert "Do not state its price" in caption_prompt


def test_caption_prompt_has_local_seo_and_claim_guardrails(tmp_path):
    _, caption_prompt = _prompts(settings(tmp_path), date(2026, 8, 2))
    assert "Chandigarh" in caption_prompt
    assert "self drive cars in Chandigarh" in caption_prompt
    assert "without keyword stuffing" in caption_prompt
    assert "unverifiable" in caption_prompt
    assert "cheapest" in caption_prompt


def test_image_prompt_request_has_flux_composition_guardrails(tmp_path):
    image_prompt_request, _ = _prompts(settings(tmp_path), date(2026, 8, 2))
    assert "negative space on the left" in image_prompt_request
    assert "vehicle on the right half" in image_prompt_request
    assert "Do not request text" in image_prompt_request
    assert "unsafe driving" in image_prompt_request


def test_offline_dry_run_creates_image(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = run(settings(tmp_path), date(2026, 8, 2))
    assert result["status"] == "dry_run"
    assert (tmp_path / result["image"]).is_file()
