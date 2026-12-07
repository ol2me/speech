"""Optional source-mode native window; the existing browser launcher is unchanged."""
import os
import socket
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def main():
    import webview
    import uvicorn
    os.environ["SPEECH_ENABLE_PIPER"] = "1"
    from app import app
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("127.0.0.1", 8000))
            sock.listen(128)
        except OSError:
            raise SystemExit("Port 8000 is busy. Close the existing Speech server first.")
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if not thread.is_alive():
                    raise RuntimeError("Speech server exited")
                try:
                    with urllib.request.urlopen("http://127.0.0.1:8000/api/health", timeout=0.3) as response:
                        if response.status == 200 and server.started:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Speech server did not start")
            webview.create_window("Speech", "http://127.0.0.1:8000", width=1360, height=850, min_size=(640, 480))
            webview.start(gui="edgechromium" if os.name == "nt" else None, private_mode=False, storage_path=str(Path.home() / ".speech" / "desktop-webview"))
        finally:
            server.should_exit = True
            thread.join(timeout=5)
if __name__ == "__main__":
    main()
