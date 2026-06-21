import base64
import io
import logging
import os
import re
import time
from pathlib import Path
from typing import List, Optional, Tuple

from dotenv import load_dotenv
from huggingface_hub import InferenceClient
from huggingface_hub.errors import HfHubHTTPError
from PIL import Image, ImageFilter

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

logger = logging.getLogger("cutcanvas.huggingface")

HF_MODEL_ID = os.getenv("HF_MODEL_ID", "briaai/RMBG-2.0")
HF_PROVIDER = os.getenv("HF_PROVIDER", "fal-ai")
HF_PROVIDER_FALLBACK = os.getenv("HF_PROVIDER_FALLBACK", "auto")
HF_REQUEST_TIMEOUT = int(os.getenv("HF_REQUEST_TIMEOUT", "120"))
HF_MAX_RETRIES = int(os.getenv("HF_MAX_RETRIES", "3"))
HF_RETRY_BASE_DELAY = float(os.getenv("HF_RETRY_BASE_DELAY", "2.0"))
HF_ENABLE_LOCAL_FALLBACK = os.getenv("HF_ENABLE_LOCAL_FALLBACK", "true").lower() in ("1", "true", "yes")
ENABLE_LOCAL_FALLBACK = os.getenv("ENABLE_LOCAL_FALLBACK", "true").lower() in ("1", "true", "yes")
FAL_KEY = os.getenv("FAL_KEY", "")

# Providers known to support briaai/RMBG-2.0 via image_segmentation
SUPPORTED_PROVIDERS = ["fal-ai", "auto"]

# Direct Inference API fallback (legacy serverless endpoint)
HF_INFERENCE_API_URL = os.getenv(
    "HF_INFERENCE_API_URL",
    f"https://api-inference.huggingface.co/models/{HF_MODEL_ID}",
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8"


class HuggingFaceServiceError(Exception):
    def __init__(self, message: str, status_code: int = 502, details: Optional[dict] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}


def _get_hf_token() -> str:
    token = (os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_API_TOKEN") or "").strip()
    return token


def _mask_token(token: str) -> str:
    if not token:
        return "<missing>"
    if len(token) <= 8:
        return "***"
    return f"{token[:4]}...{token[-4:]}"


def _detect_image_format(image_bytes: bytes) -> str:
    if image_bytes[:8] == PNG_SIGNATURE:
        return "image/png"
    if image_bytes[:2] == JPEG_SIGNATURE:
        return "image/jpeg"
    if image_bytes[:4] == b"RIFF" and len(image_bytes) > 12 and image_bytes[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


def _log_env_config() -> None:
    logger.info(
        "HF config | model=%s | provider=%s | fallback=%s | timeout=%ss | retries=%s | token=%s",
        HF_MODEL_ID,
        HF_PROVIDER,
        HF_PROVIDER_FALLBACK,
        HF_REQUEST_TIMEOUT,
        HF_MAX_RETRIES,
        _mask_token(_get_hf_token()),
    )


def _parse_http_status_from_error(exc: Exception) -> Optional[int]:
    if isinstance(exc, HfHubHTTPError) and exc.response is not None:
        return exc.response.status_code

    match = re.search(r"'(\d{3})'", str(exc))
    if match:
        return int(match.group(1))
    return None


def _extract_error_body(exc: Exception) -> str:
    if isinstance(exc, HfHubHTTPError) and exc.response is not None:
        try:
            return exc.response.text[:2000]
        except Exception:
            pass
    return str(exc)[:2000]


def _map_http_error(status_code: int, body: str, provider: str) -> HuggingFaceServiceError:
    body_lower = body.lower()

    if status_code == 400:
        return HuggingFaceServiceError(
            "Invalid request to Hugging Face API. The image format or size may not be supported.",
            status_code=400,
            details={"provider": provider, "response": body[:500]},
        )
    if status_code == 401:
        return HuggingFaceServiceError(
            "Invalid Hugging Face API token. Verify HUGGINGFACE_API_TOKEN in your .env file.",
            status_code=401,
            details={"provider": provider},
        )
    if status_code == 402:
        return HuggingFaceServiceError(
            "Hugging Face Inference Provider credits exhausted. Add credits at "
            "https://huggingface.co/settings/billing or switch HF_PROVIDER in .env.",
            status_code=402,
            details={"provider": provider, "response": body[:500]},
        )
    if status_code == 403:
        return HuggingFaceServiceError(
            "Access denied by Hugging Face. Your token may lack Inference Providers permission.",
            status_code=403,
            details={"provider": provider, "response": body[:500]},
        )
    if status_code == 404:
        return HuggingFaceServiceError(
            f"Model '{HF_MODEL_ID}' is not available on provider '{provider}'.",
            status_code=404,
            details={"provider": provider, "model": HF_MODEL_ID},
        )
    if status_code == 429:
        return HuggingFaceServiceError(
            "Hugging Face rate limit reached. Please wait a moment and try again.",
            status_code=429,
            details={"provider": provider},
        )
    if status_code == 503:
        if "loading" in body_lower or "estimated_time" in body_lower:
            return HuggingFaceServiceError(
                "Model is loading on Hugging Face. Please retry in a few seconds.",
                status_code=503,
                details={"provider": provider, "retryable": True},
            )
        return HuggingFaceServiceError(
            "Hugging Face service temporarily unavailable.",
            status_code=503,
            details={"provider": provider, "response": body[:500]},
        )
    if status_code >= 500:
        return HuggingFaceServiceError(
            f"Hugging Face server error ({status_code}). Please try again shortly.",
            status_code=502,
            details={"provider": provider, "response": body[:500]},
        )

    return HuggingFaceServiceError(
        f"Hugging Face API error ({status_code}): {body[:300]}",
        status_code=502,
        details={"provider": provider, "response": body[:500]},
    )


def _is_retryable(status_code: Optional[int], body: str) -> bool:
    if status_code in (429, 503, 502, 504):
        return True
    if status_code == 503 and ("loading" in body.lower() or "estimated_time" in body.lower()):
        return True
    return False


def _mask_to_pil(mask) -> Image.Image:
    if isinstance(mask, Image.Image):
        return mask

    if isinstance(mask, str):
        if mask.startswith("data:"):
            mask = mask.split(",", 1)[1]
        mask_bytes = base64.b64decode(mask)
        return Image.open(io.BytesIO(mask_bytes))

    if isinstance(mask, bytes):
        return Image.open(io.BytesIO(mask))

    raise HuggingFaceServiceError(
        f"Unexpected mask type from Hugging Face: {type(mask).__name__}",
        status_code=502,
    )


def _is_image_bytes(data: bytes) -> bool:
    return data[:8] == PNG_SIGNATURE or data[:2] == JPEG_SIGNATURE


def _segments_to_subject_png(image_bytes: bytes, segments) -> bytes:
    if not segments:
        raise HuggingFaceServiceError(
            "No segmentation result returned from Hugging Face API.",
            status_code=502,
        )

    logger.info("Segmentation returned %d segment(s)", len(segments))

    best_segment = max(segments, key=lambda segment: getattr(segment, "score", 0) or 0)
    mask_image = _mask_to_pil(best_segment.mask)

    logger.info(
        "Best segment | label=%s | score=%s | mask_mode=%s | mask_size=%s",
        getattr(best_segment, "label", "?"),
        getattr(best_segment, "score", "?"),
        mask_image.mode,
        mask_image.size,
    )

    # fal-ai returns a ready-made RGBA cutout PNG for RMBG-2.0
    if mask_image.mode == "RGBA":
        alpha = mask_image.split()[3]
        if alpha.getextrema()[1] > 0:
            output = io.BytesIO()
            mask_image.save(output, format="PNG", optimize=True)
            logger.info("Using RGBA cutout directly from provider (%d bytes)", output.tell())
            return output.getvalue()

    original = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    alpha_mask = mask_image.convert("L")

    if alpha_mask.size != original.size:
        alpha_mask = alpha_mask.resize(original.size, Image.LANCZOS)

    subject = original.copy()
    subject.putalpha(alpha_mask)

    output = io.BytesIO()
    subject.save(output, format="PNG", optimize=True)
    logger.info("Built subject PNG from grayscale mask (%d bytes)", output.tell())
    return output.getvalue()


def _validate_subject_png(subject_bytes: bytes) -> bytes:
    if not _is_image_bytes(subject_bytes):
        raise HuggingFaceServiceError(
            "Hugging Face response is not a valid image. The model may have returned an error payload.",
            status_code=502,
        )

    try:
        with Image.open(io.BytesIO(subject_bytes)) as img:
            img.verify()
    except Exception as exc:
        raise HuggingFaceServiceError(
            "Hugging Face returned data that could not be parsed as an image.",
            status_code=502,
        ) from exc

    return subject_bytes


def _build_client(provider: str, token: str) -> InferenceClient:
    kwargs = {"api_key": token, "timeout": HF_REQUEST_TIMEOUT}
    if provider and provider != "none":
        kwargs["provider"] = provider
    return InferenceClient(**kwargs)


def _call_image_segmentation(client: InferenceClient, image_bytes: bytes, provider: str):
    content_type = _detect_image_format(image_bytes)
    logger.info(
        "HF request | provider=%s | model=%s | image_bytes=%d | content_type=%s",
        provider,
        HF_MODEL_ID,
        len(image_bytes),
        content_type,
    )

    segments = client.image_segmentation(image_bytes, model=HF_MODEL_ID)

    logger.info("HF response | provider=%s | status=200 | segments=%d", provider, len(segments))
    return segments


def _call_fal_direct_api(image_bytes: bytes) -> bytes:
    """Direct fal.ai BRIA RMBG 2.0 — uses FAL_KEY (separate from HF Inference credits)."""
    if not FAL_KEY:
        raise HuggingFaceServiceError(
            "HF Inference credits exhausted. Set FAL_KEY in .env for direct fal.ai access, "
            "or add credits at https://huggingface.co/settings/billing",
            status_code=402,
        )

    import httpx

    try:
        import fal_client
    except ImportError as exc:
        raise HuggingFaceServiceError(
            "fal-client package not installed. Run: pip install fal-client",
            status_code=503,
        ) from exc

    content_type = _detect_image_format(image_bytes)
    logger.info(
        "FAL direct API | model=fal-ai/bria/background/remove | image_bytes=%d | content_type=%s",
        len(image_bytes),
        content_type,
    )

    try:
        os.environ.setdefault("FAL_KEY", FAL_KEY)
        image_url = fal_client.upload(image_bytes, content_type)
        logger.info("FAL upload complete | url=%s", image_url[:80])

        result = fal_client.subscribe(
            "fal-ai/bria/background/remove",
            arguments={"image_url": image_url},
        )
        logger.info("FAL response received | keys=%s", list(result.keys()) if isinstance(result, dict) else type(result))

        output_url = None
        if isinstance(result, dict):
            image_data = result.get("image") or {}
            if isinstance(image_data, dict):
                output_url = image_data.get("url")
            elif isinstance(image_data, str):
                output_url = image_data

        if not output_url:
            raise HuggingFaceServiceError(
                f"Unexpected fal.ai response format: {str(result)[:300]}",
                status_code=502,
            )

        logger.info("FAL downloading result | url=%s", output_url[:80])
        with httpx.Client(timeout=HF_REQUEST_TIMEOUT) as http:
            response = http.get(output_url)
            response.raise_for_status()

        if not _is_image_bytes(response.content):
            raise HuggingFaceServiceError(
                "fal.ai returned a non-image response.",
                status_code=502,
            )

        logger.info("FAL direct API success | output_bytes=%d", len(response.content))
        return response.content

    except HuggingFaceServiceError:
        raise
    except Exception as exc:
        message = str(exc)
        logger.error("FAL direct API error: %s", message[:500])
        if "401" in message or "unauthorized" in message.lower():
            raise HuggingFaceServiceError(
                "Invalid FAL_KEY. Get your key at https://fal.ai/dashboard/keys",
                status_code=401,
            ) from exc
        raise HuggingFaceServiceError(
            f"fal.ai API error: {message[:300]}",
            status_code=502,
        ) from exc


def _call_local_rembg(image_bytes: bytes) -> bytes:
    """Local CPU fallback when all cloud providers fail."""
    logger.info("Using local rembg fallback | image_bytes=%d", len(image_bytes))

    try:
        from rembg import remove as rembg_remove
    except ImportError as exc:
        raise HuggingFaceServiceError(
            "Local fallback unavailable. Install rembg: pip install rembg",
            status_code=503,
        ) from exc

    try:
        output = rembg_remove(image_bytes)
        if not output or not _is_image_bytes(output):
            raise HuggingFaceServiceError(
                "Local rembg returned invalid output.",
                status_code=502,
            )
        logger.info("Local rembg success | output_bytes=%d", len(output))
        return output
    except HuggingFaceServiceError:
        raise
    except Exception as exc:
        logger.error("Local rembg error: %s", exc)
        raise HuggingFaceServiceError(
            f"Local background removal failed: {str(exc)[:300]}",
            status_code=502,
        ) from exc


def _get_fal_key() -> str:
    return (os.getenv("FAL_KEY") or os.getenv("FAL_API_KEY") or "").strip()


def _call_fal_direct_api(image_bytes: bytes) -> bytes:
    """Direct fal.ai BRIA RMBG 2.0 — uses FAL_KEY, not HF Inference credits."""
    import httpx

    fal_key = _get_fal_key()
    if not fal_key:
        raise HuggingFaceServiceError(
            "FAL_KEY not configured. Get a free key at https://fal.ai/dashboard/keys",
            status_code=503,
        )

    try:
        import fal_client
    except ImportError as exc:
        raise HuggingFaceServiceError(
            "fal-client package not installed. Run: pip install fal-client",
            status_code=503,
        ) from exc

    content_type = _detect_image_format(image_bytes)
    logger.info(
        "FAL direct API | model=fal-ai/bria/background/remove | image_bytes=%d | content_type=%s",
        len(image_bytes),
        content_type,
    )

    os.environ["FAL_KEY"] = fal_key

    try:
        image_url = fal_client.upload(image_bytes, content_type)
        logger.info("FAL upload complete | url=%s", image_url[:80])

        result = fal_client.subscribe(
            "fal-ai/bria/background/remove",
            arguments={"image_url": image_url},
        )
    except Exception as exc:
        message = str(exc)
        logger.error("FAL direct API error: %s", message[:500])
        if "401" in message or "unauthorized" in message.lower():
            raise HuggingFaceServiceError(
                "Invalid FAL_KEY. Verify your key at https://fal.ai/dashboard/keys",
                status_code=401,
            ) from exc
        if "402" in message or "payment" in message.lower() or "credit" in message.lower():
            raise HuggingFaceServiceError(
                "fal.ai credits exhausted. Add credits at https://fal.ai/dashboard/billing",
                status_code=402,
            ) from exc
        raise HuggingFaceServiceError(
            f"fal.ai API error: {message[:300]}",
            status_code=502,
        ) from exc

    logger.info("FAL response | keys=%s", list(result.keys()) if isinstance(result, dict) else type(result))

    output_url = None
    if isinstance(result, dict):
        image_data = result.get("image") or {}
        if isinstance(image_data, dict):
            output_url = image_data.get("url")
        elif isinstance(image_data, str):
            output_url = image_data

    if not output_url:
        raise HuggingFaceServiceError(
            f"fal.ai returned unexpected response: {str(result)[:300]}",
            status_code=502,
        )

    try:
        with httpx.Client(timeout=HF_REQUEST_TIMEOUT) as http:
            response = http.get(output_url)
            response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise HuggingFaceServiceError("fal.ai result download timed out.", status_code=504) from exc
    except httpx.HTTPError as exc:
        raise HuggingFaceServiceError(
            f"Failed to download fal.ai result: {exc}",
            status_code=502,
        ) from exc

    logger.info(
        "FAL result downloaded | status=%s | bytes=%d",
        response.status_code,
        len(response.content),
    )

    if not _is_image_bytes(response.content):
        raise HuggingFaceServiceError(
            "fal.ai returned non-image data.",
            status_code=502,
        )

    return response.content


def _call_local_rembg(image_bytes: bytes) -> bytes:
    """Local CPU fallback when all cloud providers fail."""
    logger.warning("Using local rembg fallback (HF_ENABLE_LOCAL_FALLBACK=true)")

    try:
        from rembg import remove as rembg_remove
    except ImportError as exc:
        raise HuggingFaceServiceError(
            "Local fallback unavailable. Install rembg: pip install rembg",
            status_code=503,
        ) from exc

    try:
        output = rembg_remove(image_bytes)
    except Exception as exc:
        raise HuggingFaceServiceError(
            f"Local background removal failed: {str(exc)[:300]}",
            status_code=502,
        ) from exc

    if not _is_image_bytes(output):
        raise HuggingFaceServiceError(
            "Local rembg returned invalid image data.",
            status_code=502,
        )

    logger.info("Local rembg complete | output_bytes=%d", len(output))
    return output


def _call_direct_inference_api(image_bytes: bytes, token: str) -> bytes:
    import httpx

    content_type = _detect_image_format(image_bytes)
    url = HF_INFERENCE_API_URL
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": content_type,
        "Accept": "image/png",
    }

    logger.info(
        "HF direct API fallback | url=%s | image_bytes=%d | content_type=%s | headers=%s",
        url,
        len(image_bytes),
        content_type,
        {k: (_mask_token(v) if k == "Authorization" else v) for k, v in headers.items()},
    )

    try:
        with httpx.Client(timeout=HF_REQUEST_TIMEOUT) as http:
            response = http.post(url, headers=headers, content=image_bytes)
    except httpx.TimeoutException as exc:
        logger.error("HF direct API timeout after %ss", HF_REQUEST_TIMEOUT)
        raise HuggingFaceServiceError(
            "Hugging Face request timed out. Try a smaller image or retry shortly.",
            status_code=504,
        ) from exc
    except httpx.RequestError as exc:
        logger.error("HF direct API connection error: %s", exc)
        raise HuggingFaceServiceError(
            f"Unable to reach Hugging Face API: {exc}",
            status_code=502,
        ) from exc

    logger.info(
        "HF direct API response | status=%s | content_type=%s | body_bytes=%d",
        response.status_code,
        response.headers.get("content-type", "?"),
        len(response.content),
    )

    if response.status_code != 200:
        body = response.text[:2000]
        logger.error("HF direct API error body: %s", body)
        raise _map_http_error(response.status_code, body, "hf-inference-direct")

    if _is_image_bytes(response.content):
        return response.content

    try:
        payload = response.json()
        if isinstance(payload, dict) and payload.get("error"):
            raise HuggingFaceServiceError(payload["error"], status_code=502)
    except HuggingFaceServiceError:
        raise
    except Exception:
        pass

    raise HuggingFaceServiceError(
        "Direct Inference API returned a non-image response.",
        status_code=502,
        details={"body_preview": response.text[:300]},
    )


def _attempt_with_provider(
    provider: str,
    token: str,
    image_bytes: bytes,
) -> bytes:
    client = _build_client(provider, token)
    last_exc: Optional[Exception] = None

    for attempt in range(1, HF_MAX_RETRIES + 1):
        try:
            segments = _call_image_segmentation(client, image_bytes, provider)
            subject_bytes = _segments_to_subject_png(image_bytes, segments)
            return _validate_subject_png(subject_bytes)

        except HuggingFaceServiceError:
            raise

        except Exception as exc:
            last_exc = exc
            status_code = _parse_http_status_from_error(exc)
            body = _extract_error_body(exc)

            logger.error(
                "HF attempt %d/%d failed | provider=%s | status=%s | error=%s | body=%s",
                attempt,
                HF_MAX_RETRIES,
                provider,
                status_code,
                type(exc).__name__,
                body[:500],
            )

            if status_code is not None:
                mapped = _map_http_error(status_code, body, provider)
                if not _is_retryable(status_code, body) or attempt == HF_MAX_RETRIES:
                    raise mapped from exc
            elif attempt == HF_MAX_RETRIES:
                if "timeout" in str(exc).lower():
                    raise HuggingFaceServiceError(
                        "Hugging Face request timed out. Try a smaller image or retry shortly.",
                        status_code=504,
                    ) from exc
                raise HuggingFaceServiceError(
                    f"Hugging Face API error: {str(exc)[:300]}",
                    status_code=502,
                ) from exc

            delay = HF_RETRY_BASE_DELAY * (2 ** (attempt - 1))
            logger.info("Retrying in %.1fs...", delay)
            time.sleep(delay)

    raise HuggingFaceServiceError(
        f"Background removal failed after {HF_MAX_RETRIES} attempts.",
        status_code=502,
    ) from last_exc


def _provider_chain() -> List[str]:
    chain = []
    for provider in [HF_PROVIDER, HF_PROVIDER_FALLBACK, "auto"]:
        if provider and provider not in chain:
            chain.append(provider)
    return chain


def remove_background(image_bytes: bytes) -> bytes:
    token = _get_hf_token()
    if not token:
        raise HuggingFaceServiceError(
            "Hugging Face API token is not configured. Set HUGGINGFACE_API_TOKEN in your .env file.",
            status_code=503,
        )

    if not image_bytes:
        raise HuggingFaceServiceError("Empty image data received.", status_code=400)

    _log_env_config()
    logger.info(
        "Starting background removal | image_bytes=%d | format=%s",
        len(image_bytes),
        _detect_image_format(image_bytes),
    )

    errors: List[str] = []
    non_retryable = False

    for provider in _provider_chain():
        if provider not in SUPPORTED_PROVIDERS and provider != HF_PROVIDER:
            logger.warning("Provider '%s' may not support %s — trying anyway", provider, HF_MODEL_ID)

        try:
            logger.info("Trying provider: %s", provider)
            return _attempt_with_provider(provider, token, image_bytes)
        except HuggingFaceServiceError as exc:
            errors.append(f"{provider}: {exc.message}")
            logger.warning("Provider '%s' failed: %s", provider, exc.message)
            if exc.status_code in (400, 401, 403):
                non_retryable = True
                raise
            continue

    # Fallback 1: direct fal.ai API (uses FAL_KEY, separate from HF credits)
    if _get_fal_key():
        try:
            logger.info("Falling back to direct fal.ai API (FAL_KEY)")
            subject_bytes = _call_fal_direct_api(image_bytes)
            return _validate_subject_png(subject_bytes)
        except HuggingFaceServiceError as exc:
            errors.append(f"fal-direct: {exc.message}")
            logger.warning("FAL direct fallback failed: %s", exc.message)
            if exc.status_code in (400, 401, 403):
                raise

    # Fallback 2: direct Hugging Face Inference API
    try:
        logger.info("Falling back to direct Hugging Face Inference API")
        subject_bytes = _call_direct_inference_api(image_bytes, token)
        return _validate_subject_png(subject_bytes)
    except HuggingFaceServiceError as exc:
        errors.append(f"hf-direct: {exc.message}")
        logger.warning("HF direct API fallback failed: %s", exc.message)

    # Fallback 3: local rembg (CPU, no API needed)
    if HF_ENABLE_LOCAL_FALLBACK:
        try:
            logger.info("Falling back to local rembg processor")
            subject_bytes = _call_local_rembg(image_bytes)
            return _validate_subject_png(subject_bytes)
        except HuggingFaceServiceError as exc:
            errors.append(f"local-rembg: {exc.message}")
            logger.error("Local rembg fallback failed: %s", exc.message)

    logger.error("All providers failed: %s", " | ".join(errors))

    # Build actionable error message
    if any("402" in e or "credit" in e.lower() for e in errors):
        raise HuggingFaceServiceError(
            "Hugging Face Inference credits exhausted. Options: "
            "(1) Add credits at https://huggingface.co/settings/billing, "
            "(2) Set FAL_KEY in .env for direct fal.ai access (https://fal.ai/dashboard/keys), "
            "(3) Keep HF_ENABLE_LOCAL_FALLBACK=true for free local processing.",
            status_code=402,
            details={"attempts": errors},
        )

    raise HuggingFaceServiceError(
        "Background removal failed on all providers. " + (errors[-1] if errors else "Unknown error."),
        status_code=502,
        details={"attempts": errors},
    )


def generate_background(original_bytes: bytes, subject_bytes: bytes) -> bytes:
    original = Image.open(io.BytesIO(original_bytes)).convert("RGBA")
    subject = Image.open(io.BytesIO(subject_bytes)).convert("RGBA")

    if subject.size != original.size:
        subject = subject.resize(original.size, Image.LANCZOS)

    alpha = subject.split()[3]
    background_mask = Image.eval(alpha, lambda value: 255 - value)
    blurred = original.filter(ImageFilter.GaussianBlur(radius=28))
    background = Image.composite(blurred, original, background_mask).convert("RGB")

    output = io.BytesIO()
    background.save(output, format="PNG", optimize=True)
    return output.getvalue()


def get_image_dimensions(image_bytes: bytes) -> Tuple[int, int]:
    with Image.open(io.BytesIO(image_bytes)) as image:
        return image.size


def check_connection() -> dict:
    """Health-check Hugging Face configuration and connectivity."""
    token = _get_hf_token()
    result = {
        "token_configured": bool(token),
        "model": HF_MODEL_ID,
        "provider": HF_PROVIDER,
        "fallback": HF_PROVIDER_FALLBACK,
        "providers_supported": SUPPORTED_PROVIDERS,
        "status": "unknown",
    }

    if not token:
        result["status"] = "error"
        result["message"] = "HUGGINGFACE_API_TOKEN not set"
        return result

    try:
        img = Image.new("RGB", (64, 64), "#5BB1CD")
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        test_bytes = buf.getvalue()

        subject = remove_background(test_bytes)
        result["status"] = "ok"
        result["message"] = "Connection successful"
        result["test_output_bytes"] = len(subject)
    except HuggingFaceServiceError as exc:
        result["status"] = "error"
        result["message"] = exc.message
        result["status_code"] = exc.status_code
        result["details"] = exc.details

    return result
