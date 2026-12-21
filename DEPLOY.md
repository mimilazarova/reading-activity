# Putting Reading Activity online for everyone, for free

Research done 2026-12-20. Nothing has been deployed or changed in the app. Facts below come from the providers' official docs unless marked **(unverified)**. Free tiers change often, so recheck the linked pages before you rely on a number.

## Recommendation

**Use Streamlit Community Cloud, with the AI toggle off for the public version.**

- It is the only free option I found that runs a Streamlit app as-is, with no card and no Dockerfile.
- It needs a public GitHub repo, which this project can be once it's in its own repo.
- Leaving AI off means no API key is stored, so strangers can't spend your Anthropic credits.
- Three small fixes are needed first (section 4). Without them, the app may crash on the server or be blocked by Open Library.

The main cost of this route is that the app **goes to sleep after 12 hours without visitors**. The next visitor has to click a button to wake it, which takes a short while.

## 1. Hosting options compared

| Option | Free? | Runs this app? | Sleeps? | Verdict |
|---|---|---|---|---|
| **Streamlit Community Cloud** | Yes, no card | Yes, designed for it | After 12 h without traffic; any visitor can wake it | **Best fit** |
| Render, free web service | Yes | Needs a Dockerfile or start command. Only **512 MB RAM and 0.1 CPU** | After 15 min idle; about 1 min to start again | Likely too small (see memory below) |
| Google Cloud Run | Free monthly allowance, but **needs a billing account with a card** | Needs a Dockerfile | Scales to zero, so a cold start per visit | Works, but a card on file means a surprise bill is possible |
| Hugging Face Spaces | Static Spaces only | The docs say Docker and Gradio Spaces **need a paid plan** to create. Whether Streamlit is still offered is unclear | Free hardware sleeps | **Not viable for free** |
| Your own laptop, shared through a tunnel | Free | Yes | Only works while the laptop is on | **(not researched)**, only for demos |

Details behind the table:

**Streamlit Community Cloud** ([docs](https://docs.streamlit.io/deploy/streamlit-community-cloud))
- Resource limits, as stated in the docs ["as of February 2024", and "may change at any time without notice"](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app): CPU 0.078 to 2 cores, memory 690 MB to 2.7 GB, storage up to 50 GB.
- A public repo gives a public app. You need admin rights on the repo. Apps are hosted in the United States, and you can't change that.
- Everything is built from the **repo root**, even if the app file is in a subfolder.
- The server runs Debian 11 "bullseye". System packages go in a `packages.txt` file, one per line.
- Python packages: it picks the first file it finds, in the order `uv.lock`, `Pipfile`, `environment.yml`, `requirements.txt`, `pyproject.toml`. This project has a `uv.lock`, so that is used. You pick the Python version in "Advanced settings".
- Secrets are pasted into the app's settings and are not committed to the repo.
- Not stated in the docs I read: any terms of service or rules on commercial use. **Read the terms on streamlit.io before launching.** The docs only say that apps "primarily used by a for-profit company" can't ask for extra resources.

**Render free** ([docs](https://render.com/docs/free)): 512 MB RAM and 0.1 CPU, spins down after 15 minutes without traffic and takes about a minute to start again, 750 free hours a month, no persistent disk.

**Google Cloud Run** ([pricing](https://cloud.google.com/run/pricing), [free features](https://docs.cloud.google.com/free/docs/free-cloud-features)): the monthly free allowance is 2 million requests, 180,000 vCPU-seconds and 360,000 GiB-seconds. It stays free but requires a billing account, and Google can change the tier with 30 days' notice. Whether Streamlit's websocket connection needs special settings on Cloud Run **(unverified)**.

**Hugging Face Spaces** ([overview](https://huggingface.co/docs/hub/spaces-overview)): the overview lists only Gradio, Docker and static HTML as SDKs, yet the [Streamlit page](https://huggingface.co/docs/hub/spaces-sdks-streamlit) still describes creating one. The pages disagree, so I couldn't confirm it. Free CPU is 2 vCPU and 16 GB.

## 2. Will the app fit in the free memory?

I measured one render with a 12-megapixel phone photo (an 8.8 MB JPEG): the process peaked at **about 223 MB** (about 51 MB of that is just Streamlit), and creating the 10 images took 0.9 s.

- **Community Cloud (2.7 GB max):** fine for a handful of people at once. Each visitor's session holds their own photo and images, so a crowd would eventually hit the limit.
- **Render free (512 MB):** one render plus Streamlit's own running server is already close to the limit. I did not measure the running server, but I wouldn't use it.
- **Easy saving:** shrink uploaded photos to a long side of about 2000 px as soon as they're opened. The images are only 1080 px wide anyway, so quality is unchanged and memory use drops a lot. This is a one-line change.

## 3. Things that differ once it's public

### AI and your Anthropic key
- Today the AI toggle is switched on by anyone who can see it, as soon as a key exists on the machine. If the key is on a public server, **every visitor can spend your money**.
- Anthropic lets you set a [monthly spend limit and rate limits per workspace](https://platform.claude.com/docs/en/manage-claude/workspaces.md), lower than your organization's. Use a separate workspace for this app if you ever turn AI on publicly. Setting limits through the API is an early-access preview, so use the Console.
- Options, cheapest first:
  1. **No key on the server.** The toggle stays greyed out and the public app is free to run. *Recommended.*
  2. **Visitors paste their own key** into a field (needs a small code change).
  3. **Your key with a small workspace cap**, accepting that it can run out for everyone.

### Open Library ([developer rules](https://openlibrary.org/developers/api))
- All lookups now come from the **server's one address**, so every visitor shares the same limit: **1 request per second**, or **3 per second** if requests carry a `User-Agent` with the app name and a contact email or phone number. The page asks for this from apps with "regular, frequent use". Our current `ReadingActivity/0.1` has no contact, which doesn't meet the rule.
- Breaking the rules "may result in aggressive rate limiting or blocking". The page also says the API is not meant for "high-traffic commercial infrastructure". A free hobby app is fine, but a viral one could get blocked.
- Good news: the app already caches searches, and the cover thumbnails load **directly in the visitor's browser** from `covers.openlibrary.org`, which is the way Open Library recommends for public pages ([covers rules](https://openlibrary.org/dev/docs/api/covers)). Their 100-requests-per-5-minutes limit applies only to lookups by ISBN-type ids, not the cover ids we use.
- The contact email goes in the User-Agent, so **don't commit it to a public repo.** Use a secret, and consider a dedicated address.

### Privacy
- Photos are processed in memory and the app saves nothing. Streamlit's servers are in the United States, so say so in a short notice on the page.
- Photo location data is never read, and every image the app makes has its metadata removed. This is tested.
- If AI is on, the photo goes to Anthropic. With AI off, nothing leaves except the book title sent to Open Library.
- I haven't checked legal duties such as the GDPR for European visitors. A one-paragraph privacy note covers the basics, and I can't advise on more.

### Fonts
Raleway is under the SIL Open Font Licence, which allows including it in a public repo. The licence file is already in `fonts/`.

## 4. Fixes to make before deploying

1. **Font features can crash the app on the server.**
   - The digits in `render.py` rely on a Pillow feature (libraqm) that needs the system library `libfribidi`. I confirmed the failure mode here: without it, drawing text raises `KeyError: 'setting text direction, language or font features is not supported without libraqm'`. One report says plain `python:slim` images lack it **(unverified on Streamlit Cloud)**.
   - Fix: add a `packages.txt` containing `libfribidi0`, **and** make `render.py` skip the `lnum` feature when `features.check("raqm")` is false. The fallback only costs slightly uneven digits.
2. **Make Open Library requests identify the app:** read the contact email from a secret and add it to the User-Agent.
3. **Shrink uploads** to about 2000 px on the long side (section 2).
4. **Python version:** `pyproject.toml` requires Python 3.14 or newer. Community Cloud says it supports every Python version still getting security updates, so 3.14 should be selectable **(unverified)**. If it isn't, lower `requires-python` and re-run the tests.
5. **Public-facing touches:** a short "how it works and what happens to your photo" note on the page, and a link back to Open Library as a courtesy (they appreciate it).

## 5. Steps to go live

1. Make a new GitHub repo from the `book_reading_activity/` folder, so the app file is at the repo root. `playground/` isn't a git repo and shouldn't be pushed whole, because it holds your other projects. Keep `.gitignore` as is.
2. Make the fixes in section 4 and re-run `uv run pytest`.
3. Check the repo for secrets before it goes public. None are in it today.
4. At share.streamlit.io, sign in with GitHub, choose the repo, set the entry file to `app.py`, and pick the Python version under "Advanced settings".
5. Add the Open Library contact as a secret. Leave the Anthropic key out.
6. Open the live app and try a real HEIC phone photo and a lookup.
7. Watch the app's logs and resource use for the first week.

## 6. What I couldn't verify

- Current Community Cloud limits. The docs' figures are dated February 2024.
- Streamlit's terms of service.
- Whether the Streamlit SDK is still offered on Hugging Face Spaces.
- Whether `libfribidi0` is needed on Community Cloud, and whether `pillow-heif` installs cleanly there. Both are expected to work but weren't tried.
- Cloud Run websocket settings for Streamlit.
- Any other provider (Fly.io, Railway, Koyeb and so on). Search results were mostly third-party blogs that disagreed, so I left them out.
- Real-world memory with several visitors at once. I only measured a single render.

## Sources

- [Streamlit Community Cloud docs](https://docs.streamlit.io/deploy/streamlit-community-cloud): [manage your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app), [app dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies), [share your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)
- [Render free instances](https://render.com/docs/free)
- [Google Cloud Run pricing](https://cloud.google.com/run/pricing) and [free tier features](https://docs.cloud.google.com/free/docs/free-cloud-features)
- [Hugging Face Spaces overview](https://huggingface.co/docs/hub/spaces-overview) and [Streamlit SDK page](https://huggingface.co/docs/hub/spaces-sdks-streamlit)
- [Open Library developer rules](https://openlibrary.org/developers/api) and [covers API](https://openlibrary.org/dev/docs/api/covers)
- [Anthropic workspaces and limits](https://platform.claude.com/docs/en/manage-claude/workspaces.md)
- [Pillow ImageFont docs](https://pillow.readthedocs.io/en/latest/reference/ImageFont.html), for the libraqm requirement
