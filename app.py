from flask import Flask, request, jsonify, send_from_directory
from search import find_path as search_find_path
import db

app = Flask(__name__, static_folder="static")

db.init_db()


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/find-path", methods=["POST"])
def find_path():
    data = request.get_json(silent=True)
    if not data or "start" not in data or "end" not in data:
        return jsonify({"error": "Missing 'start' and/or 'end' fields"}), 400

    try:
        result = search_find_path(data["start"], data["end"])
        return jsonify(result)
    except RuntimeError:
        return jsonify({"success": False, "reason": "API error"})
    except Exception:
        return jsonify({"success": False, "reason": "API error"})


if __name__ == "__main__":
    app.run(debug=True)
