import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


class FastAPIServer:
    def __init__(self, host: str = "127.0.0.1", port: int = 8000, readiness_timeout: float = 30.0):
        self.host = host
        self.port = port
        self.readiness_timeout = readiness_timeout
        self.proc: subprocess.Popen | None = None
        self.adopted = False

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def _port_in_use(self) -> bool:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.5)
            return sock.connect_ex((self.host, self.port)) == 0

    def _probe(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/operations", timeout=10) as resp:
                return resp.status == 200
        except (urllib.error.URLError, TimeoutError, ConnectionResetError):
            return False

    def _wait_ready(self) -> None:
        deadline = time.monotonic() + self.readiness_timeout
        while time.monotonic() < deadline:
            if self._probe():
                return
            time.sleep(0.5)
        raise RuntimeError(f"FastAPI server at {self.base_url} did not become ready within {self.readiness_timeout}s")

    def __enter__(self) -> "FastAPIServer":
        if self._port_in_use():
            print(f"[server] detected existing process on {self.host}:{self.port}, adopting it", file=sys.stderr)
            self.adopted = True
            return self

        app_dir = Path(__file__).resolve().parent.parent / "fastapi"
        print(f"[server] starting uvicorn main:app on {self.host}:{self.port}", file=sys.stderr)
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host", self.host, "--port", str(self.port)],
            cwd=app_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            self._wait_ready()
        except Exception:
            self._stop()
            raise
        print("[server] ready", file=sys.stderr)
        return self

    def _stop(self) -> None:
        if self.proc is None:
            return
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=5)
        self.proc = None

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.adopted:
            return
        print("[server] stopping uvicorn", file=sys.stderr)
        self._stop()
