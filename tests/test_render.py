from datetime import datetime
from io import BytesIO

from PIL import Image, ImageColor

from render import MERLOT, MIDNIGHT, MOONLIGHT, ORANGE, RATIOS, render_all

PHOTO = Image.new("RGB", (800, 600), "teal")
DATA = {
    "session": "Evening Read", "when": datetime(2026, 12, 16, 19, 0), "book": "The Hobbit",
    "author": "J.R.R. Tolkien", "pages": 42, "minutes": 65,
    "current": 200, "total": 310,
}


def test_every_ratio_and_format():
    for ratio, size in RATIOS.items():
        images = render_all(PHOTO, DATA, ratio)
        assert list(images["Overlay"]) == ["Session", "Progress", "Minimal"]
        assert all(image.size == size for image in images["Overlay"].values())
        assert list(images["Stats card"]) == ["Session", "Progress", "Minimal"]
        for image in images["Stats card"].values():  # card sized: it fits its content, not the ratio
            assert image.width < 1080 + 2 * 92 and image.height < 1080


def test_sticker_is_transparent():
    for image in render_all(PHOTO, DATA)["Sticker"].values():
        assert image.mode == "RGBA"
        assert image.getchannel("A").getextrema()[0] == 0


def test_tall_sticker():
    tall = render_all(None, DATA)["Sticker"]["Tall"]
    assert tall.height > 1.5 * tall.width
    assert tall.getchannel("A").getextrema()[0] == 0


def test_no_exif_in_outputs():
    photo = PHOTO.copy()
    exif = Image.Exif()
    exif[0x8825] = {1: "N"}  # GPS
    photo.info["exif"] = exif.tobytes()
    for group in render_all(photo, DATA).values():
        for image in group.values():
            buffer = BytesIO()
            image.save(buffer, "PNG")
            assert not Image.open(buffer).getexif()


def test_progress_skipped_without_pages():
    images = render_all(PHOTO, {**DATA, "current": None})
    assert list(images["Overlay"]) == ["Session", "Minimal"]


def test_no_photo_makes_only_stickers():
    images = render_all(None, DATA)
    assert list(images) == ["Sticker", "Wine equivalent"] and len(images["Sticker"]) == 4


def test_midnight_fades_in_at_the_bottom():
    overlay = render_all(PHOTO, DATA)["Overlay"]["Session"]
    corner = overlay.getpixel((2, overlay.height - 2))
    assert overlay.getpixel((2, 2)) == ImageColor.getrgb("teal")  # untouched at the top
    assert max(abs(a - b) for a, b in zip(corner, ImageColor.getrgb(MIDNIGHT))) < 40


def test_text_is_only_orange():
    sticker = render_all(None, DATA)["Sticker"]["Session"]
    solid = {pixel[:3] for _, pixel in sticker.getcolors(sticker.width * sticker.height) if pixel[3] == 255}
    assert ImageColor.getrgb(ORANGE) in solid
    assert solid == {ImageColor.getrgb(ORANGE)}  # one colour, no shadows


def test_no_book_details():
    images = render_all(PHOTO, {**DATA, "book": "", "author": ""})
    assert len(images["Overlay"]) == 3


def test_stats_card_follows_the_mode():
    looks = {"dark": MIDNIGHT, "light": MOONLIGHT, "christmas": MERLOT}
    for mode, background in looks.items():
        card = render_all(PHOTO, DATA, mode=mode)["Stats card"]["Session"]
        middle = (card.width // 2, card.height - 80)  # inside the card, below the text
        assert card.getpixel(middle) == ImageColor.getrgb(background)
    christmas = render_all(PHOTO, DATA, mode="christmas")["Stats card"]["Session"]
    assert christmas.getpixel((5, 5)) == (155, 168, 160)  # the sage frame
    assert christmas.getpixel((56, 14)) == ImageColor.getrgb(ORANGE)  # the first light


def test_light_card_text_is_midnight():
    card = render_all(PHOTO, DATA, mode="light")["Stats card"]["Session"]
    colours = {c for _, c in card.getcolors(card.width * card.height)}
    assert ImageColor.getrgb(MIDNIGHT) in colours
    assert ImageColor.getrgb(MERLOT) not in colours


def test_dark_card_text_is_moonlight():
    card = render_all(PHOTO, DATA, mode="dark")["Stats card"]["Session"]
    colours = {c for _, c in card.getcolors(card.width * card.height)}
    assert ImageColor.getrgb(MOONLIGHT) in colours


def test_wine_equivalent_group():
    group = render_all(PHOTO, DATA)["Wine equivalent"]
    assert list(group) == ["Overlay", "Stats card", "Sticker"]
    assert list(render_all(None, DATA)["Wine equivalent"]) == ["Sticker"]
    assert group["Sticker"].getchannel("A").getextrema()[0] == 0  # transparent


def test_wine_block_has_stats_and_glasses():
    session = render_all(None, DATA)["Sticker"]["Session"]
    wine = render_all(None, DATA)["Wine equivalent"]["Sticker"]
    assert wine.height > session.height  # the same header and numbers, plus the row of glasses
    assert render_all(None, {**DATA, "minutes": 1200})["Wine equivalent"]["Sticker"].width == 1080
