from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def apply_brand_overlay(
    source: Image.Image,
    brand_name: str,
    vehicle_name: str,
    call_to_action: str,
    phone: str,
    website: str,
    primary_color: str,
    secondary_color: str,
    logo_path: Path,
) -> Image.Image:
    canvas = ImageOps.fit(source.convert("RGB"), (1080, 1080), method=Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    # Soft white campaign panel preserves the car while keeping all real text crisp.
    for y in range(700, 1080):
        alpha = min(248, int((y - 700) / 220 * 248))
        draw.rectangle((0, y, 1080, y + 1), fill=(255, 255, 255, alpha))
    draw.rounded_rectangle((35, 790, 1045, 1045), radius=28, fill=(255, 255, 255, 242), outline=primary_color, width=3)
    draw.text((70, 820), brand_name.upper(), font=_font(31, True), fill=primary_color)
    draw.text((70, 866), vehicle_name, font=_font(48, True), fill="#111827")
    draw.text((70, 930), "24/7 SUPPORT  •  GPS ENABLED  •  INSURED VEHICLES  •  PUNJAB DELIVERY", font=_font(18, True), fill=primary_color)
    draw.rounded_rectangle((775, 817, 1005, 895), radius=18, fill=primary_color)
    cta_box = draw.textbbox((0, 0), call_to_action.upper(), font=_font(29, True))
    cta_width = cta_box[2] - cta_box[0]
    draw.text((890 - cta_width / 2, 838), call_to_action.upper(), font=_font(29, True), fill=secondary_color)
    clean_site = website.removeprefix("https://").removeprefix("http://").rstrip("/")
    draw.text((70, 985), f"CALL & WHATSAPP  {phone}", font=_font(22, True), fill="#111827")
    site_box = draw.textbbox((0, 0), clean_site, font=_font(22, True))
    draw.text((1005 - (site_box[2] - site_box[0]), 985), clean_site, font=_font(22, True), fill=primary_color)
    if logo_path.is_file():
        logo = Image.open(logo_path).convert("RGBA")
        logo.thumbnail((145, 145), Image.Resampling.LANCZOS)
        mask = Image.new("L", logo.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, logo.width - 1, logo.height - 1), fill=255)
        logo.putalpha(mask)
        badge_x, badge_y = 45, 45
        draw.ellipse((badge_x - 8, badge_y - 8, badge_x + logo.width + 8, badge_y + logo.height + 8), fill=(255, 255, 255, 240), outline=primary_color, width=3)
        overlay.alpha_composite(logo, (badge_x, badge_y))
    return Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")

