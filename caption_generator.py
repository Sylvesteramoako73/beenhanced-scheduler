import logging
import anthropic
from config import ANTHROPIC_API_KEY

logger = logging.getLogger(__name__)

HASHTAGS = [
    "#BeEnhanced", "#AestheticClinic", "#SubtleEnhancements", "#TimelessResults",
    "#DermalFillers", "#AntiWrinkle", "#SkinGoals", "#NaturalBeauty",
    "#AestheticNurse", "#BeautyClinic", "#Aesthetics", "#BeforeAndAfter",
    "#ConfidenceBoost", "#UKAesthetics", "#CosmeticTreatments", "#GlowUp",
    "#LipFillers", "#PDOThreads", "#IVTherapy", "#TeethWhitening",
]

TREATMENT_KEYWORDS = {
    "lip fillers": ["lip", "lips", "pout"],
    "anti-wrinkle injections": ["wrinkle", "botox", "forehead", "lines", "frown"],
    "PDO thread lift": ["thread", "pdo", "lift", "lifting"],
    "IV therapy": ["iv", "drip", "infusion", "vitamin"],
    "fat dissolving": ["fat", "dissolve", "jawline", "chin", "double"],
    "teeth whitening": ["teeth", "whitening", "smile"],
    "dermal fillers": ["filler", "volume", "cheek", "jaw"],
}


def generate_caption(filename: str, is_video: bool = False) -> str:
    if not ANTHROPIC_API_KEY:
        logger.warning("ANTHROPIC_API_KEY not set — using fallback caption")
        return _fallback_caption()

    try:
        treatment = _detect_treatment(filename)
        media_type = "Reel/video" if is_video else "before and after photo"

        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=200,
            messages=[{
                "role": "user",
                "content": (
                    f"Write an Instagram/TikTok caption for Be Enhanced, a premium UK aesthetic clinic.\n"
                    f"Treatment: {treatment or 'aesthetic treatment'}\n"
                    f"Media: {media_type}\n"
                    f"Brand voice: professional, warm, confident — never pushy or clinical.\n"
                    f"Tagline: 'Subtle enhancements, Timeless results'\n\n"
                    f"Rules: 2-3 sentences max. End with a soft CTA to book a consultation. "
                    f"Max 2 emojis. No hashtags — they are added separately. "
                    f"Output caption text only."
                )
            }]
        )

        caption_text = message.content[0].text.strip()
        return f"{caption_text}\n\n{' '.join(HASHTAGS[:14])}"

    except Exception as e:
        logger.error(f"Caption generation failed: {e}")
        return _fallback_caption()


def _detect_treatment(filename: str) -> str | None:
    lower = filename.lower()
    for treatment, keywords in TREATMENT_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            return treatment
    return None


def _fallback_caption() -> str:
    return (
        "Subtle enhancements, timeless results. ✨ "
        "Every treatment is tailored to you — because confidence looks different on everyone. "
        "Book your free consultation today.\n\n"
        + " ".join(HASHTAGS[:14])
    )
