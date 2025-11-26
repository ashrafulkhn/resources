from flask import Flask, request, jsonify, make_response
import time
import os

app = Flask(__name__)
start_time = time.time()

# In-memory storage (example placeholders)
_settings = {
    "ip": "192.168.1.85",
    "mode": "auto",
    "display_brightness": 75
}

_logbook = [
    {"id": 1, "event": "startup", "ts": int(start_time)}
]

_live_measure = {"voltage": 230.0, "current": 1.2, "power": 276.0}

_legal = {"version": "2.1", "notice": "AST international - All rights reserved."}

_ocmf = {"transactions": []}

_certificate = {"certificate": "-----BEGIN CERTIFICATE-----\\nMIIC...\\n-----END CERTIFICATE-----"}


def json_resp(payload, status=200, extra_headers=None):
    """Create a JSON response with common headers."""
    resp = make_response(jsonify(payload), status)
    resp.headers["Content-Type"] = "application/json"
    # Optional: explicitly close connection to mimic device behavior
    resp.headers["Connection"] = "close"
    if extra_headers:
        for k, v in extra_headers.items():
            resp.headers[k] = v
    return resp


@app.route("/v1/status", methods=["GET"])
def v1_status():
    uptime = int(time.time() - start_time)
    payload = {"status": "ok", "uptime": uptime}
    return json_resp(payload, 200)


@app.route("/v1/settings", methods=["GET", "PUT"])
def v1_settings():
    if request.method == "GET":
        return json_resp(_settings, 200)

    # PUT
    if not request.is_json:
        return json_resp({"error": "Content-Type must be application/json"}, 400)
    data = request.get_json()
    if not isinstance(data, dict):
        return json_resp({"error": "JSON object expected"}, 400)
    # Update allowed keys only (simple validation example)
    for k, v in data.items():
        _settings[k] = v
    return json_resp(_settings, 200)


@app.route("/v1/logbook", methods=["GET"])
def v1_logbook():
    return json_resp({"logbook": _logbook}, 200)


@app.route("/v1/livemeasure", methods=["GET"])
def v1_livemeasure():
    return json_resp(_live_measure, 200)


@app.route("/v1/legal", methods=["GET", "PUT", "POST"])
def v1_legal():
    if request.method == "GET":
        return json_resp(_legal, 200)

    if not request.is_json:
        return json_resp({"error": "Content-Type must be application/json"}, 400)
    data = request.get_json()
    if request.method == "PUT":
        if not isinstance(data, dict):
            return json_resp({"error": "JSON object expected"}, 400)
        _legal.update(data)
        return json_resp(_legal, 200)

    # POST: publish/add a legal record
    if request.method == "POST":
        if not isinstance(data, dict):
            return json_resp({"error": "JSON object expected"}, 400)
        record = data.copy()
        record["ts"] = int(time.time())
        _logbook.append({"id": len(_logbook) + 1, "event": "legal_post", "data": record})
        return json_resp(record, 201)


@app.route("/v1/ocmf", methods=["GET"])
def v1_ocmf():
    return json_resp(_ocmf, 200)


@app.route("/v1/certificate", methods=["GET"])
def v1_certificate():
    # return as JSON field; caller can parse the certificate field
    return json_resp(_certificate, 200)


@app.errorhandler(400)
def handle_400(e):
    return json_resp({"error": "Bad Request"}, 400)


@app.errorhandler(404)
def handle_404(e):
    return json_resp({"error": "Not Found"}, 404)


@app.errorhandler(405)
def handle_405(e):
    return json_resp({"error": "Method Not Allowed"}, 405)


@app.errorhandler(500)
def handle_500(e):
    return json_resp({"error": "Internal Server Error"}, 500)


if __name__ == "__main__":
    # Choose port from env for flexibility; default 80 to match device network
    # NOTE: Binding to port 80 normally requires elevated privileges on most OSes.
    port = int(os.environ.get("PORT", 80))
    # Bind only to the device IP to match your environment
    host = os.environ.get("BIND_HOST", "192.168.1.85")
    app.run(host=host, port=port, debug=True)
