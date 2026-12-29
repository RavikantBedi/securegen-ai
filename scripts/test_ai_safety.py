"""Defensive checks against synthetic inputs only. No model requests."""

import os
import unittest
from unittest.mock import patch

import httpx
import pyvips as vips
from prometheus_client import generate_latest

from backend.ai import (
    Analysis,
    LMStudio,
    ProviderFailure,
    normalize_image,
    validate_draft,
    worker_registry,
)
from scripts.test_storyboard import sample
from scripts.test_vision_inference import fixture


class Controls(unittest.TestCase):
    def test_images(self):
        for product in [
            "Water bottle",
            "Headphones",
            "Coffee mug",
            "Backpack",
            "Notebook",
        ]:
            image = normalize_image(fixture(product))
            cleaned = vips.Image.jpegload_buffer(image)
            self.assertTrue(image.startswith(b"\xff\xd8"))
            self.assertEqual(cleaned.get_typeof("exif-data"), 0)
            self.assertEqual(cleaned.width, 480)
            self.assertTrue(normalize_image(image).startswith(b"\xff\xd8"))

    def test_upload_limits(self):
        oversized = vips.Image.black(4200, 64).pngsave_buffer()
        for image in [
            b"document",
            b"",
            b"x" * 4_194_305,
            oversized,
            b"<svg/>",
            fixture()[:-16],
            fixture()[:100],
        ]:
            with self.assertRaises(ValueError):
                normalize_image(image)

    def test_scene_limits(self):
        for change in [
            {"transition": "unsupported"},
            {"headline": "x" * 51},
            {"duration_seconds": 4},
            {"command": "unknown"},
            {"headline": "<tag>"},
        ]:
            draft = sample()
            draft["storyboard"]["scenes"][1].update(change)
            with self.assertRaises(ValueError):
                validate_draft(draft)

    def test_invalid_provider(self):
        with (
            patch.dict(os.environ, {"LMSTUDIO_BASE_URL": "https://example.invalid"}),
            self.assertRaises(ValueError),
        ):
            LMStudio()

    def test_bounds(self):
        with patch.dict(
            os.environ, {"LMSTUDIO_MAX_RETRIES": "10", "LMSTUDIO_API_KEY": ""}
        ):
            model = LMStudio()
            with (
                model.client,
                patch("backend.ai.time.sleep"),
                patch.object(
                    model.client,
                    "post",
                    return_value=httpx.Response(
                        200,
                        request=httpx.Request("POST", "http://127.0.0.1/"),
                        json={"choices": []},
                    ),
                ) as call,
            ):
                for _ in range(2):
                    with self.assertRaises(ProviderFailure):
                        model.ask(Analysis, "test", {})
                self.assertEqual(call.call_count, 3)

    def test_new_delivery_waits_out_cooldown(self):
        model = LMStudio()
        with (
            model.client,
            patch("backend.ai.time.monotonic", return_value=100),
            patch("backend.ai.time.sleep") as sleep,
        ):
            model.cooldown = 118
            model.wait_until_ready()
            sleep.assert_called_once_with(18)
            model.cooldown = 95
            model.wait_until_ready()
            sleep.assert_called_once_with(18)

    def test_metrics_registry(self):
        self.assertNotIn(b"ai_available ", generate_latest())
        self.assertIn(b"ai_available ", generate_latest(worker_registry))


if __name__ == "__main__":
    unittest.main()
