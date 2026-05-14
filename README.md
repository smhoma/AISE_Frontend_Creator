# Screenshot-to-Frontend VLM Robot

این پروژه یک برنامه Gradio است که اسکرین‌شات یک صفحه وب را می‌گیرد و با کمک یک VLM سازگار با OpenAI، سه فایل ثابت فرانت‌اند تولید می‌کند:

- `index.html`
- `style.css`
- `script.js`

برنامه از `instructor` و مدل‌های Pydantic برای خروجی ساخت‌یافته استفاده می‌کند. پوشه `archive/` فقط برای نگهداری نسخه‌های قبلی است و برنامه فعال چیزی از آن import نمی‌کند.

## Project Structure

```text
.
├── main.py                         # Gradio launcher
├── app/
│   ├── ui.py                       # Gradio Blocks interface
│   ├── prompts/
│   │   ├── screenshot_analysis.txt
│   │   └── frontend_generation.txt
│   ├── schemas/
│   │   └── frontend_generation.py  # Pydantic response models
│   └── use_cases/
│       └── screenshot_frontend.py  # VLM workflow and output helpers
├── core/
│   ├── config.py                   # .env-backed settings
│   └── logging_config.py
├── infra/
│   └── llm/client.py               # OpenAI-compatible Instructor client
├── tests/
├── archive/                        # Preserved history
├── requirements.txt
└── sample.env
```

## Setup

Install dependencies in the `AI313` conda environment:

```bash
conda run -n AI313 pip install -r requirements.txt
```

Create `.env` from `sample.env` and set your API key:

```bash
cp sample.env .env
```

```env
API_KEY=your_api_key_here
BASE_URL="https://api.avalai.ir/v1"
VLM_MODEL=gpt-4o-mini
GRADIO_SERVER_NAME=127.0.0.1
GRADIO_SERVER_PORT=7860
```

`BASE_URL` is intentionally controlled only through `.env`; it is not exposed in the UI.

## Run

```bash
conda run -n AI313 python main.py
```

Default local URL:

```text
http://127.0.0.1:7860
```

## Usage

1. Upload or paste a screenshot of a webpage.
2. Optionally add Persian or English instructions.
3. Select the VLM model name if needed.
4. Click `تولید کد`.
5. Review the live preview, code tabs, first-step VLM analysis, and ZIP output.

## Development Checks

```bash
conda run -n AI313 python -m unittest
conda run -n AI313 python -c "from main import create_interface; print(type(create_interface()).__name__)"
```

## Troubleshooting

### `API_KEY is not set`

Set `API_KEY` or `OPENAI_API_KEY` in `.env`.

### Sandbox unavailable

If Codex reports that `bubblewrap` or `bwrap` is unavailable, install it on Ubuntu/Debian:

```bash
sudo apt update && sudo apt install bubblewrap
```

Alternatively provide a bundled `codex-resources/bwrap` binary next to the Codex executable.
