# Reading Activity: plan

A small local Streamlit app. You upload a photo and enter what you read, and it gives back Strava-style images you can post on social media.

Status: built on 2026-12-16. The AI calls have only been tested against a local stand-in, not the real API.

Small changes made while building: a long title and author go on two lines; the stats card centres its stats; the session title field shows the automatic title as a placeholder, so it follows the time until you type your own.

Guiding rule: the simplest code that does the job. No classes where functions will do, no config files, no retries, no abstractions written for later.

---

## 1. Inputs

| Field | Widget | Required | Notes |
|---|---|---|---|
| Photo | `st.file_uploader` | no | JPEG, PNG, WEBP, HEIC. Without a photo, only the transparent stickers are made |
| Book title | text input | no | can be filled from a lookup suggestion or photo detection |
| Author | text input | no | can be filled from a lookup suggestion |
| Pages read (this session) | number input, ≥ 1 | yes | |
| Time spent | two number inputs side by side: hours (default 0) and minutes | yes | the total must be ≥ 1 minute; shown on images as e.g. "1h 05m" |
| Current page | number input | no | |
| Total pages | number input | no | can be filled from a lookup suggestion |
| Date and time | date input + time input | no | pre-filled from the photo's EXIF, otherwise now |
| Session title | text input | no | pre-filled from the time of day, editable |

All stats are typed in by hand. No reading-app integrations, no saved history.

## 2. Calculated stats (`stats.py`)

Each stat appears only when the fields it needs are filled in.

- **Time spent**: total minutes = hours × 60 + minutes. If the minutes field is over 59, an `on_change` callback moves the extra into hours (0h 90m becomes 1h 30m). That's one `divmod` in `stats.py`.
- **Pace**: pages read ÷ (total minutes ÷ 60), shown as a whole number of pages/hour. Always available, since time is required.
- **% complete**: current page ÷ total pages, kept between 0 and 100. Needs both fields.
- **Pages left**: total pages − current page, never below 0. Needs both fields.
- **Day of week**: from the date, e.g. "Sunday".
- **Session title**: from the time of day:
  - 05:00–11:59 Morning Read
  - 12:00–13:59 Lunchtime Read
  - 14:00–16:59 Afternoon Read
  - 17:00–20:59 Evening Read
  - 21:00–04:59 Late Night Read

Left out on purpose: word estimates, time to finish, streaks, totals across sessions.

If the current page is greater than total pages, show a warning and leave out the progress stats.

## 3. Photo handling

- **HEIC**: `pillow-heif` registers HEIC support with Pillow.
- **Rotation**: `ImageOps.exif_transpose` straightens phone photos.
- **EXIF date and time**: read `DateTimeOriginal` (Exif IFD `0x8769`, tag `36867`) to pre-fill the date and time. If it's missing, use now.
- **GPS**: never read.
- **Metadata**: every output image is built fresh and saved as PNG with no EXIF.

## 4. Book lookup (`lookup.py`)

**When it runs**
- When you stop typing in the title field for 0.7 s (no Enter needed), or click **"Look up book"**.
- **All fields count as you type:** text fields commit 0.4 s after you stop typing. The number fields are text fields that accept whole numbers only (Streamlit's number field has no live mode), and show a red note for anything else. Each has − and + buttons inside the right end of the box, like Streamlit's number field (`STEPPER_CSS` in `app.py`).
- The button is disabled while the title field is empty. Photo detection (section 5) can still find a book without a typed title.

**What it calls**
- Open Library search: `https://openlibrary.org/search.json`
- Parameters: `title`, `limit=3`, `fields=key,title,author_name,number_of_pages_median,cover_i`
- Covers come from `https://covers.openlibrary.org/b/id/{cover_i}-M.jpg`.

**How results are shown**
- Results are suggestions: each match is a small card with title, author, pages, cover thumbnail, and a source label.
- Nothing is filled in until you click **"Use this"** on a card.
- Clicking it fills the author and total pages.
- Implementation: use an `on_click` callback that sets the widget values in `st.session_state`. Streamlit doesn't allow changing a widget's state after it has been drawn in the same run.

**Requests**
- 5 s timeout.
- A generic User-Agent string (`ReadingActivity/0.1`) with no personal details.
- Network errors show a short, non-fatal message.
- Results are cached with `st.cache_data`.

**Change from the design session:** the search returns *works*, not editions, so the page count is the median across editions. Cards show it as "~310 pages". Showing a page count per edition would take a second request per work (`/works/{key}/editions.json`), and that is left for later.

## 5. AI (`ai.py`, optional)

**Model and settings**
- Model: `claude-haiku-5-5`, called through the `anthropic` Python SDK.
- Structured output: a JSON schema via `output_config.format`.
- Effort: `low`.
- One helper, `ask_haiku(content)`, makes every call, using one shared schema: `{found: bool, title: str|null, author: str|null, pages_guess: int|null}`.
- If `stop_reason` isn't `end_turn`, or the call raises, the answer is treated as "no suggestion". No retries and no fallback models.

**Toggle**
- `st.toggle("AI suggestions")`, **off** every time the app starts.
- It is greyed out with the hint "Add Anthropic credentials to enable AI" when neither `ANTHROPIC_API_KEY` is set nor the `~/.config/anthropic/` folder from `ant auth login` exists. This is a two-line check that makes no API call.
- Credentials: `ant auth login` (preferred) or `ANTHROPIC_API_KEY`.

**Hard rule:** no Anthropic call is made unless the toggle is on. `ask_haiku` takes the toggle value as an argument and returns nothing when it's off, so the rule is checked in one place.

**What it does when on**

1. **Book from photo**
   - Runs automatically once per uploaded photo, cached with `st.cache_data` on the photo bytes.
   - If AI is switched on after the upload, it runs at that point.
   - The photo is shrunk to a long side of ~1024 px and sent as JPEG.
   - A found book goes into the Open Library search. Its cards are labelled "detected from photo".
2. **Title fallback**
   - Runs only when an Open Library search for a typed title returns 0 matches.
   - Haiku corrects the title and author, then Open Library is searched again with the corrected title.
3. **AI guess**
   - If the second search also finds nothing, Haiku's author and `pages_guess` are shown as a card labelled **"AI guess"**, with no cover.

Cost: each call is well under a tenth of a cent.

## 6. Outputs (`render.py`)

### Formats
Every run with a photo makes three formats. Without a photo, only the sticker is made, and the ratio and crop controls are hidden:
- **Overlay**: your photo with the stats at the bottom, no shading.
- **Stats card**: a dark background with the same layout, no photo.
- **Sticker**: transparent PNG, 1080 px wide, height fitted to the content. No shadows.

### Presets
Every preset is generated. A preset is skipped if its stats are missing.

All presets share:
- **Header**: session title, plus day and date in small text.
- **Book line**: title · author. Missing parts are left out, and with neither the line isn't drawn. No cover on any image (covers only show in the lookup suggestions).

They differ in their big numbers:

| Preset | Big numbers | Extra |
|---|---|---|
| Session | pages read · time · pace | always generated |
| Progress | pages read · % complete · pages left | progress bar; needs current page and total pages |
| Minimal | one big "42 pages" | none |

So each run produces at most 3 presets × 3 formats = 9 images, plus one **Tall** sticker for Instagram Stories: 640 px wide, transparent, with the header, book, pages, time, pace and (when known) the progress bar stacked in a centred column.

### Sizes and cropping
- **Ratio selector** (Instagram sizes only):
  - **9:16** (default): 1080×1920
  - **4:5**: 1080×1350
  - **1:1**: 1080×1080
- The stats card uses the same ratio. The sticker ignores it.
- **Crop position slider** (0–100, default 50): when the ratio doesn't match the photo, the photo is cropped to fill, and the slider picks which part is kept (top to bottom or left to right).

### Style (one fixed style)
- **Font**: Raleway Medium for everything (open font licence, bundled in `fonts/`).
- **Colour**: only the palette in `color_palette.md`, no derived shades. Image text and the progress fill are orange wine amber; the photo overlay fades into midnight; the stats card is a midnight card in a dusk violet frame, cut tight to its content (about 900 to 1140 px wide, 600 to 670 px tall) with even padding (the ratio selector doesn't change it); the empty progress track is silver sage.
- **Christmas mode** (a third mode next to light and dark, on at the start; `CHRISTMAS_AT_START` in `app.py`): merlot red, silver sage green, amber gold, moonlight snow on midnight. Streamlit themes are only light and dark, so a "Christmas mode" toggle under the title restyles the page with CSS: midnight page, merlot inputs, sage borders, gold buttons, a candy-cane stripe on top and tree emojis in the title. The stats card is merlot with snow text, a sage frame and a string of gold, snow and blush lights. The photo overlay and stickers are unchanged. Light and dark are untouched and come back when the toggle is off.
- **Cards follow the mode**: the stats cards are redrawn whenever the mode changes: the Christmas toggle, or light and dark in the browser. Streamlit doesn't rerun the page on a light/dark switch, so a small fragment (`watch_theme` in `app.py`) checks once a second and reruns the page when it changes.
- **App theme**: `.streamlit/config.toml`. Light: moonlight background, midnight text, silver sage input boxes, merlot buttons, blush caption box. Dark: midnight background, pét-nat blush text, moonlight links, dusk violet input boxes, amber buttons, merlot caption box. All borders are pencil graphite (#2F3242). The page is a centred header (logo slot, title), a divider, then three columns on desktop: Book (title, look-up, author), Photo (AI toggle, drag-and-drop box, preview) and Activity (the stats). On mobile the columns stack, each under a heading with a divider. The logo slot sits above the title and shows `logos/logo.png` (transparent background, so the same file works on light and dark, 210 px wide) and `logos/christmas.png` in Christmas mode (140 px), or a placeholder if the file is missing.
- **Layout**: big numbers with small labels underneath.
- **Branding**: no watermark or logo.

## 7. Sharing

- A gallery of all generated images, grouped by format, each with its own `st.download_button`.
- A **"Download all"** button that downloads a zip of every PNG (built with `zipfile` in memory).
- A **caption** built from a fixed template (no AI), shown in `st.code` so it gets a copy button:
  `Evening Read: 42 pages of The Hobbit by J.R.R. Tolkien (68% done) #reading #booksky`
  Parts with no data are left out. With no title it becomes e.g. `Evening Read: 42 pages in 1h 05m #reading #booksky`.

## 8. Project setup

```
book_reading_activity/
├── PLAN.md
├── pyproject.toml      # uv project, own .venv
├── app.py              # Streamlit UI only
├── stats.py            # calculated stats, session title
├── render.py           # overlay / card / sticker images
├── lookup.py           # Open Library search and response parsing
├── ai.py               # Haiku calls, credential check
├── fonts/              # Raleway TTF + licence
└── tests/
    ├── test_stats.py
    ├── test_render.py
    └── test_parsing.py
```

- **Dependencies**: `streamlit`, `pillow`, `pillow-heif`, `requests`, `anthropic`. Dev dependency: `pytest`.
- **Python**: the system has 3.14. If Streamlit doesn't support it yet, pin 3.13 with `uv`.
- **Run**: `uv run streamlit run app.py`, local only. The code avoids anything that would block running it from a phone on the home network or deploying it later.

## 9. Tests (`pytest`, no live network)

- **`test_stats.py`**:
  - pace and its rounding
  - time normalising (0h 90m → 1h 30m, 1h 60m → 2h 0m, 0h 0m rejected)
  - progress at 0%, 100%, and with current page > total
  - pages left never below 0
  - day of week
  - session-title boundaries (04:59/05:00, 11:59/12:00, 13:59/14:00, 16:59/17:00, 20:59/21:00)
- **`test_render.py`**:
  - every preset × format renders at the expected size
  - the sticker has an alpha channel with transparent pixels
  - outputs carry no EXIF
  - Progress is skipped without current page and total pages, and Session and Minimal are always generated
  - renders with no title, author or cover
- **`test_parsing.py`**: Open Library JSON → suggestion cards, and Haiku structured output → suggestion and "no book found" results, using small example responses written inline as dicts in the test file.

## 10. Build order

1. `uv init`, add dependencies, check that Streamlit runs on this Python version, download the font.
2. `stats.py` + `test_stats.py`.
3. `render.py` + `test_render.py`, checked by eye with a sample photo.
4. `app.py` with manual inputs only: inputs, EXIF pre-fill, ratio and crop controls, gallery, downloads, zip, caption. **This is the first usable version.**
5. `lookup.py` + parsing tests, then the "Look up book" button and suggestion cards.
6. `ai.py`: credential check, toggle, photo detection, title fallback, AI guess.
7. Final pass: run the whole test suite, try the full flow with a real photo (AI off, then on).

## 11. To check while building

- Confirm Haiku 5.5 accepts images (`image_input` in the Models API) before writing the photo-detection call.
- Check the exact Python SDK form of structured outputs and effort against the SDK docs before writing `ai.py`.
- Check whether the current Streamlit release supports Python 3.14.

## 12. Later (not in v1)

- Accent colour picker; more themes
- Page counts per edition from Open Library
- Streaks and totals (needs storage)
- Using it from a phone on the home network (open port 8501 in firewalld) or on Streamlit Community Cloud (password gate, secrets)

## Wine equivalent (last group in the gallery)

- **What:** its own group under the stickers, after a divider and titled "Wine equivalent". It has the usual header (session title, date, book line) and two numbers (pages and time), then the glasses of wine as one group: the number with GLASS (for exactly 1) or GLASSES under it, and the row of drawn wine glasses to the right of both (whole ones full, the last one part full). There is no note about the rate on the image.
- **Formats:** overlay, stats card and sticker (the same three looks and modes as the rest). With no photo, only the sticker.
- **Rate:** `MINUTES_PER_GLASS = 40` in `stats.py`. Research found no study. The only direct answer was one lifestyle site (35 to 45 minutes a glass, no source); the "one drink an hour" figure is how fast the liver clears alcohol, not drinking speed. The rate isn't printed on the image, so change it in `stats.py` if you find a better one.
- **Count:** time / 40, one decimal, at least 0.1. A glass is the usual 150 ml pour.
- **Limit:** at most 10 glasses are drawn; more than that adds a "+" after the row.
