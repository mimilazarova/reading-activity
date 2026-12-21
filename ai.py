"""Optional Claude Haiku calls. Nothing is sent unless ai_on is true."""

import base64
import json
import os
from io import BytesIO
from pathlib import Path

import anthropic
from PIL import Image

MODEL = "claude-haiku-5-5"


def nullable(kind):
    return {"anyOf": [{"type": kind}, {"type": "null"}]}


SCHEMA = {
    "type": "object",
    "properties": {
        "found": {"type": "boolean"},
        "title": nullable("string"),
        "author": nullable("string"),
        "pages_guess": nullable("integer"),
    },
    "required": ["found", "title", "author", "pages_guess"],
    "additionalProperties": False,
}


def has_credentials():
    return bool(os.environ.get("ANTHROPIC_API_KEY")) or (Path.home() / ".config" / "anthropic").is_dir()


def parse(response):
    """The suggestion dict, or None if there's nothing usable."""
    if response.stop_reason != "end_turn":
        return None
    data = json.loads(next(block.text for block in response.content if block.type == "text"))
    return data if data["found"] and data["title"] else None


def ask_haiku(content, ai_on):
    """The only place that calls Anthropic."""
    if not ai_on:
        return None
    try:
        response = anthropic.Anthropic().messages.create(
            model=MODEL,
            max_tokens=4000,
            messages=[{"role": "user", "content": content}],
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        )
        return parse(response)
    except Exception:  # any failure just means "no suggestion"
        return None


def book_from_title(title, ai_on):
    return ask_haiku(
        f"Someone typed this book title, possibly misspelled: {title!r}. Give the correct title, "
        "author and typical page count. Set found to false if you don't recognise the book.",
        ai_on,
    )


def book_from_photo(photo, ai_on):
    small = photo.convert("RGB")
    small.thumbnail((1024, 1024))
    small.info.clear()  # never send EXIF / GPS
    buffer = BytesIO()
    small.save(buffer, "JPEG")
    image = base64.standard_b64encode(buffer.getvalue()).decode()
    return ask_haiku(
        [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": image}},
            {"type": "text", "text": "If a book's cover or spine is readable in this photo, give its title, "
             "author and typical page count. Otherwise set found to false."},
        ],
        ai_on,
    )
