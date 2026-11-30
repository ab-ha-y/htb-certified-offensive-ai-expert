"""Upload files to the lab VM's Jupyter and run one shell command there.

Used from the Pwnbox, which has no scikit-learn, to run train_and_upload.py on
the Playground VM, which does. Jupyter on the VM needs no password, but it
does check an XSRF token, so this fetches the token first.

Needs a small virtualenv on the Pwnbox:
    python3 -m venv ~/v && ~/v/bin/pip install websocket-client requests

Usage:
    ~/v/bin/python run_on_target.py '<shell command>' <seconds to watch> [files to upload ...]

Example:
    ~/v/bin/python run_on_target.py 'cd /ai; /home/jupyter/miniconda3/envs/ai/bin/python train_and_upload.py 2>&1 | tail -20' 90 train_and_upload.py SMSSpamCollection

Uploaded files land in Jupyter's root directory on the VM, which is /ai.
Only use this against your own lab target.
"""

import base64
import json
import sys
import time

import requests
import websocket

HOST = "10.129.205.188:8888"  # the spawned target's IP changes every time; edit this
BASE = "http://" + HOST

command, watch_seconds, files = sys.argv[1], float(sys.argv[2]), sys.argv[3:]

session = requests.Session()
session.get(BASE + "/tree")  # sets the _xsrf cookie
xsrf = session.cookies.get("_xsrf", "")
headers = {"X-XSRFToken": xsrf}

# Upload each file through Jupyter's contents API (base64 so any file type works).
for path in files:
    body = {
        "type": "file",
        "format": "base64",
        "content": base64.b64encode(open(path, "rb").read()).decode(),
    }
    session.put(BASE + "/api/contents/" + path.split("/")[-1], headers=headers, json=body).raise_for_status()

# Open a Jupyter terminal and send the command to it over its websocket.
terminal = session.post(BASE + "/api/terminals", headers=headers).json()["name"]
cookies = "; ".join(k + "=" + v for k, v in session.cookies.items())
ws = websocket.create_connection(
    "ws://" + HOST + "/terminals/websocket/" + terminal, timeout=5, cookie=cookies
)
ws.send(json.dumps(["stdin", command + "\n"]))

# Print whatever the terminal sends back until the time is up.
start = time.time()
while time.time() - start < watch_seconds:
    try:
        message = json.loads(ws.recv())
    except Exception:
        continue
    if message[0] == "stdout":
        print(message[1], end="", flush=True)
