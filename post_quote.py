import json
import os
import random
import requests

WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]
API_BASE = "https://www.thaqalayn-api.net/api/v2"
HISTORY_FILE = "posted_quotes.json"


def load_posted_ids():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_posted_ids(posted_ids):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(list(posted_ids), f, indent=2)


def get_nahjul_balagha_id():
    res = requests.get(f"{API_BASE}/allbooks", timeout=15)
    res.raise_for_status()
    books = res.json()

    for book in books:
        book_id = str(book.get("bookId", ""))
        book_name = str(book.get("BookName", book.get("bookName", "")))
        if "balagha" in book_id.lower() or "balagha" in book_name.lower():
            print(f"Found bookId: {book_id}")
            return book_id

    raise ValueError(f"Nahjul Balagha not found in allbooks: {[b.get('bookId') for b in books]}")


def get_unposted_quote(posted_ids):
    book_id = get_nahjul_balagha_id()
    response = requests.get(f"{API_BASE}/{book_id}", timeout=15)
    response.raise_for_status()
    hadiths = response.json()

    available = [
        h for h in hadiths
        if str(h.get("id")) not in posted_ids and h.get("englishText")
    ]

    if not available:
        posted_ids.clear()
        available = [h for h in hadiths if h.get("englishText")]

    return random.choice(available)


def post_to_discord(quote):
    arabic = quote.get("arabicText", "").strip()
    english = quote.get("englishText", "").strip()
    chapter = quote.get("chapter", "Nahjul Balagha")
    quote_id = quote.get("id")

    description = ""
    if arabic:
        description += f"{arabic}\n\n"
    description += f"**Translation:**\n{english}"
    if len(description) > 4000:
        description = description[:3997] + "..."

    payload = {
        "username": "Imam Ali (as) Quotes",
        "embeds": [
            {
                "title": f"{chapter} (#{quote_id})",
                "description": description,
                "color": 3066993,
                "footer": {
                    "text": f"Source: {quote.get('book', 'Nahjul Balagha')} • Thaqalayn.net"
                },
            }
        ],
    }

    res = requests.post(WEBHOOK_URL, json=payload, timeout=15)
    res.raise_for_status()


def main():
    posted_ids = load_posted_ids()
    quote = get_unposted_quote(posted_ids)
    post_to_discord(quote)

    posted_ids.add(str(quote.get("id")))
    save_posted_ids(posted_ids)
    print(f"Posted quote ID #{quote.get('id')} successfully.")


if __name__ == "__main__":
    main()
