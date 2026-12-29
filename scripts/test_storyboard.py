"""Fictional fixtures for validation and rendering tests only."""

from pydantic import ValidationError

from backend.ai import Analysis, Board, Script, validate_draft


def sample():
    analysis = dict.fromkeys(Analysis.model_fields, "Unknown")
    script = dict.fromkeys(Script.model_fields, "Fictional mug")
    scenes = [
        {
            "duration_seconds": 5,
            "headline": h,
            "description": h,
            "transition": "fade",
            "voiceover": h,
            "visual_style": "Clean",
        }
        for h in ["Morning rituals", "Meet your new mug", "Explore the collection"]
    ]
    return validate_draft(
        {
            "analysis": analysis,
            "script": script,
            "storyboard": {
                "duration_seconds": 15,
                "language": "English",
                "scenes": scenes,
            },
        }
    )


def test_bad_timing():
    board = sample()["storyboard"]
    board["scenes"][0]["duration_seconds"] = 1
    try:
        Board.model_validate(board)
    except ValidationError:
        return
    raise AssertionError("Invalid scene accepted")


if __name__ == "__main__":
    test_bad_timing()
    print("Duration validation passed")
