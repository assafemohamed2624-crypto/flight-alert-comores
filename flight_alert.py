“””
✈️ Flight Price Alert — Vols vers les Comores
Vérifie les prix toutes les 6h et envoie un email si le prix est sous 800€ A/R.
Compatible GitHub Actions (lit les secrets depuis les variables d’environnement).
“””

import smtplib
import requests
import logging
import time
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# ─────────────────────────────────────────────

# ⚙️  CONFIGURATION

# Les valeurs sensibles sont lues depuis les

# variables d’environnement (GitHub Secrets).

# ─────────────────────────────────────────────

CONFIG = {
“origins”:     [“CDG”, “ORY”, “LYS”, “MRS”, “NCE”, “TLS”, “BOD”, “NTE”, “RUN”],
“destination”: “HAH”,  # Moroni, Comores
“date_from”:   “2025-06-01”,
“date_to”:     “2025-12-31”,
“nights_min”:  7,
“nights_max”:  30,
“max_price_eur”: 800,
“adults”:      1,

```
# Lus depuis les secrets GitHub (ou modifiables directement ici pour test local)
"kiwi_api_key":   os.environ.get("KIWI_API_KEY",   "TON_API_KEY_KIWI"),
"smtp_server":    "smtp.gmail.com",
"smtp_port":      587,
"email_sender":   os.environ.get("EMAIL_SENDER",   "ton.email@gmail.com"),
"email_password": os.environ.get("EMAIL_PASSWORD", "TON_APP_PASSWORD_GMAIL"),
"email_receiver": os.environ.get("EMAIL_RECEIVER", "ton.email@gmail.com"),

"check_interval_hours": 6,
```

}

# ─────────────────────────────────────────────

logging.basicConfig(
level=logging.INFO,
format=”%(asctime)s [%(levelname)s] %(message)s”,
handlers=[logging.StreamHandler()]
)
log = logging.getLogger(**name**)

CITY_NAMES = {
“CDG”: “Paris CDG”, “ORY”: “Paris Orly”, “LYS”: “Lyon”,
“MRS”: “Marseille”, “NCE”: “Nice”,        “TLS”: “Toulouse”,
“BOD”: “Bordeaux”,  “NTE”: “Nantes”,      “RUN”: “La Réunion”,
“HAH”: “Moroni (Comores)”
}

def search_flights(origin: str) -> list[dict]:
headers = {“apikey”: CONFIG[“kiwi_api_key”]}
params = {
“fly_from”:           origin,
“fly_to”:             CONFIG[“destination”],
“date_from”:          CONFIG[“date_from”],
“date_to”:            CONFIG[“date_to”],
“nights_in_dst_from”: CONFIG[“nights_min”],
“nights_in_dst_to”:   CONFIG[“nights_max”],
“adults”:             CONFIG[“adults”],
“curr”:               “EUR”,
“sort”:               “price”,
“limit”:              3,
“price_to”:           CONFIG[“max_price_eur”],
“ret_from_diff_city”: “false”,
}
try:
resp = requests.get(
“https://tequila-api.kiwi.com/v2/search”,
headers=headers, params=params, timeout=15
)
resp.raise_for_status()
return resp.json().get(“data”, [])
except requests.RequestException as e:
log.error(f”Erreur API {origin}→HAH : {e}”)
return []

def format_flight_html(flight: dict) -> str:
price    = flight.get(“price”, “N/A”)
city_fr  = CITY_NAMES.get(flight.get(“cityCodeFrom”, “”), flight.get(“cityFrom”, “?”))
dep_ts   = flight.get(“dTimeUTC”, 0)
arr_ts   = flight.get(“aTimeUTC”, 0)
dep_date = datetime.utcfromtimestamp(dep_ts).strftime(”%d/%m/%Y”) if dep_ts else “?”
arr_date = datetime.utcfromtimestamp(arr_ts).strftime(”%d/%m/%Y”) if arr_ts else “?”
link     = flight.get(“deep_link”, “#”)
airlines = “, “.join({s.get(“airline”, “”) for s in flight.get(“route”, [])})
stops    = len(flight.get(“route”, [])) - 1
stop_lbl = “Direct” if stops == 0 else f”{stops} escale(s)”

```
return f"""
<tr>
  <td style="padding:12px 10px; border-bottom:1px solid #eee;">
    <strong>✈️ {city_fr} → Moroni</strong><br>
    <small style="color:#888;">{airlines} · {stop_lbl}</small>
  </td>
  <td style="padding:12px 10px; border-bottom:1px solid #eee; color:#555;">
    🛫 {dep_date}<br>🛬 Retour ~{arr_date}
  </td>
  <td style="padding:12px 10px; border-bottom:1px solid #eee; text-align:center;">
    <span style="font-size:1.5em; font-weight:bold; color:#e63946;">€{price}</span><br>
    <small style="color:#aaa;">aller-retour</small>
  </td>
  <td style="padding:12px 10px; border-bottom:1px solid #eee; text-align:center;">
    <a href="{link}" style="background:#1d3557;color:white;padding:8px 16px;
       border-radius:6px;text-decoration:none;font-size:0.9em;">Réserver</a>
  </td>
</tr>
"""
```

def send_alert_email(all_flights: list[dict]) -> None:
rows_html = “”.join(format_flight_html(f) for f in all_flights)
now = datetime.now().strftime(”%d/%m/%Y à %H:%M”)

```
html_body = f"""
<html><body style="font-family:Arial,sans-serif;color:#333;max-width:720px;margin:auto;">
  <div style="background:linear-gradient(135deg,#1d3557,#457b9d);
              color:white;padding:24px;border-radius:10px 10px 0 0;">
    <h2 style="margin:0;font-size:1.4em;">🏝️ Alerte Vols — France → Comores</h2>
    <p style="margin:6px 0 0;opacity:0.85;">
      {len(all_flights)} offre(s) trouvée(s) sous €{CONFIG['max_price_eur']} · {now}
    </p>
  </div>
  <table style="width:100%;border-collapse:collapse;background:white;
                box-shadow:0 2px 8px rgba(0,0,0,0.08);">
    <thead>
      <tr style="background:#f8f8f8;font-size:0.8em;text-transform:uppercase;color:#999;">
        <th style="padding:10px;text-align:left;">Vol</th>
        <th style="padding:10px;text-align:left;">Dates</th>
        <th style="padding:10px;">Prix A/R</th>
        <th style="padding:10px;">Action</th>
      </tr>
    </thead>
    <tbody>{rows_html}</tbody>
  </table>
  <p style="font-size:0.75em;color:#bbb;padding:12px 10px;">
    Script Flight Alert · Scan automatique toutes les 6h via GitHub Actions
  </p>
</body></html>
"""

msg = MIMEMultipart("alternative")
msg["Subject"] = f"🏝️ {len(all_flights)} vol(s) France→Comores sous €{CONFIG['max_price_eur']} !"
msg["From"]    = CONFIG["email_sender"]
msg["To"]      = CONFIG["email_receiver"]
msg.attach(MIMEText(html_body, "html"))

try:
    with smtplib.SMTP(CONFIG["smtp_server"], CONFIG["smtp_port"]) as server:
        server.starttls()
        server.login(CONFIG["email_sender"], CONFIG["email_password"])
        server.sendmail(CONFIG["email_sender"], CONFIG["email_receiver"], msg.as_string())
    log.info(f"✅ Email envoyé — {len(all_flights)} vol(s).")
except Exception as e:
    log.error(f"❌ Erreur envoi email : {e}")
```

def run_check() -> None:
log.info(“🔍 Scan — France → Comores (HAH)…”)
all_deals = []

```
for origin in CONFIG["origins"]:
    city = CITY_NAMES.get(origin, origin)
    log.info(f"   {city} → Moroni...")
    flights = search_flights(origin)
    if flights:
        log.info(f"   ✈️  {len(flights)} offre(s) sous €{CONFIG['max_price_eur']}")
        all_deals.extend(flights)
    else:
        log.info(f"   — Rien sous le seuil.")
    time.sleep(1)

if all_deals:
    all_deals.sort(key=lambda x: x.get("price", 9999))
    send_alert_email(all_deals)
else:
    log.info("💤 Aucune alerte — aucun vol sous €{CONFIG['max_price_eur']} ce cycle.")
```

if **name** == “**main**”:
log.info(“🏝️  Flight Alert — France → Comores”)
run_check()
