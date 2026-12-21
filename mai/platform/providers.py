"""Optional local inference. Fixed loopback destination, no automatic fallback."""

import json
import os
from urllib.request import Request, urlopen

from voice.responses import PERSONALITY


def local_answer(query):
    messages = [{"role": "user", "content": query}] if isinstance(query, str) else query
    payload = {
        "model": os.environ["MAI_LOCAL_MODEL"],
        "stream": False,
        "messages": [{"role": "system", "content": PERSONALITY}, *messages],
    }
    req = Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=45) as response:
        return json.load(response)["message"]["content"]
