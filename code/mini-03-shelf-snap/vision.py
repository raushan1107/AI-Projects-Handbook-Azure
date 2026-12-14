"""
vision.py - two ways to "see" a product photo.

  describe_image() - a MULTIMODAL MODEL (gpt-4.1-mini) looks at the photo and
                     returns catalogue tags as structured JSON. Great at
                     understanding; can occasionally misread small text.
  read_text()      - AZURE AI VISION's OCR ("Read") returns every line of
                     printed text with its exact position and a confidence
                     score. Great at reading; doesn't "understand" anything.

Using both, and comparing them, is a common real-world pattern.
"""

import base64
import io
import os

from azure.ai.vision.imageanalysis import ImageAnalysisClient
from azure.ai.vision.imageanalysis.models import VisualFeatures
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import ClientAuthenticationError, HttpResponseError, ResourceNotFoundError
from dotenv import load_dotenv
from openai import APIConnectionError, AuthenticationError, BadRequestError, NotFoundError, OpenAI, RateLimitError
from PIL import Image, ImageDraw, ImageOps

from schema import ImageTags

load_dotenv()
MAX_SIDE = 1024  # resize big phone photos: fewer image tokens, faster uploads, same results


# ---------------------------------------------------------------------------
# 1. Settings and clients - one Foundry resource, two endpoints, one key
# ---------------------------------------------------------------------------
def get_settings() -> dict:
    env_names = {
        "endpoint": "AZURE_OPENAI_ENDPOINT",
        "services_endpoint": "AZURE_AI_SERVICES_ENDPOINT",
        "api_key": "AZURE_OPENAI_API_KEY",
        "deployment": "AZURE_OPENAI_DEPLOYMENT",
    }
    settings = {key: os.getenv(env, "").strip() for key, env in env_names.items()}
    missing = [env_names[key] for key, value in settings.items() if not value]
    if missing:
        raise RuntimeError(
            f"Missing settings: {', '.join(missing)}. "
            "Copy .env.example to .env and fill in your values (see the M3 page, step 3)."
        )
    return settings


def create_clients(settings: dict) -> tuple[OpenAI, ImageAnalysisClient]:
    model_client = OpenAI(base_url=settings["endpoint"].rstrip("/") + "/openai/v1/",
                          api_key=settings["api_key"])
    # Normally the same key works for both. AZURE_AI_VISION_KEY is only needed if you
    # created a separate Computer Vision resource (see Troubleshooting on the M3 page).
    vision_key = os.getenv("AZURE_AI_VISION_KEY", "").strip() or settings["api_key"]
    vision_client = ImageAnalysisClient(endpoint=settings["services_endpoint"].rstrip("/"),
                                        credential=AzureKeyCredential(vision_key))
    return model_client, vision_client


# ---------------------------------------------------------------------------
# 2. Prepare the photo once, use it for both services
# ---------------------------------------------------------------------------
def prepare_image(raw: bytes) -> bytes:
    """Fix orientation, shrink to MAX_SIDE pixels, and save as JPEG."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))  # keeps the aspect ratio; never enlarges
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=88)
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# 3. Multimodal model -> structured tags
# ---------------------------------------------------------------------------
INSTRUCTIONS = (
    "You catalogue product photos for ShopNest, an Indian home and kitchen store. "
    "Describe only what is visible. Copy printed text exactly. Never guess brand names, "
    "prices or certifications that are not printed on the product."
)


def describe_image(client: OpenAI, deployment: str, image: bytes, detail: str = "high") -> tuple[ImageTags, int]:
    """Send the photo + a short question, get back an ImageTags object."""
    data_url = "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")
    response = client.responses.parse(
        model=deployment,
        instructions=INSTRUCTIONS,
        input=[{
            "role": "user",
            "content": [  # one message can mix text and images
                {"type": "input_text", "text": "Catalogue this product photo."},
                {"type": "input_image", "image_url": data_url, "detail": detail},
            ],
        }],
        text_format=ImageTags,
        temperature=0,  # we want facts, not creativity
        max_output_tokens=700,
        store=False,
    )
    if response.output_parsed is None:
        raise ValueError("The model did not return tags (refusal or answer too long).")
    return response.output_parsed, response.usage.total_tokens


# ---------------------------------------------------------------------------
# 4. Azure AI Vision OCR -> exact text lines with positions
# ---------------------------------------------------------------------------
def read_text(vision_client: ImageAnalysisClient, image: bytes) -> list[dict]:
    """Return [{"text", "confidence", "polygon": [(x, y), ...]}, ...] for every printed line."""
    result = vision_client.analyze(image_data=image, visual_features=[VisualFeatures.READ])
    lines = []
    if result.read is not None:
        for block in result.read.blocks:
            for line in block.lines:
                scores = [w.confidence for w in line.words] or [0.0]
                lines.append({
                    "text": line.text,
                    "confidence": round(sum(scores) / len(scores), 3),  # average of word scores
                    "polygon": [(p.x, p.y) for p in line.bounding_polygon],
                })
    return lines


def draw_boxes(image: bytes, lines: list[dict]) -> Image.Image:
    """Draw each OCR line's polygon on the photo so you can SEE what was read."""
    img = Image.open(io.BytesIO(image)).convert("RGB")
    draw = ImageDraw.Draw(img)
    for line in lines:
        colour = "#1f9d55" if line["confidence"] >= 0.9 else "#e08a00"  # green = sure, amber = check
        draw.polygon(line["polygon"], outline=colour, width=3)
    return img


# ---------------------------------------------------------------------------
# 5. Compare the two readers
# ---------------------------------------------------------------------------
def _norm(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def compare_text(model_lines: list[str], ocr_lines: list[dict]) -> dict:
    """Which OCR lines did the model miss, and what did the model 'see' that OCR didn't?"""
    model_all = _norm(" ".join(model_lines))
    ocr_all = _norm(" ".join(line["text"] for line in ocr_lines))
    return {
        "missed_by_model": [l["text"] for l in ocr_lines if _norm(l["text"]) not in model_all],
        "not_found_by_ocr": [t for t in model_lines if _norm(t) and _norm(t) not in ocr_all],
    }


# ---------------------------------------------------------------------------
# 6. Friendly errors for BOTH services
# ---------------------------------------------------------------------------
def friendly_error(exc: Exception) -> str:
    if isinstance(exc, (AuthenticationError, ClientAuthenticationError)):
        return "🔑 The key was rejected (401). Check AZURE_OPENAI_API_KEY, and that both endpoints belong to the same resource."
    if isinstance(exc, NotFoundError):
        return "🔍 Model not found (404). Check AZURE_OPENAI_DEPLOYMENT and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, ResourceNotFoundError):
        return "🔍 Vision endpoint not found (404). AZURE_AI_SERVICES_ENDPOINT should look like https://<name>.cognitiveservices.azure.com/"
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds and try again."
    if isinstance(exc, APIConnectionError):
        return "🌐 Could not reach Azure OpenAI. Check your internet connection and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, BadRequestError):
        return f"⚠️ The model rejected the request (400): {exc.message}. Is your deployment a vision-capable model?"
    if isinstance(exc, HttpResponseError):
        return (f"⚠️ Azure AI Vision error ({exc.status_code}): {exc.message}. "
                "If it mentions region or feature support, see Troubleshooting on the M3 page.")
    return f"⚠️ {exc}"
