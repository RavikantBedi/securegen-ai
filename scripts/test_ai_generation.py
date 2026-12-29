import json
import time

from backend.ai import generate, normalize_image
from scripts.test_vision_inference import fixture


def exercise(kind="Coffee mug"):
    image = normalize_image(fixture(kind))
    start = time.monotonic()

    def stage(name):
        print(
            json.dumps(
                {
                    "product": kind,
                    "elapsed": round(time.monotonic() - start, 3),
                    "stage": name,
                }
            ),
            flush=True,
        )

    draft = generate(
        {
            "title": kind,
            "description": "Fictional studio product",
            "language": "English",
            "duration": 15,
            "aspect": "1:1",
            "tone": "Premium",
            "cta": "Explore the collection",
            "platform": "Social",
            "objective": "Awareness",
            "audience": "Adults",
        },
        image,
        stage,
    )
    stage("VALIDATED")
    return draft, image


if __name__ == "__main__":
    exercise()
