import json
import os
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import gradio as gr
from PIL import Image
from pydantic import ValidationError

import app
from app.schemas.frontend_generation import FrontendFiles
from core.config import Settings


class FrontendGenerationUtilitiesTest(unittest.TestCase):
    def test_extract_json_object_from_fenced_json(self):
        payload = app.extract_json_object('```json\n{"html":"<main></main>","css":"body{}","js":""}\n```')

        self.assertEqual(payload["html"], "<main></main>")
        self.assertEqual(payload["css"], "body{}")

    def test_extract_json_object_from_surrounding_text(self):
        payload = app.extract_json_object('Here is the result:\n{"html":"x","css":"y","js":"z"}\nDone.')

        self.assertEqual(payload, {"html": "x", "css": "y", "js": "z"})

    def test_parse_frontend_json_rejects_missing_keys(self):
        with self.assertRaises(app.GenerationError):
            app.parse_frontend_json(json.dumps({"html": "<html></html>", "css": ""}))

    def test_ensure_html_contract_adds_assets(self):
        document = app.ensure_html_contract("<html><head><title>x</title></head><body><main></main></body></html>")

        self.assertIn("<!DOCTYPE html>", document)
        self.assertIn('href="style.css"', document)
        self.assertIn('src="script.js"', document)

    def test_preview_document_inlines_assets(self):
        document = '<!DOCTYPE html><html><head><link rel="stylesheet" href="style.css"></head><body><h1>x</h1><script src="script.js"></script></body></html>'
        preview = app.build_preview_document(document, "h1{color:red}", "console.log('x')")

        self.assertIn("<style>", preview)
        self.assertIn("h1{color:red}", preview)
        self.assertIn("<script>", preview)
        self.assertNotIn('href="style.css"', preview)
        self.assertNotIn('src="script.js"', preview)

    def test_build_output_zip_contains_frontend_files(self):
        zip_path = Path(app.build_output_zip("<html></html>", "body{}", ""))

        self.assertTrue(zip_path.exists())
        with zipfile.ZipFile(zip_path) as archive:
            self.assertEqual(set(archive.namelist()), {"index.html", "style.css", "script.js"})
            self.assertEqual(archive.read("style.css").decode("utf-8"), "body{}")

    def test_missing_api_key_is_readable_generation_error(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(app.GenerationError, "API_KEY"):
                app.make_openai_client()

    def test_env_aliases_drive_model_base_url_and_api_key(self):
        with patch.dict(
            os.environ,
            {
                "API_KEY": "test-key",
                "BASE_URL": "https://example.test/v1",
                "VLM_MODEL": "vision-model",
                "GRADIO_SERVER_NAME": "0.0.0.0",
                "GRADIO_SERVER_PORT": "9999",
            },
            clear=True,
        ):
            settings = Settings.from_env()
            client = app.make_openai_client()

            self.assertEqual(app.default_model(), "vision-model")
            self.assertEqual(app.default_base_url(), "https://example.test/v1")
            self.assertEqual(settings.GRADIO_SERVER_NAME, "0.0.0.0")
            self.assertEqual(settings.GRADIO_SERVER_PORT, 9999)
            self.assertIn("https://example.test/v1", str(client.client.base_url))

    def test_chat_model_is_supported_as_model_alias(self):
        with patch.dict(os.environ, {"CHAT_MODEL": "chat-vision"}, clear=True):
            self.assertEqual(app.default_model(), "chat-vision")

    def test_image_to_data_url_normalizes_image(self):
        image = Image.new("RGBA", (40, 30), (255, 0, 0, 128))
        data_url = app.image_to_data_url(image, max_dimension=20)

        self.assertTrue(data_url.startswith("data:image/jpeg;base64,"))
        self.assertGreater(len(data_url), 100)

    def test_frontend_files_validation_requires_strings(self):
        files = FrontendFiles.model_validate({"html": "<html></html>", "css": "body{}", "js": ""})

        self.assertEqual(files.css, "body{}")
        with self.assertRaises(ValidationError):
            FrontendFiles.model_validate({"html": "<html></html>", "css": 42, "js": ""})

    def test_create_interface_returns_blocks(self):
        interface = app.create_interface()

        self.assertIsInstance(interface, gr.Blocks)


if __name__ == "__main__":
    unittest.main()
