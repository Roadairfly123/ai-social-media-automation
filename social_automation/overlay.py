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
    call_to_action: str,
    phone: str,
    primary_color: str,
    secondary_color: str,
    logo_path: Path,
) -> Image.Image:
    canvas = ImageOps.fit(source.convert("RGB"), (1080, 1080), method=Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 850, 1080, 1080), fill=primary_color + "E8")
    draw.text((55, 885), brand_name, font=_font(48, True), fill=secondary_color)
    draw.text((55, 953), call_to_action, font=_font(30, True), fill=secondary_color)
    draw.text((55, 1005), phone, font=_font(25), fill=secondary_color)
    if logo_path.is_file():
        logo = Image.open(logo_path).convert("RGBA")
        logo.thumbnail((180, 180), Image.Resampling.LANCZOS)
        mask = Image.new("L", logo.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, logo.width - 1, logo.height - 1), fill=255)
        logo.putalpha(mask)
        overlay.alpha_composite(logo, (1080 - logo.width - 55, 875))
    return Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")

