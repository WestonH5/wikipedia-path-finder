from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__, static_folder="static")


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/find-path", methods=["POST"])
def find_path():
    data = request.get_json(silent=True)
    if not data or "start" not in data or "end" not in data:
        return jsonify({"error": "Missing 'start' and/or 'end' fields"}), 400

    # Stub response for Phase 1
    return jsonify({
        "success": True,
        "path": [data["start"], data["end"]],
        "explored_nodes": 0
    })


if __name__ == "__main__":
    app.run(debug=True)
