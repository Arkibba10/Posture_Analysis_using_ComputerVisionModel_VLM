"""One-click launcher for the FORMA review service.

Double-click ``start.cmd`` (Windows) or run ``python start.py`` from this
package root. It starts the FastAPI service in replay mode, waits until it is
healthy, then opens the browser. Nothing is analysed in replay mode: uploads
are deleted and a recorded session is returned.

Phone mode (``start-phone.cmd``) serves HTTPS on the local network so the
iPhone camera works. The first run creates a small local CA under ``certs/``;
install that CA on the phone once and enable full trust (see START_HERE.txt).

Environment:
  FORMA_HOST         bind address (default 127.0.0.1; 0.0.0.0 for phone)
  FORMA_PORT         port to bind (default 8000)
  FORMA_HTTPS        "1" to serve HTTPS (start-phone.cmd sets this)
  FORMA_CERT_DIR     where generated certificates live (default ./certs)
  FORMA_NO_BROWSER   set to 1 to skip opening the browser
  AGON_MODE          "replay" (default) or "real"
"""

from __future__ import annotations

import os
import socket
import ssl
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "webapp" / "backend"
if not (BACKEND / "app" / "main.py").is_file():
    sys.stderr.write(
        "Could not find webapp/backend/app/main.py next to this launcher.\n"
        "Run start.py from the package root (the folder that contains webapp/).\n"
    )
    raise SystemExit(1)

sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)
os.environ.setdefault("AGON_MODE", "replay")

try:
    import uvicorn  # noqa: E402
    from app.main import app  # noqa: E402
except ModuleNotFoundError as exc:  # pragma: no cover - friendly message
    sys.stderr.write(
        f"Missing dependency: {exc.name}.\n"
        "Install the backend requirements first:\n"
        "  python -m pip install -r webapp/backend/requirements.txt\n"
    )
    raise SystemExit(1)

HOST = os.environ.get("FORMA_HOST", "127.0.0.1").strip() or "127.0.0.1"
PORT = int(os.environ.get("FORMA_PORT", "8000"))
HTTPS = os.environ.get("FORMA_HTTPS", "").strip().lower() in {"1", "true", "yes", "on"}
NETWORK_MODE = HOST in {"0.0.0.0", "::", "*"}
SCHEME = "https" if HTTPS else "http"
LOCAL_URL = f"{SCHEME}://127.0.0.1:{PORT}/"

CERT_DIR = Path(os.environ.get("FORMA_CERT_DIR", str(ROOT / "certs")))
CERT_PATH = CERT_DIR / "forma-cert.pem"
KEY_PATH = CERT_DIR / "forma-key.pem"
CA_PATH = CERT_DIR / "forma-ca.pem"

if HTTPS:
    try:
        from make_cert import ensure_certs
    except ModuleNotFoundError as exc:  # pragma: no cover - friendly message
        sys.stderr.write(
            f"Missing dependency: {exc.name}.\n"
            "HTTPS phone mode needs the 'cryptography' package:\n"
            "  python -m pip install cryptography\n"
        )
        raise SystemExit(1)
    ensure_certs(CERT_DIR)


def _lan_addresses() -> list[str]:
    addresses: list[str] = []
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.settimeout(0.3)
        probe.connect(("8.8.8.8", 80))
        addresses.append(probe.getsockname()[0])
        probe.close()
    except OSError:
        pass
    try:
        for address in socket.gethostbyname_ex(socket.gethostname())[2]:
            if not address.startswith("127.") and address not in addresses:
                addresses.append(address)
    except OSError:
        pass
    return addresses


def _open_when_ready() -> None:
    if os.environ.get("FORMA_NO_BROWSER") == "1":
        return
    context = ssl._create_unverified_context() if HTTPS else None
    for _ in range(120):
        try:
            with urllib.request.urlopen(LOCAL_URL + "api/health", timeout=1, context=context) as response:
                if response.status == 200:
                    webbrowser.open(LOCAL_URL)
                    return
        except Exception:
            time.sleep(0.5)


def _print_banner() -> None:
    print(f"FORMA review service -> {LOCAL_URL}")
    print(f"Mode: {os.environ.get('AGON_MODE', 'replay')}")
    if NETWORK_MODE:
        print("")
        print(f"Phone mode: serving {SCHEME.upper()} on your local network.")
        for address in _lan_addresses():
            print(f"  On your phone (same Wi-Fi): {SCHEME}://{address}:{PORT}/")
        if HTTPS:
            print("")
            print("iPhone camera (one-time setup):")
            print("  1. On the iPhone open the address above and accept the certificate warning.")
            print(f"  2. Open  {SCHEME}://<pc-ip>:{PORT}/local-ca.crt  and install the profile.")
            print("  3. Settings > General > About > Certificate Trust Settings > enable full trust.")
            print("  4. Reload the app and allow the camera.")
        print("")
        print("If the phone cannot connect:")
        print("  - Phone and PC must be on the same Wi-Fi/network.")
        print("  - Allow Python through Windows Firewall when prompted, or run")
        print("    this once in an Administrator prompt:")
        print(
            "      netsh advfirewall firewall add rule name=\"FORMA "
            f"{PORT}\" dir=in action=allow protocol=TCP localport={PORT}"
        )
        print("")
    print("Keep this window open. Press Ctrl+C to stop.")


def main() -> None:
    _print_banner()
    threading.Thread(target=_open_when_ready, daemon=True).start()
    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
        log_level="info",
        ssl_certfile=str(CERT_PATH) if HTTPS else None,
        ssl_keyfile=str(KEY_PATH) if HTTPS else None,
    )


if __name__ == "__main__":
    main()
