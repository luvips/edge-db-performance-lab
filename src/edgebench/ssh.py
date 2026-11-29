"""Comandos `ssh` del sistema (sin dependencias ni credenciales; la autenticación la gestiona ssh, R-026).
No se debilita la verificación de la huella del host."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass

_OPTS = ["-o", "ServerAliveInterval=15"]


@dataclass(frozen=True)
class Target:
    host: str
    user: str = "edgelab"
    port: int = 22

    @property
    def dest(self) -> str:
        return f"{self.user}@{self.host}"


def ssh_cmd(t: Target, remote: str, *, tty: bool = False) -> list[str]:
    return ["ssh", *(["-t"] if tty else []), *_OPTS, "-p", str(t.port), t.dest, remote]


def normalize_script(data: bytes) -> bytes:
    """Un checkout en Windows puede traer CRLF, que bash interpretaría como parte de cada comando."""
    return data.replace(b"\r\n", b"\n")


def run_command(t: Target, remote: str, *, timeout: float | None = None) -> tuple[int, str]:
    cp = subprocess.run(ssh_cmd(t, remote), stdout=subprocess.PIPE, timeout=timeout)
    return cp.returncode, cp.stdout.decode("utf-8", errors="replace")
