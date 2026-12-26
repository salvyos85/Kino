
import requests
from bs4 import BeautifulSoup
import json
import os
import re
from datetime import datetime, timezone

URL = "https://www.kinolyno.gr/drawn-numbers/history/200"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
    "Accept-Language": "el-GR,el;q=0.9,en;q=0.8"
}

response = requests.get(URL, headers=headers, timeout=40)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

if "Please wait while your request is being verified" in response.text:
    raise Exception("Το Kinolyno μπλόκαρε την αυτοματοποιημένη πρόσβαση (Cloudflare).")

draws = []

for row in soup.select("tr"):
    cells = row.find_all(["td", "th"], recursive=False)

    if len(cells) < 23:
        continue

    values = [c.get_text(" ", strip=True) for c in cells]

    draw_id = values[0]
    date = values[1]
    time = values[2]

    if not draw_id.isdigit():
        continue

    numbers = []
    for value in values[3:]:
        if re.fullmatch(r"\d{1,2}", value):
            n = int(value)
            if 1 <= n <= 80:
                numbers.append(n)

    if len(numbers) != 20 or len(set(numbers)) != 20:
        continue

    draws.append({
        "drawId": int(draw_id),
        "date": date,
        "time": time,
        "numbers": numbers
    })

# Μοναδικές κληρώσεις
unique = {d["drawId"]: d for d in draws}
draws = sorted(unique.values(),
               key=lambda d: d["drawId"],
               reverse=True)[:200]

if len(draws) < 5:
    raise Exception(
        f"Μη επαρκή δεδομένα Kinolyno: {len(draws)} κληρώσεις"
    )

os.makedirs("data", exist_ok=True)

output = {
    "source": URL,
    "updatedAt": datetime.now(timezone.utc).isoformat(),
    "total": len(draws),
    "draws": draws
}

with open("data/draws.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Επιτυχία: {len(draws)} κληρώσεις από Kinolyno")
print("Νεότερη κλήρωση:", draws[0]["drawId"])
