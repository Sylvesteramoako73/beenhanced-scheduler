import os
import logging

from PIL import Image, ImageDraw, ImageFont, ImageEnhance

from config import LOGO_PATH, CLINIC_NAME, TEMP_DIR

logger = logging.getLogger(__name__)


def brand_image(input_path: str) -> str:
    img = Image.open(input_path).convert("RGBA")
    img = _crop_to_square(img, 1080)
    img = _add_bottom_bar(img)
    img = _add_logo(img)

    output_path = os.path.join(TEMP_DIR, f"branded_{os.path.basename(input_path)}")
    img.convert("RGB").save(output_path, "JPEG", quality=95)
    logger.info(f"Branded image saved: {output_path}")
    return output_path


def brand_video(input_path: str) -> str:
    try:
        from moviepy.editor import VideoFileClip, ImageClip, CompositeVideoClip

        clip = VideoFileClip(input_path)
        layers = [clip]

        if os.path.exists(LOGO_PATH):
            logo = (
                ImageClip(LOGO_PATH)
                .set_duration(clip.duration)
                .resize(width=clip.w // 6)
                .set_position(("right", "bottom"))
                .margin(right=20, bottom=20, opacity=0)
                .set_opacity(0.85)
            )
            layers.append(logo)

        output_path = os.path.join(TEMP_DIR, f"branded_{os.path.basename(input_path)}")
        CompositeVideoClip(layers).write_videofile(
            output_path, codec="libx264", audio_codec="aac", logger=None
        )
        clip.close()
        logger.info(f"Branded video saved: {output_path}")
        return output_path

    except ImportError:
        logger.warning("moviepy not installed — returning original video unbranded")
        return input_path


def _crop_to_square(img: Image.Image, size: int) -> Image.Image:
    w, h = img.size
    min_dim = min(w, h)
    left = (w - min_dim) // 2
    top = (h - min_dim) // 2
    return img.crop((left, top, left + min_dim, top + min_dim)).resize(
        (size, size), Image.LANCZOS
    )


def _add_bottom_bar(img: Image.Image) -> Image.Image:
    bar_h = 80
    w, h = img.size

    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle([(0, h - bar_h), (w, h)], fill=(0, 0, 0, 210))

    try:
        font = ImageFont.truetype("arial.ttf", 30)
    except (IOError, OSError):
        font = ImageFont.load_default()

    text = CLINIC_NAME.upper()
    bbox = draw.textbbox((0, 0), text, font=font)
    tx = (w - (bbox[2] - bbox[0])) // 2
    ty = h - bar_h + (bar_h - (bbox[3] - bbox[1])) // 2
    draw.text((tx, ty), text, fill=(255, 255, 255, 255), font=font)

    return Image.alpha_composite(img, overlay)


def _add_logo(img: Image.Image) -> Image.Image:
    if not os.path.exists(LOGO_PATH):
        return img

    logo = Image.open(LOGO_PATH).convert("RGBA")
    logo.thumbnail((img.width // 5, img.width // 5), Image.LANCZOS)

    r, g, b, a = logo.split()
    a = ImageEnhance.Brightness(a).enhance(0.85)
    logo = Image.merge("RGBA", (r, g, b, a))

    padding = 20
    img.paste(logo, (img.width - logo.width - padding, padding), logo)
    return img
