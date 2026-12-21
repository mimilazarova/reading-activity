"""Reading Activity: the Streamlit UI."""

import hashlib
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path

import requests
import streamlit as st
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

import ai
import lookup
from render import RATIOS, render_all
from stats import caption, normalise_time, progress, session_title

register_heif_opener()
state = st.session_state
search = st.cache_data(lookup.search)


@st.cache_data
def detect(digest, _photo, ai_on):
    return ai.book_from_photo(_photo, ai_on)


@st.cache_data
def correct(title, ai_on):
    return ai.book_from_title(title, ai_on)


def taken_at(image):
    """When the photo was taken (EXIF DateTimeOriginal). GPS is never read."""
    try:
        return datetime.strptime(image.getexif().get_ifd(0x8769)[36867], "%Y:%m:%d %H:%M:%S")
    except (KeyError, ValueError, TypeError):
        return None


def find_books(title, ai_on, source="Open Library", guess=None):
    """Up to 3 suggestion cards, with the AI fallbacks if it's on."""
    books = search(title)
    if not books and guess is None:
        guess = correct(title, ai_on)
        if guess:
            books = search(guess["title"])
    if books:
        return [{**book, "source": source} for book in books]
    if guess:
        return [{"title": guess["title"], "author": guess["author"] or "",
                 "pages": guess["pages_guess"], "cover_id": None, "source": "AI guess"}]
    return []


LIVE = "400ms"  # fields count this long after you stop typing, no Enter needed


def whole_number(where, label, key, minimum, on_change=None):
    """A text field for a whole number that counts as you type (st.number_input has no live mode).
    Returns the number, or None if it's empty or not a valid number."""
    row = where.container(key=f"num-{key}")  # STEPPER_CSS puts the buttons inside the box
    text = row.text_input(label, key=key, live=LIVE, on_change=on_change).strip()
    row.button("−", key=f"{key}-down", type="tertiary", help="One less", on_click=step, args=(key, -1, minimum, on_change))
    row.button("+", key=f"{key}-up", type="tertiary", help="One more", on_click=step, args=(key, 1, minimum, on_change))
    if not text:
        return None
    if text.isdigit() and int(text) >= minimum:
        return int(text)
    where.caption(f":red[Whole number of {minimum} or more]")
    return None


def step(key, change, minimum, on_change=None):
    """The − and + buttons next to a number field."""
    state[key] = str(max(minimum, (number(key) or 0) + change))
    if on_change:
        on_change()


def number(key):
    text = str(state.get(key) or "").strip()
    return int(text) if text.isdigit() else None


def look_up(ai_on):
    """Runs when you pause typing in the title field, and from the button."""
    if not state.title.strip():
        return
    try:
        state.matches = find_books(state.title, ai_on)
        if not state.matches:
            state.message = "No matching book found."
    except requests.RequestException:
        state.message = "Couldn't reach Open Library. You can still type the details in."


def use_book(book):
    state.title, state.author = book["title"], book["author"]
    if book["pages"] and book["pages"] > 0:
        state.total = str(book["pages"])
    state.matches = []


def tidy_time():
    hours, minutes = number("hours") or 0, number("minutes")
    if minutes and minutes >= 60:  # only once it's over an hour, so typing isn't interrupted
        hours, minutes = normalise_time(hours, minutes)
        state.hours, state.minutes = str(hours), str(minutes)


# Christmas mode, the third mode next to light and dark. Streamlit themes only come as light and
# dark, so this restyles the page with CSS. It starts switched on: set this to False to start in
# the plain light or dark theme instead. The toggle under the title switches it either way.
CHRISTMAS_AT_START = True
# Christmas palette: merlot red, silver sage green, amber gold, moonlight snow, on midnight.
# The − and + buttons sit inside the right end of each number box, like st.number_input's.
STEPPER_CSS = """
<style>
[class*="st-key-num-"] { position: relative; gap: 0; }
[class*="st-key-num-"] [class*="-down"], [class*="st-key-num-"] [class*="-up"] {
  position: absolute; bottom: 0; width: 2.2rem !important; height: 2.5rem; z-index: 1;
  display: flex; align-items: center; justify-content: center;
}
[class*="st-key-num-"] [class*="-down"] { right: 2.3rem; }
[class*="st-key-num-"] [class*="-up"] { right: 0.1rem; }
[class*="st-key-num-"] button { min-height: 0; height: 2.3rem; width: 2.1rem; padding: 0; font-size: 1.1rem;
  border: none !important; background: transparent !important; color: inherit; }
[class*="st-key-num-"] input { padding-right: 4.8rem; }
/* the session title shows its suggestion as a placeholder: give it the same colour as typed text */
.stApp .st-key-session input::placeholder { color: inherit; -webkit-text-fill-color: currentColor; opacity: 1; }
</style>
"""

CHRISTMAS_CSS = """
<style>
.stApp, [data-testid="stHeader"] { background: #1B1F3B; }
.stApp, .stApp p, .stApp label, .stApp span, .stApp li, .stApp h1, .stApp h2, .stApp h3,
.stApp [data-testid="stWidgetLabel"] *, .stApp [data-testid="stMarkdownContainer"] * { color: #EDEAE3; }
.stApp::before { content: ""; position: fixed; top: 0; left: 0; right: 0; height: 10px; z-index: 1000000;
  background: repeating-linear-gradient(135deg, #6B2D3E 0 14px, #EDEAE3 14px 21px, #9BA8A0 21px 35px, #EDEAE3 35px 42px); }
.stApp [data-testid="stTimeInputTimeDisplay"], .stApp [data-testid="stTimeInput"] [data-baseweb], .stApp [data-testid="stTimeInput"] [data-baseweb] > div, .stApp [data-baseweb="input"], .stApp [data-baseweb="input"] > div, .stApp [data-testid="stTextInputRootElement"],
.stApp [data-testid="stNumberInputContainer"], .stApp [data-testid="stDateInputField"], .stApp [data-testid="stTimeInputField"], .stApp [data-baseweb="base-input"], .stApp [data-baseweb="select"] > div,
.stApp [data-baseweb="textarea"], .stApp [data-testid="stFileUploaderDropzone"],
.stApp [data-testid="stNumberInputStepUp"], .stApp [data-testid="stNumberInputStepDown"] { background: #6B2D3E; border-color: #9BA8A0; }
.stApp input, .stApp textarea { color: #EDEAE3; -webkit-text-fill-color: #EDEAE3; }
.stApp input::placeholder { color: #E8B4A0; -webkit-text-fill-color: #E8B4A0; }
.stApp [data-testid="stFileUploaderFile"] { background: #1B1F3B; }
.stApp button { background: transparent; border: 1px solid #9BA8A0; }
.stApp button * { color: #EDEAE3; }
.stApp button[kind="primary"], .stApp [data-testid="stBaseButton-primary"] { background: #D49A5B; border-color: #D49A5B; }
.stApp button[kind="primary"] *, .stApp [data-testid="stBaseButton-primary"] * { color: #1B1F3B; }
.stApp hr { border-color: #9BA8A0; }
.stApp [data-testid="stCode"], .stApp [data-testid="stCode"] pre, .stApp [data-testid="stCode"] code { background: #6B2D3E; color: #EDEAE3; }
.stApp [data-testid="stAlert"], .stApp [data-testid="stAlert"] > div, .stApp [data-testid="stAlertContainer"] { background: #6B2D3E; }
.stApp [data-testid="stVerticalBlockBorderWrapper"] { border-color: #9BA8A0; }
</style>
"""


@st.fragment(run_every=1)
def watch_theme():
    """Streamlit doesn't rerun the page when you switch between light and dark, so the cards
    would keep the old look. This checks every second and reruns the page when it changes."""
    if st.context.theme.type != state.get("theme_seen"):
        st.rerun()


def show_logo(name):
    """The cat logo: logos/logo.png (transparent, for light and dark) or christmas.* (Christmas mode)."""
    found = sorted(Path(__file__).parent.glob(f"logos/{name}.*"))
    if found:
        st.image(str(found[0]), width=140 if name == "christmas" else 210, alt="Reading Activity logo")  # light and dark 1.5x
    else:
        with st.container(border=True, width=140, height=140,
                          horizontal_alignment="center", vertical_alignment="center"):
            st.caption("Logo", text_alignment="center")


st.set_page_config(page_title="Reading Activity", page_icon="📖", layout="wide")

# Centred, and at most 1100px wide: wider than that the three columns look stretched.
with st.container(horizontal_alignment="center"), st.container(width=1100):
    state.theme_seen = st.context.theme.type
    watch_theme()
    st.html(STEPPER_CSS)
    christmas = state.get("christmas", CHRISTMAS_AT_START)
    if christmas:
        st.html(CHRISTMAS_CSS)
    with st.container(horizontal_alignment="center"):
        show_logo("christmas" if christmas else "logo")
        st.title("🎄 Reading Activity 🎄" if christmas else "Reading Activity",
                 anchor=False, text_alignment="center")
        st.toggle("Christmas mode", value=CHRISTMAS_AT_START, key="christmas")
    st.divider()

    state.setdefault("date", datetime.now().date())
    state.setdefault("time", datetime.now().time().replace(second=0, microsecond=0))
    state.setdefault("hours", "0")

    # Three columns on desktop, stacked with a divider under each heading on mobile.
    # They are filled out of order: the photo comes first because it can set the book matches.
    book_col, photo_col, stats_col = st.columns(3, gap="large", divider=True)

    with photo_col:
        st.subheader("Photo", divider="gray")
        # AI suggestions are switched off for now. To bring them back, uncomment these lines
        # and delete `ai_on = False`.
        # credentials = ai.has_credentials()
        # ai_on = st.toggle("AI suggestions", disabled=not credentials,
        #                   help=None if credentials else "Add Anthropic credentials to enable AI")
        ai_on = False
        upload = st.file_uploader("Drag and drop a photo", type=["jpg", "jpeg", "png", "webp", "heic", "heif"])
        st.caption("Your photo is only used to make the images: it is never saved.")
        photo = None
        digest = None
        if upload:
            raw = upload.getvalue()
            digest = hashlib.sha256(raw).hexdigest()
            try:
                original = Image.open(BytesIO(raw))
                photo = ImageOps.exif_transpose(original)
                photo.thumbnail((2000, 2000))  # images are 1080px wide: this saves memory
            except OSError:
                st.error("Couldn't open that photo.")
            if photo and state.get("photo") != digest:  # a new photo
                when = taken_at(original) or datetime.now()
                state.date, state.time = when.date(), when.time().replace(second=0, microsecond=0)
                state.photo, state.matches, state.detected = digest, [], None
            if photo:
                st.image(photo, alt="Your uploaded photo", width="stretch")

        # Book from photo: once per photo, only while AI is on.
        if photo and ai_on and state.get("detected") != digest:
            state.detected = digest
            with st.spinner("Looking for a book in the photo…"):
                found = detect(digest, photo, ai_on)
                if found:
                    try:
                        state.matches = find_books(found["title"], ai_on, "detected from photo", found)
                    except requests.RequestException:
                        state.message = "Couldn't reach Open Library."

    with book_col:
        st.subheader("Book", divider="gray")
        st.text_input("Title", key="title", live="700ms", on_change=look_up, args=(ai_on,))
        st.button("Look up book", disabled=not state.title.strip(), on_click=look_up, args=(ai_on,))
        st.caption("Book search by [Open Library](https://openlibrary.org).")
        if "message" in state:
            st.warning(state.pop("message"))
        for i, book in enumerate(state.get("matches", [])):
            with st.container(border=True):
                image, info = st.columns([1, 4])
                if book["cover_id"]:
                    image.image(lookup.cover_url(book["cover_id"]), width=70, alt=f"Cover of {book['title']}")
                pages = f" · ~{book['pages']} pages" if book["pages"] else ""
                info.markdown(f"**{book['title']}**  \n{book['author']}{pages}")
                info.caption(book["source"])
                info.button("Use this", key=f"use{i}", on_click=use_book, args=(book,))
        st.text_input("Author", key="author", live=LIVE)

    with stats_col:
        st.subheader("Activity", divider="gray")
        st.caption("\\* required")
        pages = whole_number(st, "Pages read \\*", "pages", 1)
        h, m = st.columns(2)
        whole_number(h, "Hours", "hours", 0, on_change=tidy_time)
        whole_number(m, "Minutes \\*", "minutes", 0, on_change=tidy_time)
        c, t = st.columns(2)
        current = whole_number(c, "Current page", "current", 0)
        total = whole_number(t, "Total pages", "total", 1)
        d, at = st.columns(2)
        date = d.date_input("Date", key="date")
        time = at.time_input("Time", key="time", step=60)
        default_title = session_title(time.hour)
        session = st.text_input("Session title", placeholder=default_title, live=LIVE, key="session") or default_title

    if current and total and current > total:
        st.warning("Current page is past the total, so progress stats are left out.")

    minutes = (number("hours") or 0) * 60 + (number("minutes") or 0)
    missing = [name for name, value in [("pages read", pages), ("time spent", minutes)] if not value]
    if missing:
        st.info("Still needed: " + ", ".join(missing) + ".")
        st.stop()

    st.divider()
    st.subheader("Share")
    ratio, position = "9:16", 50
    if photo:
        a, b = st.columns(2)
        ratio = a.selectbox("Ratio", list(RATIOS))
        width, height = RATIOS[ratio]
        photo_wider = photo.width * height > photo.height * width
        if abs(photo.width * height / (photo.height * width) - 1) < 0.01:
            b.caption("This photo already has this shape, so there is nothing to crop.")
        else:
            position = b.slider("Crop position: left to right" if photo_wider else "Crop position: top to bottom",
                                0, 100, 50)
    else:
        st.caption("No photo, so only the transparent stickers are made. Add a photo for the overlay and stats card.")

    data = {
        "session": session, "when": datetime.combine(date, time), "book": state.title.strip(),
        "author": state.author.strip(),
        "pages": pages, "minutes": minutes, "current": current, "total": total,
    }
    done = progress(current, total)
    st.caption("Caption")
    st.code(caption(session, pages, minutes, data["book"], data["author"], done[0] if done else None),
            language=None, wrap_lines=True)

    mode = "christmas" if christmas else ("dark" if st.context.theme.type == "dark" else "light")
    archive = BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        for n, (kind, images) in enumerate(render_all(photo, data, ratio, position, mode).items()):
            if n:
                st.divider()  # between the photo overlay, the stats card and the stickers
            st.markdown(f"**{kind}**")
            for column, (preset, image) in zip(st.columns(max(3, len(images))), images.items()):
                buffer = BytesIO()
                image.save(buffer, "PNG", compress_level=1)
                name = f"{kind}-{preset}.png".lower().replace(" ", "-")
                z.writestr(name, buffer.getvalue())
                column.image(buffer.getvalue(), caption=preset)
                column.download_button("Download", buffer.getvalue(), name, "image/png",
                                       key=name, on_click="ignore")

    st.download_button("Download all", archive.getvalue(), "reading-activity.zip", "application/zip",
                       type="primary", on_click="ignore")
