from datetime import date
from pathlib import Path

from social_automation.config import Settings
from social_automation.pipeline import _prompts, run


def settings(tmp_path: Path) -> Settings:
    return Settings(
        dry_run=True, offline_dry_run=True, log_level="INFO", brand_name="Road Air Fly India",
        business_type="car rental", target_location="Chandigarh", target_audience="families",
        brand_tone="professional", primary_color="#0B1F3A", secondary_color="#FFFFFF",
        phone="+91 123", website="https://example.com", call_to_action="Book today",
        hashtags="#Travel", logo_path=tmp_path / "missing.png",
        brand_config={"content_themes": ["airport transfers"], "prohibited_claims": ["cheapest"]},
        cloudflare_account_id="", cloudflare_api_token="", cloudflare_image_model="image",
        cloudflare_text_model="text", r2_access_key_id="", r2_secret_access_key="",
        r2_bucket_name="", r2_public_base_url="", r2_endpoint_url="", meta_graph_version="v23.0",
        meta_access_token="", facebook_page_id="", instagram_account_id="",
    )


def test_prompts_are_deterministic(tmp_path):
    value = settings(tmp_path)
    assert _prompts(value, date(2026, 8, 2)) == _prompts(value, date(2026, 8, 2))


def test_offline_dry_run_creates_image(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = run(settings(tmp_path), date(2026, 8, 2))
    assert result["status"] == "dry_run"
    assert (tmp_path / result["image"]).is_file()

