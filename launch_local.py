"""Open the local UI only after this instance has bound its loopback socket."""
import socket
import threading
import time
import urllib.request
import webbrowser
import uvicorn

URL = "http://127.0.0.1:8000"

def open_when_ready(done):
    for _ in range(100):
        if done.is_set():
            return
        try:
            with urllib.request.urlopen(URL + "/api/health", timeout=0.5) as response:
                if response.status == 200:
                    webbrowser.open(URL)
                    return
        except OSError:
            time.sleep(0.2)

def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("127.0.0.1", 8000))
            sock.listen(128)
        except OSError:
            print("Port 8000 is busy. Close the previous Speech window and retry.")
            return 1
        done = threading.Event()
        threading.Thread(target=open_when_ready, args=(done,), daemon=True).start()
        try:
            print("Speech:", URL, "| Ctrl+C to stop.")
            uvicorn.Server(uvicorn.Config("app:app", host="127.0.0.1", port=8000)).run(sockets=[sock])
        finally:
            done.set()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
