#!/usr/bin/env python3
"""
Pure-Python Source RCON client (`scripts/rcon_client.py`) for controlling
headless TF2 (`tf_win64.exe` / `srcds`) servers during automated bot simulations.

Zero external dependencies. Supports single commands and batch execution via CLI.
"""

from __future__ import annotations

import argparse
import socket
import struct
import sys
import time
from typing import List, Optional, Tuple

SERVERDATA_RESPONSE_VALUE = 0
SERVERDATA_EXECCOMMAND = 2
SERVERDATA_AUTH_RESPONSE = 2
SERVERDATA_AUTH = 3


class RconError(RuntimeError):
    """Raised when RCON connection, authentication, or command execution fails."""


class SourceRconClient:
    def __init__(self, host: str = "127.0.0.1", port: int = 27025, password: str = "", timeout: float = 5.0) -> None:
        self.host = host
        self.port = port
        self.password = password
        self.timeout = timeout
        self._sock: Optional[socket.socket] = None
        self._req_id = 1

    def __enter__(self) -> "SourceRconClient":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        self.close()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        try:
            sock.connect((self.host, self.port))
        except OSError as exc:
            sock.close()
            raise RconError(f"Failed to connect to {self.host}:{self.port}: {exc}") from exc
        self._sock = sock
        self._authenticate()

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def _next_id(self) -> int:
        self._req_id += 1
        if self._req_id > 0x7FFFFFF0:
            self._req_id = 2
        return self._req_id

    @staticmethod
    def encode_packet(req_id: int, pkt_type: int, body: str) -> bytes:
        body_bytes = body.encode("utf-8", errors="replace")
        payload = struct.pack("<ii", req_id, pkt_type) + body_bytes + b"\x00\x00"
        return struct.pack("<i", len(payload)) + payload

    def _recv_exact(self, n: int) -> bytes:
        assert self._sock is not None
        chunks = bytearray()
        while len(chunks) < n:
            chunk = self._sock.recv(n - len(chunks))
            if not chunk:
                raise RconError("RCON connection closed by remote host")
            chunks.extend(chunk)
        return bytes(chunks)

    def _read_packet(self) -> Tuple[int, int, str]:
        raw_len = self._recv_exact(4)
        (pkt_len,) = struct.unpack("<i", raw_len)
        if pkt_len < 10 or pkt_len > 65536:
            raise RconError(f"Invalid RCON packet length: {pkt_len}")
        payload = self._recv_exact(pkt_len)
        req_id, pkt_type = struct.unpack("<ii", payload[:8])
        body = payload[8:-2].decode("utf-8", errors="replace")
        return req_id, pkt_type, body

    def _authenticate(self) -> None:
        assert self._sock is not None
        auth_id = self._next_id()
        self._sock.sendall(self.encode_packet(auth_id, SERVERDATA_AUTH, self.password))
        # Source servers may send an empty SERVERDATA_RESPONSE_VALUE before AUTH_RESPONSE
        for _ in range(4):
            resp_id, resp_type, _ = self._read_packet()
            if resp_type == SERVERDATA_AUTH_RESPONSE:
                if resp_id == -1:
                    raise RconError("RCON authentication failed (bad password)")
                if resp_id == auth_id:
                    return
        raise RconError("RCON authentication did not receive AUTH_RESPONSE")

    def command(self, cmd: str, read_timeout: Optional[float] = None) -> str:
        if self._sock is None:
            raise RconError("Not connected")
        cmd_id = self._next_id()
        sentinel_id = self._next_id()
        self._sock.sendall(self.encode_packet(cmd_id, SERVERDATA_EXECCOMMAND, cmd))
        # Empty RESPONSE_VALUE acts as multi-packet terminator on Source engines
        self._sock.sendall(self.encode_packet(sentinel_id, SERVERDATA_RESPONSE_VALUE, ""))

        prev_timeout = self._sock.gettimeout()
        if read_timeout is not None:
            self._sock.settimeout(read_timeout)
        parts: List[str] = []
        try:
            while True:
                try:
                    resp_id, resp_type, body = self._read_packet()
                except socket.timeout:
                    break
                if resp_id == sentinel_id:
                    break
                if resp_id == cmd_id:
                    parts.append(body)
        finally:
            if self._sock is not None:
                self._sock.settimeout(prev_timeout)
        return "".join(parts)


def wait_for_rcon(host: str, port: int, password: str, timeout: float = 60.0, poll_interval: float = 1.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with SourceRconClient(host, port, password, timeout=2.0) as client:
                client.command("echo rcon_ready", read_timeout=1.5)
                return True
        except Exception:
            time.sleep(poll_interval)
    return False


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Source RCON CLI for TF2 bot simulation")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=27025)
    parser.add_argument("--password", required=True)
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--wait", type=float, default=0.0, help="Wait up to N seconds for RCON to come online")
    parser.add_argument("--cmd", action="append", default=[], help="Command to execute (repeatable)")
    parser.add_argument("--delay", type=float, default=0.15, help="Delay in seconds between commands")
    args = parser.parse_args(argv)

    if args.wait > 0:
        ok = wait_for_rcon(args.host, args.port, args.password, timeout=args.wait)
        if not ok:
            print(f"[RCON] Timed out waiting for {args.host}:{args.port}", file=sys.stderr)
            return 2
        if not args.cmd:
            print("[RCON] Ready")
            return 0

    try:
        with SourceRconClient(args.host, args.port, args.password, timeout=args.timeout) as client:
            for idx, cmd in enumerate(args.cmd):
                resp = client.command(cmd, read_timeout=min(args.timeout, 3.0))
                if resp:
                    sys.stdout.write(resp)
                    if not resp.endswith("\n"):
                        sys.stdout.write("\n")
                if idx + 1 < len(args.cmd) and args.delay > 0:
                    time.sleep(args.delay)
    except RconError as exc:
        print(f"[RCON] Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
