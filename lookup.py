"""Open Library search. No key needed."""

import os

import requests

# Open Library asks apps to name a contact. Set OPENLIBRARY_CONTACT as a secret (never commit it).
CONTACT = os.environ.get("OPENLIBRARY_CONTACT")
HEADERS = {"User-Agent": f"ReadingActivity/0.1 ({CONTACT})" if CONTACT else "ReadingActivity/0.1"}


def parse(response):
    return [
        {
            "title": doc.get("title", ""),
            "author": ", ".join(doc.get("author_name", [])[:2]),
            "pages": doc.get("number_of_pages_median"),
            "cover_id": doc.get("cover_i"),
        }
        for doc in response.get("docs", [])
    ]


def cover_url(cover_id):
    return f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg"


def search(title):
    params = {"title": title, "limit": 3, "fields": "key,title,author_name,number_of_pages_median,cover_i"}
    response = requests.get("https://openlibrary.org/search.json", params=params, headers=HEADERS, timeout=10)  # Open Library can take over 5 s
    response.raise_for_status()
    return parse(response.json())
