from pathlib import Path

from PIL import Image

from social_automation.overlay import apply_brand_overlay


def test_overlay_outputs_square_rgb_image():
    result = apply_brand_overlay(
        Image.new("RGB", (1600, 900), "#CCCCCC"),
        "Example Brand", "Book today", "+91 12345", "#0B1F3A", "#FFFFFF", Path("missing.png"),
    )
    assert result.size == (1080, 1080)
    assert result.mode == "RGB"

