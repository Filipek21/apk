from flask import Flask, jsonify, request
import requests
import threading
import time
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # <--- 2. DODAJ TO (odblokowuje dostęp dla aplikacji mobilnej)

API_URL = "https://ministranci.replit.dev/api"
USER_SETTINGS = {
    "notify_new_schedule": True,
    "notify_points_change": True,
    "notify_equal_or_above": True,
    "selected_season": None,
    "target_points": 0
}

last_data = {
    "schedule": None,
    "points": None
}

def get_data(endpoint):
    r = requests.get(f"{API_URL}/{endpoint}")
    if r.status_code == 200:
        return r.json()
    return None

@app.route("/settings/update", methods=["POST"])
def update_settings():
    data = request.json
    for key in USER_SETTINGS:
        if key in data:
            USER_SETTINGS[key] = data[key]
    return jsonify({"status": "ok", "settings": USER_SETTINGS})

@app.route("/data/all")
def get_all():
    return jsonify({
        "schedule": get_data("schedule"),
        "points": get_data("points"),
        "settings": USER_SETTINGS
    })

def send_push(title, body):
    print(f"[PUSH] {title}: {body}")  # W apk WebView zastąpisz to natywnymi powiadomieniami

def monitor():
    global last_data

    while True:
        time.sleep(10)

        # --- PLAN SŁUŻBY ----
        if USER_SETTINGS["notify_new_schedule"]:
            schedule = get_data("schedule")
            if schedule and schedule != last_data["schedule"]:
                send_push(
                    "📅 Nowy plan służby!",
                    "Pojawiła się aktualizacja planu służby ministrantów."
                )
                last_data["schedule"] = schedule

        # --- PUNKTY ----
        points = get_data("points")
        if points:
            if USER_SETTINGS["notify_points_change"]:
                if last_data["points"] is not None and points != last_data["points"]:
                    send_push(
                        "⭐ Zmiana punktów!",
                        "Tabela punktów została zaktualizowana!"
                    )
            last_data["points"] = points

            # --- PRZEKROCZENIE LUB WYRÓWNANIE PUNKTÓW ----
            if USER_SETTINGS["notify_equal_or_above"]:
                target = USER_SETTINGS["target_points"]
                season = USER_SETTINGS["selected_season"]
                if season in points:
                    for person in points[season]:
                        if person["points"] >= target:
                            send_push(
                                "🏆 Cel punktowy osiągnięty!",
                                f"{person['name']} zdobył {person['points']} pkt (cel: {target})."
                            )

threading.Thread(target=monitor, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
