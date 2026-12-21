"""Builds the overlay, card and sticker images with Pillow."""

from functools import lru_cache, partial
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps

from stats import duration, pace, progress

FONT = Path(__file__).parent / "fonts" / "Raleway.ttf"
ORANGE = "#D49A5B"  # orange wine amber, the only text colour
MIDNIGHT = "#1B1F3B"  # card background (dark mode) and the fade on photos
MOONLIGHT = "#EDEAE3"  # card background (light mode)
MERLOT = "#6B2D3E"  # Christmas card red
BLUSH = "#E8B4A0"
VIOLET = "#7A6C9C"  # dusk violet, around the stats on the card
SAGE = (155, 168, 160, 255)  # silver sage, the empty part of the progress bar
LINING = ["lnum"]  # Raleway's default digits sit at uneven heights
RATIOS = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080)}  # Instagram
PRESETS = ["Session", "Progress", "Minimal"]
WIDTH = 1080  # the stats block is drawn at this width, then scaled


@lru_cache
def font(size):
    loaded = ImageFont.truetype(str(FONT), size)
    loaded.set_variation_by_name("Medium")
    return loaded


def fit(draw, text, f, width):
    """Cut text with an ellipsis so it fits the width."""
    if draw.textlength(text, font=f) <= width:
        return text
    while text and draw.textlength(text + "…", font=f) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def shrink(draw, text, size, width):
    """The largest size up to `size` at which the text fits the width."""
    while draw.textlength(text, font=font(size), features=LINING) > width:
        size -= 2
    return size


def big_numbers(preset, data):
    """List of (value, label), or None if the preset lacks stats."""
    pages = str(data["pages"])
    if preset == "Session":
        return [
            (pages, "PAGES"),
            (duration(data["minutes"]), "TIME"),
            (str(pace(data["pages"], data["minutes"])), "PAGES / HOUR"),
        ]
    if preset == "Progress":
        done = progress(data["current"], data["total"])
        if not done:
            return None
        return [(pages, "PAGES"), (f"{done[0]}%", "COMPLETE"), (str(done[1]), "PAGES LEFT")]
    return [(f"{pages} pages", "")]


def write(draw, x, y, value, size, anchor="ls", color=ORANGE):
    draw.text((x, y), value, font=font(size), fill=color, anchor=anchor, features=LINING)


def progress_bar(layer, x, y, width, percent):
    ImageDraw.Draw(layer).rounded_rectangle((x, y, x + width, y + 24), 12, fill=SAGE)
    if not percent:
        return
    end = x + max(24, width * percent // 100)
    ImageDraw.Draw(layer).rounded_rectangle((x, y, end, y + 24), 12, fill=ORANGE)


def tall_sticker(data):
    """A narrow, stacked sticker for Instagram Stories."""
    width, middle = 640, 320
    layer = Image.new("RGBA", (width, 2000), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    room = width - 40

    def line(value, size, gap):
        nonlocal y
        y += gap
        value = fit(draw, value, font(size), room)
        write(draw, middle, y, value, size, "ms")

    y = 20
    line(data["session"], 72, 76)
    when = data["when"]
    line(f"{when:%a} · {when.day} {when:%B %Y}".upper(), 28, 52)
    if data["book"]:
        line(data["book"], 46, 82)
    if data["author"]:
        line(data["author"], 34, 50)
    for value, label in big_numbers("Session", data):
        line(value, shrink(draw, value, 130, room), 160)
        line(label, 28, 50)

    done = progress(data["current"], data["total"])
    if done:
        y += 60
        progress_bar(layer, 100, y, width - 200, done[0])
        line(f"{done[0]}% COMPLETE", 28, 66)

    return layer.crop((0, 0, width, y + 30))


def stats_block(preset, data, color=ORANGE):
    """The stats on a transparent 1080px wide layer, or None if skipped."""
    numbers = big_numbers(preset, data)
    if numbers is None:
        return None

    layer = Image.new("RGBA", (WIDTH, 800), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    pad = 64

    text = partial(write, draw, color=color)

    y = 100
    text(pad, y, fit(draw, data["session"], font(84), WIDTH - 2 * pad), 84)
    y += 62
    when = data["when"]
    text(pad, y, f"{when:%A} · {when.day} {when:%B %Y}".upper(), 30)
    y += 44

    book = " · ".join(part for part in (data["book"], data["author"]) if part)
    if book:
        room = WIDTH - 2 * pad
        if data["book"] and data["author"] and draw.textlength(book, font=font(44)) > room:
            text(pad, y + 44, fit(draw, data["book"], font(44), room), 44)
            text(pad, y + 100, fit(draw, data["author"], font(36), room), 36)
            y += 136
        else:
            text(pad, y + 44, fit(draw, book, font(44), room), 44)
            y += 80

    if preset == "Minimal":
        value = numbers[0][0]
        y += 160
        text(pad, y, value, shrink(draw, value, 170, WIDTH - 2 * pad))
        y += 50
    else:
        column = (WIDTH - 2 * pad) // 3
        # one size for all three numbers, small enough for the widest
        size = min(shrink(draw, value, 100, column - 28) for value, _ in numbers)
        y += 112
        for i, (value, label) in enumerate(numbers):
            text(pad + i * column, y, value, size)
            text(pad + i * column, y + 56, label, 26)
        y += 80

    if preset == "Progress":
        percent = progress(data["current"], data["total"])[0]
        y += 16
        progress_bar(layer, pad, y, WIDTH - 2 * pad, percent)
        y += 40

    return layer.crop((0, 0, WIDTH, y + 20))


def place(canvas, block, centred=False, fade=False):
    """Scale the block to the canvas, at the bottom or in the middle.

    With fade, midnight fades in behind the block, starting well above it."""
    margin = int(canvas.height * 0.04)
    scale = min(canvas.width / block.width, (canvas.height - 2 * margin) / block.height)
    block = block.resize((round(block.width * scale), round(block.height * scale)))
    top = canvas.height - block.height - margin
    if centred:
        top = (canvas.height - block.height) // 2
    if fade:
        start = max(0, top - block.height)  # begins a full block height above the text
        rise = max(1, top - start)
        # 0 at the start, 88% at the top of the text (smooth), then up to 100% at the bottom
        column = []
        for y in range(canvas.height - start):
            t = min(1, y / rise)
            column.append(round(255 * 0.88 * t * t * (3 - 2 * t)) if y < rise else
                          round(255 * (0.88 + 0.12 * (y - rise) / max(1, canvas.height - start - rise))))
        ramp = Image.new("L", (1, len(column)))
        ramp.putdata(column)
        ramp = ramp.resize((canvas.width, len(column)))
        canvas.paste(Image.new("RGBA", ramp.size, MIDNIGHT), (0, start), ramp)
    canvas.alpha_composite(block, ((canvas.width - block.width) // 2, top))


def base_photo(photo, ratio, position):
    size = RATIOS[ratio]
    centre = position / 100
    base = ImageOps.fit(photo.convert("RGBA"), size, centering=(centre, centre))
    base.info.clear()  # or EXIF (including GPS) would be saved into the PNG
    return base


def overlay(photo, block):
    canvas = photo.copy()
    place(canvas, block, fade=True)
    return canvas.convert("RGB")


# Card look per mode: (card background, frame, text).
# Christmas: merlot red card, sage green frame, snow white text, with a string of lights.
CARDS = {
    "dark": (MIDNIGHT, VIOLET, MOONLIGHT),
    "light": (MOONLIGHT, VIOLET, MIDNIGHT),
    "christmas": (MERLOT, SAGE, MOONLIGHT),
}
BULBS = [ORANGE, MOONLIGHT, BLUSH, ORANGE]  # gold, snow and blush bulbs


def lights(draw, size, frame):
    """A string of small lights along the middle of the frame."""
    r, gap, k = frame // 4, frame * 2, 0
    middle = frame // 2
    for x in range(frame * 2, size[0] - frame * 2 + 1, gap):
        for y in (middle, size[1] - middle):
            draw.ellipse((x - r, y - r, x + r, y + r), fill=BULBS[k % len(BULBS)])
        k += 1
    for y in range(frame * 2, size[1] - frame * 2 + 1, gap):
        for x in (middle, size[0] - middle):
            draw.ellipse((x - r, y - r, x + r, y + r), fill=BULBS[k % len(BULBS)])
        k += 1


def card(preset, data, mode="dark"):
    """The stats on a card with a frame, cut tight to the content, in the look of the mode."""
    background, frame_colour, text = CARDS[mode]
    block = stats_block(preset, data, text)
    block = block.crop(block.getchannel("A").getbbox())
    pad, frame = 64, 28
    size = (block.width + 2 * (pad + frame), block.height + 2 * (pad + frame))
    canvas = Image.new("RGBA", size, frame_colour)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((frame, frame, size[0] - frame, size[1] - frame), 36, fill=background)
    if mode == "christmas":
        lights(draw, size, frame)
    canvas.alpha_composite(block, (pad + frame, pad + frame))
    return canvas.convert("RGB")


def render_all(photo, data, ratio="9:16", position=50, mode="dark"):
    """{format: {preset: image}} for every preset that has its stats.

    Without a photo, only the transparent stickers are made."""
    base = base_photo(photo, ratio, position) if photo else None
    images = {"Overlay": {}, "Stats card": {}, "Sticker": {}} if photo else {"Sticker": {}}
    for preset in PRESETS:
        block = stats_block(preset, data)
        if block is None:
            continue
        if base:
            images["Overlay"][preset] = overlay(base, block)
            images["Stats card"][preset] = card(preset, data, mode)
        images["Sticker"][preset] = block
    images["Sticker"]["Tall"] = tall_sticker(data)
    return images
