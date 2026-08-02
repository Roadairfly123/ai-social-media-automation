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


def _fit_font(draw: ImageDraw.ImageDraw, text: str, maximum: int, start: int, minimum: int = 16) -> ImageFont.ImageFont:
    for size in range(start, minimum - 1, -2):
        font = _font(size, True)
        if draw.textbbox((0, 0), text, font=font)[2] <= maximum:
            return font
    return _font(minimum, True)


def _centered(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, font: ImageFont.ImageFont, fill: str) -> None:
    bounds = draw.textbbox((0, 0), text, font=font)
    width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
    x = box[0] + (box[2] - box[0] - width) / 2
    y = box[1] + (box[3] - box[1] - height) / 2 - bounds[1]
    draw.text((x, y), text, font=font, fill=fill)


def _benefit_icon(draw: ImageDraw.ImageDraw, center_x: int, kind: str, primary: str) -> None:
    draw.ellipse((center_x - 39, 752, center_x + 39, 830), fill="#EFF6FF", outline=primary, width=4)
    if kind == "support":
        _centered(draw, (center_x - 36, 756, center_x + 36, 826), "24/7", _font(19, True), primary)
    elif kind == "insured":
        draw.polygon([(center_x, 767), (center_x + 24, 776), (center_x + 18, 807), (center_x, 820), (center_x - 18, 807), (center_x - 24, 776)], outline=primary)
        draw.line((center_x - 10, 792, center_x - 2, 801, center_x + 13, 783), fill=primary, width=5, joint="curve")
    elif kind == "gps":
        draw.ellipse((center_x - 17, 768, center_x + 17, 802), outline=primary, width=5)
        draw.ellipse((center_x - 5, 780, center_x + 5, 790), fill=primary)
        draw.polygon([(center_x - 14, 797), (center_x + 14, 797), (center_x, 820)], fill=primary)
    else:
        draw.rounded_rectangle((center_x - 28, 786, center_x + 24, 807), radius=5, outline=primary, width=4)
        draw.rectangle((center_x - 15, 773, center_x + 15, 786), outline=primary, width=4)
        draw.ellipse((center_x - 21, 802, center_x - 9, 814), fill=primary)
        draw.ellipse((center_x + 8, 802, center_x + 20, 814), fill=primary)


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
    # Flux supplies the photorealistic visual; Pillow owns every word and icon.
    canvas = ImageOps.fit(source.convert("RGB"), (1080, 1080), method=Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    for x in range(660):
        alpha = max(0, int(252 * (1 - (x / 660) ** 2)))
        draw.rectangle((x, 0, x + 1, 720), fill=(255, 255, 255, alpha))

    if logo_path.is_file():
        logo = Image.open(logo_path).convert("RGBA")
        logo.thumbnail((132, 132), Image.Resampling.LANCZOS)
        draw.ellipse((33, 28, 181, 176), fill=(255, 255, 255, 242), outline=primary_color, width=3)
        overlay.alpha_composite(logo, (41 + (132 - logo.width) // 2, 36 + (132 - logo.height) // 2))

    draw.text((48, 194), brand_name.upper(), font=_fit_font(draw, brand_name.upper(), 500, 31), fill=primary_color)
    draw.text((48, 257), "DRIVE YOUR", font=_font(55, True), fill="#111827")
    draw.text((48, 316), "ADVENTURE", font=_font(67, True), fill=primary_color)
    draw.text((50, 397), vehicle_name.upper(), font=_fit_font(draw, vehicle_name.upper(), 500, 37, 22), fill="#111827")
    draw.text((50, 450), "SELF DRIVE CARS IN CHANDIGARH", font=_font(21, True), fill=primary_color)
    draw.line((50, 488, 390, 488), fill=primary_color, width=4)
    draw.rounded_rectangle((50, 525, 286, 600), radius=15, fill=primary_color)
    _centered(draw, (50, 525, 286, 600), call_to_action.upper(), _font(28, True), secondary_color)
    draw.text((50, 623), "Punjab doorstep delivery available", font=_font(20, True), fill="#334155")

    draw.rounded_rectangle((28, 708, 1052, 947), radius=30, fill=(255, 255, 255, 248), outline="#BFDBFE", width=3)
    draw.text((54, 726), "EVERY RIDE INCLUDES", font=_font(21, True), fill=primary_color)
    benefits = [(152, "support", "24/7 SUPPORT"), (410, "insured", "INSURED VEHICLES"), (668, "gps", "GPS ENABLED"), (926, "delivery", "DOORSTEP DELIVERY")]
    for center_x, kind, label in benefits:
        _benefit_icon(draw, center_x, kind, primary_color)
        _centered(draw, (center_x - 116, 845, center_x + 116, 889), label, _fit_font(draw, label, 220, 18, 14), "#111827")
    _centered(draw, (45, 904, 1035, 934), "Valid driving documents and security deposit required. Terms apply.", _font(16), "#475569")

    clean_site = website.removeprefix("https://").removeprefix("http://").rstrip("/")
    draw.rectangle((0, 965, 1080, 1080), fill=primary_color)
    draw.text((46, 986), "CALL & WHATSAPP", font=_font(17, True), fill="#DBEAFE")
    draw.text((46, 1014), phone, font=_font(28, True), fill=secondary_color)
    site_font = _fit_font(draw, clean_site, 420, 29, 20)
    site_width = draw.textbbox((0, 0), clean_site, font=site_font)[2]
    draw.text((1034 - site_width, 1011), clean_site, font=site_font, fill=secondary_color)
    return Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
