from flask import Flask, render_template, request, jsonify, session, redirect
import json
import os
from dotenv import load_dotenv
from openai import OpenAI

# ---------- INIT ----------
app = Flask(__name__)
app.secret_key = "secret123"

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
print("🔑 API KEY LOADED:", api_key)

client = OpenAI(api_key=api_key)

CHAT_FILE = "chats.json"

# ---------- UTIL ----------
def load_chats():
    if not os.path.exists(CHAT_FILE):
        return {}
    with open(CHAT_FILE, "r") as f:
        return json.load(f)

def save_chats(data):
    with open(CHAT_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ---------- AUTH ----------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username and password:
            session["user"] = username
            return redirect("/chat")

    return render_template("index.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------- CHAT PAGE ----------
@app.route("/chat")
def chat_page():
    if "user" not in session:
        return redirect("/")
    return render_template("chat.html", user=session["user"])

# ---------- API: GET CHATS ----------
@app.route("/api/chats", methods=["GET"])
def get_chats():
    data = load_chats()
    user = session.get("user")

    if not user:
        return jsonify({})

    return jsonify(data.get(user, {}))

# ---------- API: CREATE CHAT ----------
@app.route("/api/chats", methods=["POST"])
def create_chat():
    data = load_chats()
    user = session["user"]

    if user not in data:
        data[user] = {}

    chat_id = f"chat_{len(data[user]) + 1}"
    data[user][chat_id] = []

    save_chats(data)

    return jsonify({"chat_id": chat_id})

# ---------- API: SEND MESSAGE ----------
@app.route("/api/message", methods=["POST"])
def add_message():
    print("➡️ API HIT")

    req = request.json
    print("➡️ REQUEST:", req)

    if "user" not in session:
        return jsonify({"response": "Unauthorized"}), 401

    user = session["user"]
    chat_id = req.get("chat_id")
    message = req.get("message")

    print("➡️ MESSAGE:", message)

    if not message:
        return jsonify({"response": "Empty message"}), 400

    data = load_chats()

    # Ensure user exists
    if user not in data:
        data[user] = {}

    # Auto-create chat if missing
    if not chat_id or chat_id not in data[user]:
        chat_id = f"chat_{len(data[user]) + 1}"
        data[user][chat_id] = []

    # Save user message
    data[user][chat_id].append({
        "role": "user",
        "content": message
    })

    try:
        print("🚀 CALLING OPENAI...")

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a legal assistant. Answer clearly and helpfully."},
                {"role": "user", "content": message}
            ]
        )

        ai_text = response.choices[0].message.content

        print("✅ OPENAI SUCCESS")

    except Exception as e:
        print("🔥 OPENAI ERROR:", e)
        ai_text = "⚠️ AI not responding. Check API key / model."

    # Save AI response
    data[user][chat_id].append({
        "role": "assistant",
        "content": ai_text
    })

    save_chats(data)

    return jsonify({
        "response": ai_text,
        "chat_id": chat_id
    })

# ---------- DELETE CHAT ----------
@app.route("/api/delete/<chat_id>", methods=["DELETE"])
def delete_chat(chat_id):
    data = load_chats()
    user = session["user"]

    if chat_id in data.get(user, {}):
        del data[user][chat_id]
        save_chats(data)

    return jsonify({"status": "deleted"})

# ---------- TEST ROUTE ----------
@app.route("/test-ai")
def test_ai():
    try:
        res = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Hello"}]
        )
        return res.choices[0].message.content
    except Exception as e:
        return f"ERROR: {str(e)}"

# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)
