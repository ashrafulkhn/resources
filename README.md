# Flask HTTP handler for DC Meter Display Unit (example)

This repository contains a minimal Flask implementation of the REST interface described in `prompt.txt` (endpoints like `/v1/status`, `/v1/settings`, `/v1/logbook`, etc.). It's intended for development and testing only.

**Run (development)**

PowerShell (recommended for this workspace):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# run on default port 5000
python app.py
```

Or to run on port 80 (requires elevated privileges / run PowerShell as Administrator). The server binds by default to `192.168.1.85` (you can override the bind host with the `BIND_HOST` environment variable):

```powershell
# Start an elevated (Administrator) PowerShell, then:
$env:PORT = 80; python app.py
```

To bind to a different host (for example `0.0.0.0`) set `BIND_HOST` before starting:

```powershell
$env:BIND_HOST = '0.0.0.0'; python app.py
```

If you prefer to run without elevation during development, use a non-privileged port (for example `5000`):

```powershell
python app.py
```

**Example requests**

GET status:

```bash
curl -i http://localhost:5000/v1/status
```

GET settings:

```bash
curl -i http://localhost:5000/v1/settings
```

PUT settings (JSON):

```bash
curl -i -X PUT http://localhost:5000/v1/settings \
  -H "Content-Type: application/json" \
  -d '{"display_brightness":50}'
```

POST legal (create record):

```bash
curl -i -X POST http://localhost:5000/v1/legal \
  -H "Content-Type: application/json" \
  -d '{"note":"New legal notice"}'
```

**Notes**

- This implementation stores state in memory for simplicity; persistence is not included.
- Responses are JSON with `Content-Type: application/json` and include a `Connection: close` header to match the device behaviour described in the spec.
- Adjust validation and data models to match the real device schema when integrating.# Resources
Here, we will store all files and projects that we are trying out during the learning phase. Create a branch in your name and create a dedicated directory for each type of learning.

Example:
Type_casting:
    typecasting_test1.cpp
    typecasting_test2.cpp

    etc.
