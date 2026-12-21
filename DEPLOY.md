# Deploying Reading Activity on Streamlit Community Cloud

Chosen host: **Streamlit Community Cloud** (free, no card). Research updated 2026-12-21 from Streamlit's own docs (sources at the end). Facts I couldn't confirm are marked **(unverified)**.

## Status

- **Repo:** https://github.com/mimilazarova/reading-activity (branch `main`, app file `app.py` at the repo root).
- **App prepared for the cloud:** yes, see section 2. The changes are made locally and still need to be pushed.
- **Deployed:** not yet. Deploying needs you to sign in at share.streamlit.io with your GitHub account, so I can't do it for you.
- **Public link:** you get it when you deploy (section 4). Suggested address: `https://reading-activity.streamlit.app`, if that name is still free.

## 1. What Community Cloud needs

| Need | This project |
|---|---|
| A GitHub repo you have admin rights on. Public repos need no extra permission; private ones need the `repo` scope | Yours, so you're admin |
| An entry file | `app.py` at the root |
| Python packages, from the first file found in this order: `uv.lock`, `Pipfile`, `environment.yml`, `requirements.txt`, `pyproject.toml` (that last one is read with Poetry) | `uv.lock` is used, so the exact tested versions get installed |
| System packages in `packages.txt` at the root, one apt package per line. Apps run on **Debian 11 "bullseye"** | `packages.txt` with `libfribidi0` |
| Theme in `.streamlit/config.toml` at the root | Already there |
| Secrets pasted into the app's settings, never committed. Read with `st.secrets`; top-level keys are also set as environment variables **(unverified today, from Streamlit's general secrets docs)** | Optional `OPENLIBRARY_CONTACT` |
| Python version, picked under "Advanced settings". Default 3.12; every version still getting security updates is offered | Now works on **3.12 and newer**, tested on 3.12 and 3.14 |

**Who can see it:** a public repo gives a public app ("This app is public and searchable"). You can switch it to "Only specific people can view this app" under Settings → Sharing, but you're allowed only one private app at a time.

**Other rules:** apps are hosted in the United States, which you can't change. Updates triggered by pushes to GitHub are limited to five per minute.

**Sleep and resource limits:** none of the pages I read this time state them. The older figures still hold as far as I know: the app sleeps after 12 hours with no visitors, a visitor wakes it with a button, and memory is 690 MB to 2.7 GB **(unverified, dated February 2024)**.

## 2. Changes made so the app runs there

All 34 tests pass on Python 3.12 and 3.14 after these changes.

1. **Font crash guard:** the even-height digits need Pillow's libraqm, which needs `libfribidi`. `packages.txt` installs it, and `render.py` now skips that font feature if libraqm is still missing, so the worst case is slightly uneven digits, not a crash. I tested the fallback path.
2. **Python 3.12 and up:** `requires-python` was 3.14 or newer, and Community Cloud's default is 3.12. It's now `>=3.12` and `uv.lock` was regenerated. Nothing in the code needed 3.14.
3. **Smaller uploads:** photos are shrunk to at most 2000 px on the long side as soon as they're opened. The images are only 1080 px wide, so quality is the same and memory use drops.
4. **Open Library contact:** Open Library asks frequent users to put a contact in the `User-Agent`. `lookup.py` now adds `OPENLIBRARY_CONTACT` if it's set. Leave it out and lookups still work, just at Open Library's lower rate.
5. **Privacy note:** under the photo box: "Your photo is only used to make the images: it is never saved. Book search by Open Library", with a link to Open Library.

Unchanged: the AI toggle stays commented out, so no Anthropic key is needed and visitors can't spend your credits. Don't add one to the secrets.

## 3. Before you deploy

1. Push the changes in section 2 to GitHub.
2. Decide whether the repo stays public. A public repo means a public app, and anyone can read the code, your logos and the commit history, including your commit email.
3. Optional: choose a contact for Open Library, ideally a dedicated email address rather than your personal one.

## 4. Deploy, step by step

1. Go to **share.streamlit.io** and sign in with GitHub.
2. If asked, connect your GitHub account: **Connect GitHub account** → **Authorize streamlit**.
3. Click **Create app** (top right) → **Yup, I have an app**.
4. Fill in:
   - Repository: `mimilazarova/reading-activity`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL: `reading-activity` (6 to 63 characters; pick another if it's taken)
5. Open **Advanced settings**:
   - Python version: **3.12** or newer (3.14 matches your laptop)
   - Secrets (optional), in TOML:
     ```toml
     OPENLIBRARY_CONTACT = "your-contact@example.com"
     ```
   - **Save**.
6. Click **Deploy**. The first build installs everything and takes a few minutes. You can watch the log on the page.
7. Your public link is the App URL, for example `https://reading-activity.streamlit.app`. Without a custom name it looks like `https://mimilazarova-reading-activity-app-<code>.streamlit.app`.

To change the address or secrets later: your workspace → the ⋮ menu next to the app → **Settings** (General tab for the address, Secrets tab for secrets).

Every push to `main` redeploys the app automatically.

## 5. Check after it's live

- Load the page in both light and dark mode, and toggle Christmas mode.
- Look up a book (press Enter in the title field).
- Upload a real phone photo, including an iPhone HEIC one, and download an image.
- Check the digits on the images look even. If they're slightly uneven, libraqm didn't load there, and the app is using the fallback.
- Look at the app's logs for errors during the first days.

## 6. What I couldn't verify

- Current sleep rules and memory limits: the pages I read today don't state them.
- The exact Python versions in the dropdown. The docs only say every version still getting security updates.
- Whether `libfribidi0` is actually needed on Community Cloud, and whether `pillow-heif` installs cleanly there. Both should work, and the font fallback covers the first.
- Streamlit's terms of service. Read them before sharing the link widely.
- How the app behaves with many visitors at once.

## Sources

- [Deploy your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app) and [the deploy steps](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
- [File organization](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization)
- [Secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
- [Connect your GitHub account](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account)
- [App settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/app-settings) and [share your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)
- [Community Cloud status and limitations](https://docs.streamlit.io/deploy/streamlit-community-cloud/status)
- [Open Library developer rules](https://openlibrary.org/developers/api)
