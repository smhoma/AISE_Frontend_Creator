from __future__ import annotations

import base64
import html
import io
import json
import re
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

from app.schemas.frontend_generation import FrontendFiles, ScreenshotAnalysis
from core.config import Settings
from infra.llm.client import ModelRequestError, OpenAIClient

MAX_IMAGE_DIMENSION = 1600


@dataclass(frozen=True)
class GeneratedFrontend:
    html: str
    css: str
    js: str
    analysis: ScreenshotAnalysis


class GenerationError(RuntimeError):
    """Raised when the screenshot cannot be converted into frontend files."""


def load_prompt(filename: str, config: Settings | None = None) -> str:
    settings = config or Settings.from_env()
    prompt_path = settings.PROMPT_DIR / filename
    try:
        return prompt_path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise GenerationError(f"Prompt file could not be loaded: {prompt_path}") from exc


def default_model() -> str:
    return Settings.from_env().VLM_MODEL


def default_base_url() -> str:
    return Settings.from_env().BASE_URL


def make_openai_client(config: Settings | None = None) -> OpenAIClient:
    try:
        return OpenAIClient(config=config)
    except ValueError as exc:
        raise GenerationError(str(exc)) from exc


def image_to_data_url(image: Image.Image, max_dimension: int = MAX_IMAGE_DIMENSION) -> str:
    if image is None:
        raise ValueError("تصویر ورودی خالی است.")

    normalized = image.convert("RGBA")
    white_background = Image.new("RGBA", normalized.size, (255, 255, 255, 255))
    white_background.alpha_composite(normalized)
    normalized = white_background.convert("RGB")

    width, height = normalized.size
    longest_edge = max(width, height)
    if longest_edge > max_dimension:
        scale = max_dimension / longest_edge
        next_size = (max(1, int(width * scale)), max(1, int(height * scale)))
        normalized = normalized.resize(next_size, Image.Resampling.LANCZOS)

    buffer = io.BytesIO()
    normalized.save(buffer, format="JPEG", quality=90, optimize=True)
    payload = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{payload}"


def strip_markdown_fence(text: str) -> str:
    cleaned = text.strip()
    match = re.fullmatch(r"```(?:json|html|javascript|js|css)?\s*(.*?)\s*```", cleaned, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return cleaned


def extract_json_object(text: str) -> dict[str, Any]:
    cleaned = strip_markdown_fence(text)

    try:
        loaded = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise GenerationError("خروجی مدل JSON معتبر نیست.") from None
        try:
            loaded = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise GenerationError(f"خروجی مدل JSON معتبر نیست: {exc}") from exc

    if not isinstance(loaded, dict):
        raise GenerationError("خروجی JSON باید یک object باشد.")
    return loaded


def parse_frontend_json(text: str) -> tuple[str, str, str]:
    payload = extract_json_object(text)
    try:
        files = FrontendFiles.model_validate(payload)
    except Exception as exc:
        raise GenerationError(f"خروجی مدل با ساختار HTML/CSS/JS سازگار نیست: {exc}") from exc
    return strip_markdown_fence(files.html), strip_markdown_fence(files.css), strip_markdown_fence(files.js)


def ensure_html_contract(document: str) -> str:
    html_document = document.strip()
    lower = html_document.lower()

    if "<!doctype" not in lower:
        html_document = "<!DOCTYPE html>\n" + html_document
        lower = html_document.lower()

    if "style.css" not in lower:
        stylesheet = '  <link rel="stylesheet" href="style.css">'
        if "</head>" in lower:
            html_document = re.sub(r"</head>", stylesheet + "\n</head>", html_document, count=1, flags=re.IGNORECASE)
        else:
            html_document = html_document.replace("<body", "<head>\n" + stylesheet + "\n</head>\n<body", 1)
        lower = html_document.lower()

    if "script.js" not in lower:
        script = '  <script src="script.js"></script>'
        if "</body>" in lower:
            html_document = re.sub(r"</body>", script + "\n</body>", html_document, count=1, flags=re.IGNORECASE)
        else:
            html_document += "\n" + script

    return html_document


def build_preview_document(document: str, css: str, js: str) -> str:
    preview = document
    preview = re.sub(
        r'<link\b[^>]*href=["\'](?:\.\/)?style\.css["\'][^>]*>\s*',
        "",
        preview,
        flags=re.IGNORECASE,
    )
    preview = re.sub(
        r'<script\b[^>]*src=["\'](?:\.\/)?script\.js["\'][^>]*>\s*</script>\s*',
        "",
        preview,
        flags=re.IGNORECASE,
    )

    style_tag = f"<style>\n{css}\n</style>"
    script_tag = f"<script>\n{js}\n</script>" if js.strip() else ""

    if "</head>" in preview.lower():
        preview = re.sub(r"</head>", style_tag + "\n</head>", preview, count=1, flags=re.IGNORECASE)
    else:
        preview = style_tag + "\n" + preview

    if script_tag:
        if "</body>" in preview.lower():
            preview = re.sub(r"</body>", script_tag + "\n</body>", preview, count=1, flags=re.IGNORECASE)
        else:
            preview += "\n" + script_tag

    return preview


def iframe_preview(document: str, css: str, js: str) -> str:
    srcdoc = html.escape(build_preview_document(document, css, js), quote=True)
    return (
        '<iframe sandbox="allow-scripts" '
        'style="width:100%;height:720px;border:1px solid #d9dee7;border-radius:8px;background:white;" '
        f'srcdoc="{srcdoc}"></iframe>'
    )


def build_output_zip(document: str, css: str, js: str) -> str:
    output_dir = Path(tempfile.mkdtemp(prefix="screenshot_frontend_"))
    files = {
        "index.html": document,
        "style.css": css,
        "script.js": js,
    }

    for filename, content in files.items():
        (output_dir / filename).write_text(content, encoding="utf-8")

    zip_path = output_dir / "frontend-output.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for filename in files:
            archive.write(output_dir / filename, arcname=filename)

    return str(zip_path)


def analysis_to_markdown(analysis: ScreenshotAnalysis) -> str:
    parts = [
        ("Page Structure", analysis.page_structure),
        ("Typography", analysis.typography),
        ("Colors", analysis.colors),
        ("Spacing And Layout", analysis.spacing_and_layout),
        ("Responsive Behavior", analysis.responsive_behavior),
    ]
    markdown = "\n\n".join(f"## {title}\n\n{value}" for title, value in parts)
    if analysis.components:
        markdown += "\n\n## Components\n\n" + "\n".join(f"- {item}" for item in analysis.components)
    if analysis.interactions:
        markdown += "\n\n## Interactions\n\n" + "\n".join(f"- {item}" for item in analysis.interactions)
    if analysis.missing_assets:
        markdown += "\n\n## Missing Assets\n\n" + "\n".join(f"- {item}" for item in analysis.missing_assets)
    return markdown


def _image_message_part(data_url: str) -> dict[str, Any]:
    return {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}}


def _user_text_part(text: str) -> dict[str, str]:
    return {"type": "text", "text": text}


def generate_frontend(
    image: Image.Image,
    instructions: str,
    model: str,
    temperature: float,
    client: OpenAIClient | None = None,
) -> GeneratedFrontend:
    if image is None:
        raise GenerationError("لطفا ابتدا اسکرین‌شات صفحه وب را آپلود کنید.")

    settings = Settings.from_env()
    selected_model = (model or "").strip() or settings.VLM_MODEL
    selected_temperature = min(max(float(temperature), 0.0), 1.0)
    user_instructions = (instructions or "No extra instructions.").strip()
    data_url = image_to_data_url(image)
    vlm_client = client or make_openai_client(settings)

    image_part = _image_message_part(data_url)
    analysis_prompt = load_prompt("screenshot_analysis.txt", settings).format(instructions=user_instructions)
    generation_prompt = load_prompt("frontend_generation.txt", settings)

    try:
        analysis = vlm_client.structured_completion(
            response_model=ScreenshotAnalysis,
            model=selected_model,
            temperature=selected_temperature,
            max_tokens=3000,
            messages=[
                {
                    "role": "system",
                    "content": "You are a meticulous senior frontend engineer and UI analyst.",
                },
                {"role": "user", "content": [_user_text_part(analysis_prompt), image_part]},
            ],
        )
        files = vlm_client.structured_completion(
            response_model=FrontendFiles,
            model=selected_model,
            temperature=selected_temperature,
            max_tokens=8000,
            messages=[
                {
                    "role": "system",
                    "content": "You are a frontend generator that returns only structured static frontend files.",
                },
                {
                    "role": "user",
                    "content": [
                        _user_text_part(
                            generation_prompt.format(
                                analysis=analysis_to_markdown(analysis),
                                instructions=user_instructions,
                            )
                        ),
                        image_part,
                    ],
                },
            ],
        )
    except ModelRequestError as exc:
        raise GenerationError(f"خطا در فراخوانی مدل: {exc}") from exc

    document = ensure_html_contract(strip_markdown_fence(files.html))
    css = strip_markdown_fence(files.css).strip()
    js = strip_markdown_fence(files.js).strip()
    return GeneratedFrontend(html=document, css=css, js=js, analysis=analysis)


def run_generation(
    image: Image.Image,
    instructions: str,
    model: str,
    temperature: float,
) -> tuple[str, str, str, str, str, str, str]:
    result = generate_frontend(image, instructions, model, temperature)
    zip_path = build_output_zip(result.html, result.css, result.js)
    preview = iframe_preview(result.html, result.css, result.js)
    status = "تولید کد با موفقیت انجام شد. خروجی ZIP شامل index.html، style.css و script.js است."
    return status, result.html, result.css, result.js, preview, zip_path, analysis_to_markdown(result.analysis)
