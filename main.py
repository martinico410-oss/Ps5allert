import os
import re
import json
import hashlib
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
MAX_PRICE = 450.0
STATE_FILE = Path("state.json")

# Search pages for new PS5 Digital consoles. Retailer pages may change or block automated requests.
SOURCES = [
    ("Amazon Italia", "https://www.amazon.it/s?k=playstation+5+digital"),
    ("MediaWorld", "https://www.mediaworld.it/it/search.html?query=playstation%205"),
    ("Unieuro", "https://www.unieuro.it/online/search/?q=playstation%205"),
    ("Euronics", "https://www.euronics.it/search/?q=playstation%205"),
    ("GameStop Italia", "https://www.gamestop.it/SearchResult/QuickSearch?q=playstation%205"),
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
}

def telegram_send(message: str) -> None:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    response = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": True},
        timeout=20,
    )
    response.raise_for_status()

def load_seen() -> set:
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return set(data.get("seen", []))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return set()

def save_seen(seen: set) -> None:
    STATE_FILE.write_text(
        json.dumps({"seen": sorted(seen)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

def extract_prices(text: str):
    # Handles common Italian/European price formats such as 449,99 €, € 449.99 and 449 €.
    patterns = [
        r"€\s*([0-9]{1,3}(?:[.\s][0-9]{3})*(?:,[0-9]{2})?)",
        r"([0-9]{1,3}(?:[.\s][0-9]{3})*(?:,[0-9]{2})?)\s*€",
    ]
    found = set()
    for pattern in patterns:
        for raw in re.findall(pattern, text):
            value = raw.replace(" ", "").replace(".", "").replace(",", ".")
            try:
                price = float(value)
                if 100 <= price <= MAX_PRICE:
                    found.add(price)
            except ValueError:
                pass
    return sorted(found)

def page_check(name: str, url: str, seen: set) -> int:
    print(f"Controllo {name}: {url}")
    try:
        response = requests.get(url, headers=HEADERS, timeout=25)
        response.raise_for_status()
    except requests.RequestException as exc:
        print(f"Pagina non raggiungibile ({name}): {exc}")
        return 0

    soup = BeautifulSoup(response.text, "html.parser")
    page_text = " ".join(soup.stripped_strings)
    lowered = page_text.lower()

    # Deliberately conservative keyword filter. It can still produce false positives:
    # open the retailer link and verify model, condition, seller and shipping cost.
    has_ps5 = "ps5" in lowered or "playstation 5" in lowered
    has_digital = "digital" in lowered
    has_new_word = any(word in lowered for word in ("nuovo", "nuova", "nuovi", "nuove"))
    if not (has_ps5 and has_digital):
        print(f"Nessun risultato PS5 Digital riconoscibile su {name}.")
        return 0

    prices = extract_prices(page_text)
    if not prices:
        print(f"Nessun prezzo entro {MAX_PRICE:.0f} euro riconosciuto su {name}.")
        return 0

    # Page-level detection is only a lead, not proof that the matching price belongs
    # to a new PS5 Digital listing. Send one alert per retailer/price combination.
    alerts = 0
    for price in prices:
        fingerprint = hashlib.sha256(f"{name}|{price:.2f}|{url}".encode()).hexdigest()[:20]
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        condition_note = "La pagina contiene anche riferimenti a nuovo/nuova." if has_new_word else (
            "Verifica con attenzione che sia nuovo: la pagina non mostra chiaramente la condizione."
        )
        message = (
            f"Possibile offerta PS5 Digital – {name}\n"
            f"Prezzo rilevato nella pagina: {price:.2f} €\n"
            f"Limite impostato: {MAX_PRICE:.0f} € (spedizione da verificare)\n"
            f"{condition_note}\n\n"
            f"Apri e verifica modello, venditore, disponibilità e spedizione:\n{url}\n\n"
            "Non è un acquisto automatico: controlla la pagina prima di pagare."
        )
        telegram_send(message)
        alerts += 1
    return alerts

def main():
    first_run = not STATE_FILE.exists()
    seen = load_seen()
    if first_run:
        telegram_send(
            "Monitor PS5 attivato. Obiettivo: PS5 Digital nuova, massimo 450 €. "
            "Controllerò periodicamente i negozi; spedizione e condizioni "
            "vanno sempre verificate manualmente."
        )
    total = 0
    for name, url in SOURCES:
        total += page_check(name, url, seen)
    save_seen(seen)
    print(f"Controllo terminato. Avvisi inviati: {total}")

if __name__ == "__main__":
    main()
