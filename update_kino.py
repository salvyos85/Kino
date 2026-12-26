import json
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

BASE = "https://api.opap.gr/draws/v3.0/1100/"
FILE = "draws.json"
LIMIT = 300

def get_json(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

# Βρίσκουμε την τελευταία ολοκληρωμένη κλήρωση
latest_data = get_json(BASE + "last-result-and-active?status=results")
latest = latest_data.get("last", latest_data)
last_id = int(latest.get("drawId") or latest.get("id"))

# Διαβάζουμε τις ήδη αποθηκευμένες κληρώσεις
old_draws = []
if os.path.exists(FILE):
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            old_draws = json.load(f).get("draws", [])
    except Exception:
        old_draws = []

old_by_id = {
    int(d["drawId"]): d
    for d in old_draws
    if d.get("drawId") is not None
}

# Κατεβάζουμε μόνο τις νέες κληρώσεις.
# Στην πρώτη εκτέλεση κατεβάζει 300.
ids = []
for draw_id in range(last_id, max(0, last_id - LIMIT), -1):
    if draw_id in old_by_id:
        break
    ids.append(draw_id)

new_draws = []

def fetch_draw(draw_id):
    try:
        data = get_json(BASE + str(draw_id))
        if data and data.get("winningNumbers", {}).get("list"):
            return data
    except Exception as e:
        print(f"Κλήρωση {draw_id}: {e}")
    return None

with ThreadPoolExecutor(max_workers=10) as pool:
    futures = [pool.submit(fetch_draw, i) for i in ids]
    for future in as_completed(futures):
        result = future.result()
        if result:
            new_draws.append(result)

all_draws = list(old_by_id.values()) + new_draws

# Κρατάμε τις 300 πιο πρόσφατες
all_draws.sort(key=lambda d: int(d["drawId"]), reverse=True)
all_draws = all_draws[:LIMIT]

output = {
    "updatedAt": datetime.now(timezone.utc).isoformat(),
    "count": len(all_draws),
    "draws": all_draws
}

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False)

print(f"Αποθηκεύτηκαν {len(all_draws)} κληρώσεις.")
