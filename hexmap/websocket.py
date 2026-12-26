"""WebSockets (RFC 6455), standard library only. No tkinter here.

The engine talks to each screen over one WebSocket (12.01): the free tunnel chosen for
hosting carries WebSockets but not Server-Sent Events. This module only frames
messages; `server.py` does the handshake's checks (the secret, Host and Origin).

`Client` is the other end, for the tests and for driving Chrome over its DevTools
protocol (12.03): a few lines more than the server needs, and no third-party code.
"""

import base64
import hashlib
import os
import socket
import struct
import threading
from urllib.parse import urlsplit

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
TEXT, BINARY, CLOSE, PING, PONG = 0x1, 0x2, 0x8, 0x9, 0xA
CONTINUATION = 0x0
MAX_MESSAGE = 64 * 1024 * 1024   # a screen's or Chrome's message; a map is far smaller


class Closed(Exception):
    """The other end closed the connection, or it broke."""


def accept_key(key):
    """The Sec-WebSocket-Accept answer to a handshake's Sec-WebSocket-Key."""
    return base64.b64encode(hashlib.sha1((key + GUID).encode("ascii")).digest()).decode("ascii")


def read_frame(read, max_message=MAX_MESSAGE):
    """(fin, opcode, payload) of the next frame, unmasked. `read(n)` gives n bytes."""
    b0, b1 = read(2)
    fin, opcode = bool(b0 & 0x80), b0 & 0x0F
    masked, length = bool(b1 & 0x80), b1 & 0x7F
    if length == 126:
        length = struct.unpack(">H", read(2))[0]
    elif length == 127:
        length = struct.unpack(">Q", read(8))[0]
    if length > max_message:
        raise Closed("message too big")
    mask = read(4) if masked else None
    payload = read(length) if length else b""
    if mask:
        payload = _unmask(payload, mask)
    return fin, opcode, payload


def _unmask(payload, mask):
    # XOR four bytes at a time through an int: fast enough for a map's messages.
    n = len(payload)
    key = int.from_bytes((mask * (n // 4 + 1))[:n], "big")
    return (int.from_bytes(payload, "big") ^ key).to_bytes(n, "big")


def frame(opcode, payload, mask=False):
    """One whole frame. Clients mask what they send; servers don't."""
    head = bytearray([0x80 | opcode])
    n = len(payload)
    bit = 0x80 if mask else 0
    if n < 126:
        head.append(bit | n)
    elif n < 1 << 16:
        head.append(bit | 126)
        head += struct.pack(">H", n)
    else:
        head.append(bit | 127)
        head += struct.pack(">Q", n)
    if mask:
        key = os.urandom(4)
        return bytes(head) + key + _unmask(payload, key)
    return bytes(head) + payload


class Connection:
    """One open WebSocket: whole messages in and out. Sending is safe from any thread;
    receiving belongs to one thread (`receive`)."""

    def __init__(self, sock, client=False, pending=b"", max_message=MAX_MESSAGE):
        self.sock = sock
        self.client = client
        self.max_message = int(max_message)
        # Each message goes out at once: with Nagle's algorithm a message written just
        # after another waits for the first one's acknowledgement, which the other end
        # may hold back for up to 40 ms (a stroke's next hex would show that late).
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except (OSError, AttributeError):
            pass
        self._send_lock = threading.Lock()
        self.closed = False
        self._buf = bytearray(pending)   # bytes read past the handshake

    def _read(self, n):
        buf = self._buf
        while len(buf) < n:
            try:
                got = self.sock.recv(max(65536, n - len(buf)))
            except OSError as exc:
                raise Closed(str(exc)) from exc
            if not got:
                raise Closed("connection closed")
            buf += got
        out = bytes(buf[:n])
        del buf[:n]
        return out

    def send(self, text):
        """Send one text message (a str)."""
        self._send(TEXT, text.encode("utf-8"))

    def _send(self, opcode, payload):
        data = frame(opcode, payload, mask=self.client)
        with self._send_lock:
            if self.closed:
                raise Closed("already closed")
            try:
                self.sock.sendall(data)
            except OSError as exc:
                self.closed = True
                raise Closed(str(exc)) from exc

    def receive(self):
        """The next text message (str), answering pings on the way. Raises Closed."""
        parts, kind, total = [], None, 0
        while True:
            fin, opcode, payload = read_frame(self._read, max_message=self.max_message)
            if opcode == PING:
                try:
                    self._send(PONG, payload)
                except Closed:
                    pass
                continue
            if opcode == PONG:
                continue
            if opcode == CLOSE:
                try:
                    self._send(CLOSE, payload[:2])
                except Closed:
                    pass
                self.close()
                raise Closed("closed by the other end")
            if opcode != CONTINUATION:
                kind = opcode
                parts = []
                total = 0
            total += len(payload)
            if total > self.max_message:
                self.close()
                raise Closed("message too big")
            parts.append(payload)
            if fin:
                data = b"".join(parts)
                if kind == TEXT:
                    return data.decode("utf-8")
                return data.decode("latin-1")   # binary isn't used; keep it readable

    def close(self, code=1000):
        """Say goodbye (once) and close the socket."""
        if self.closed:
            return
        try:
            with self._send_lock:
                self.sock.sendall(frame(CLOSE, struct.pack(">H", code), mask=self.client))
        except OSError:
            pass
        self.closed = True
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


class HandshakeError(Exception):
    def __init__(self, status, text=""):
        super().__init__(f"{status} {text}")
        self.status = status


def connect(url, origin=None, headers=None, timeout=10.0):
    """Open a WebSocket to ws://host:port/path as a client: a Connection. `origin`
    sends an Origin header (browsers always do); `headers` adds others. Raises
    HandshakeError with the HTTP status when the server refuses."""
    parts = urlsplit(url)
    host, port = parts.hostname, parts.port or 80
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    sock = socket.create_connection((host, port), timeout=timeout)
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    lines = [f"GET {path} HTTP/1.1", f"Host: {parts.netloc}", "Upgrade: websocket",
             "Connection: Upgrade", f"Sec-WebSocket-Key: {key}", "Sec-WebSocket-Version: 13"]
    if origin:
        lines.append(f"Origin: {origin}")
    for k, v in (headers or {}).items():
        lines.append(f"{k}: {v}")
    sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("ascii"))
    head = b""
    while b"\r\n\r\n" not in head:
        got = sock.recv(4096)
        if not got:
            sock.close()
            raise HandshakeError(0, "no answer")
        head += got
    raw, rest = head.split(b"\r\n\r\n", 1)
    text = raw.decode("latin-1")
    status = int(text.split(" ", 2)[1])
    if status != 101:
        sock.close()
        raise HandshakeError(status, text.splitlines()[0])
    expected = accept_key(key)
    if f"sec-websocket-accept: {expected}".lower() not in text.lower():
        sock.close()
        raise HandshakeError(status, "bad accept key")
    sock.settimeout(None)
    return Connection(sock, client=True, pending=rest)
