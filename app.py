from flask import Flask, render_template, request, redirect, url_for, jsonify
import json
import os
from datetime import datetime

app = Flask(__name__)

DATA_FILE = "data.json"

DEFAULT_DATA = {'streams': [{'id': 1, 'title': 'Football Live: Final Minutes', 'sport': 'Football', 'event_type': 'Goal', 'duration': 120, 'real_events': [27, 84, 106], 'cover': 'https://images.unsplash.com/photo-1574629810360-7efbbe195018?q=80&w=1200&auto=format&fit=crop'}, {'id': 2, 'title': 'CS2 Match: Best Frag Wins', 'sport': 'Esports', 'event_type': 'Kill / Shot', 'duration': 90, 'real_events': [13, 39, 72], 'cover': 'https://images.unsplash.com/photo-1542751371-adc38448a05e?q=80&w=1200&auto=format&fit=crop'}, {'id': 3, 'title': 'MMA Night: Big Strike Moments', 'sport': 'MMA', 'event_type': 'Strike / Knockdown', 'duration': 100, 'real_events': [21, 58, 88], 'cover': 'https://images.unsplash.com/photo-1549719386-74dfcbf7dbed?q=80&w=1200&auto=format&fit=crop'}], 'predictions': [], 'leaderboard': {}}

def load_data():
    if not os.path.exists(DATA_FILE):
        save_data(DEFAULT_DATA)
        return DEFAULT_DATA
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def calculate_points(guess, real_events):
    closest = min(real_events, key=lambda x: abs(x - guess))
    diff = abs(closest - guess)
    if diff == 0:
        return 100
    if diff <= 2:
        return 70
    if diff <= 5:
        return 40
    if diff <= 10:
        return 15
    return 0

@app.route("/")
def home():
    data = load_data()
    leaderboard = sorted(data["leaderboard"].items(), key=lambda item: item[1], reverse=True)
    return render_template("index.html", streams=data["streams"], leaderboard=leaderboard)

@app.route("/stream/<int:stream_id>")
def stream_page(stream_id):
    data = load_data()
    stream = next((s for s in data["streams"] if s["id"] == stream_id), None)
    if not stream:
        return "Stream not found", 404
    return render_template("stream.html", stream=stream)

@app.route("/submit", methods=["POST"])
def submit_prediction():
    data = load_data()
    username = request.form.get("username", "").strip()
    stream_id = int(request.form.get("stream_id", "0"))
    guess = request.form.get("guess", "").strip()
    if not username or not guess:
        return redirect(url_for("home"))
    try:
        guess = int(guess)
    except ValueError:
        return redirect(url_for("home"))
    stream = next((s for s in data["streams"] if s["id"] == stream_id), None)
    if not stream:
        return redirect(url_for("home"))
    points = calculate_points(guess, stream["real_events"])
    data["predictions"].append({
        "username": username,
        "stream_id": stream_id,
        "stream_title": stream["title"],
        "guess": guess,
        "points": points,
        "created_at": datetime.utcnow().isoformat() + "Z"
    })
    if username not in data["leaderboard"]:
        data["leaderboard"][username] = 0
    data["leaderboard"][username] += points
    save_data(data)
    return redirect(url_for("result_page", username=username, stream_id=stream_id, guess=guess, points=points))

@app.route("/result")
def result_page():
    username = request.args.get("username", "")
    stream_id = int(request.args.get("stream_id", "0"))
    guess = int(request.args.get("guess", "0"))
    points = int(request.args.get("points", "0"))
    data = load_data()
    stream = next((s for s in data["streams"] if s["id"] == stream_id), None)
    if not stream:
        return redirect(url_for("home"))
    closest = min(stream["real_events"], key=lambda x: abs(x - guess))
    return render_template("result.html", username=username, stream=stream, guess=guess, closest=closest, points=points)

@app.route("/api/leaderboard")
def api_leaderboard():
    data = load_data()
    leaderboard = sorted(data["leaderboard"].items(), key=lambda item: item[1], reverse=True)
    return jsonify(leaderboard)

@app.route("/admin/reset", methods=["POST"])
def reset_data():
    save_data(DEFAULT_DATA)
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=False)
