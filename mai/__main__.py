"""Start the local service with a fresh pairing key on every launch."""

import secrets
import tomllib
from pathlib import Path

from waitress import serve

from .server import create_app


def main():
    path = Path.home() / ".mai" / "settings.toml"
    settings = (
        tomllib.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    )
    key = secrets.token_urlsafe(24)
    app = create_app(settings, key)
    print("Mai · http://127.0.0.1:8765")
    print("Private pairing key:", key, flush=True)
    serve(app, host="127.0.0.1", port=8765, max_request_body_size=2000000)


if __name__ == "__main__":
    main()
