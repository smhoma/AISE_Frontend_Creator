from __future__ import annotations

import gradio as gr

from app.use_cases.screenshot_frontend import GenerationError, default_model, run_generation

CUSTOM_CSS = """
.rtl-note, .rtl-note * { direction: rtl; text-align: right; }
.code-output textarea, .code-output pre, .code-output code { direction: ltr; text-align: left; }
"""


def make_theme() -> gr.Theme:
    return gr.themes.Soft(primary_hue="indigo", neutral_hue="slate")


def _run_generation(
    image,
    instructions: str,
    model: str,
    temperature: float,
) -> tuple[str, str, str, str, str, str, str]:
    try:
        return run_generation(image, instructions, model, temperature)
    except GenerationError as exc:
        raise gr.Error(str(exc)) from exc


def create_interface() -> gr.Blocks:
    with gr.Blocks(
        title="Screenshot-to-Frontend VLM Robot",
    ) as interface:
        gr.Markdown(
            """
            <div class="rtl-note">
            <h1>روبات تبدیل اسکرین‌شات به فرانت‌اند</h1>
            <p>یک تصویر از صفحه وب آپلود کنید تا برنامه با VLM کدهای HTML، CSS و JavaScript ثابت تولید کند.</p>
            </div>
            """
        )

        with gr.Row():
            with gr.Column(scale=1):
                screenshot = gr.Image(
                    label="اسکرین‌شات صفحه وب",
                    type="pil",
                    sources=["upload", "clipboard"],
                    height=420,
                )
                instructions = gr.Textbox(
                    label="دستور تکمیلی اختیاری",
                    placeholder="مثلا: نسخه موبایل را هم دقیق‌تر بساز، یا رنگ‌ها را به همین شکل نگه دار.",
                    lines=4,
                )
                with gr.Accordion("تنظیمات مدل", open=False):
                    model = gr.Textbox(label="نام مدل", value=default_model())
                    temperature = gr.Slider(
                        label="Temperature",
                        minimum=0,
                        maximum=1,
                        value=0.2,
                        step=0.05,
                    )
                generate_button = gr.Button("تولید کد", variant="primary")

            with gr.Column(scale=2):
                status = gr.Markdown("آماده دریافت اسکرین‌شات.")
                preview = gr.HTML(label="پیش‌نمایش زنده")
                output_zip = gr.File(label="دانلود خروجی ZIP")

        with gr.Tabs():
            with gr.Tab("HTML"):
                html_code = gr.Code(label="index.html", language="html", lines=24, elem_classes=["code-output"])
            with gr.Tab("CSS"):
                css_code = gr.Code(label="style.css", language="css", lines=24, elem_classes=["code-output"])
            with gr.Tab("JavaScript"):
                js_code = gr.Code(label="script.js", language="javascript", lines=24, elem_classes=["code-output"])
            with gr.Tab("تحلیل VLM"):
                analysis = gr.Textbox(label="تحلیل مرحله اول", lines=20)

        generate_button.click(
            fn=_run_generation,
            inputs=[screenshot, instructions, model, temperature],
            outputs=[status, html_code, css_code, js_code, preview, output_zip, analysis],
        )

    return interface
