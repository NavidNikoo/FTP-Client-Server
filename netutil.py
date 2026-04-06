"""
Shared networking helpers for the simplified FTP client and server.

Provides:
  - send_all / recv_exact   — reliable byte-level I/O loops
  - send_file / recv_file   — streamed file transfer with 8-byte size header
  - send_data / recv_data   — in-memory blob transfer with 8-byte size header
  - ControlChannel          — buffered newline-delimited reader/writer
"""

import struct
import os

BUFFER_SIZE = 65536          # 64 KB read/write chunks
SIZE_HEADER_FMT = "!Q"      # big-endian unsigned 64-bit
SIZE_HEADER_LEN = 8


# ---------- low-level helpers ----------

def send_all(sock, data):
    """Send every byte in *data*, looping over partial sends."""
    total = 0
    mv = memoryview(data)
    while total < len(data):
        sent = sock.send(mv[total:])
        if sent == 0:
            raise ConnectionError("Socket connection broken during send")
        total += sent
    return total


def recv_exact(sock, n):
    """Receive exactly *n* bytes, looping over partial recvs."""
    parts = []
    remaining = n
    while remaining > 0:
        chunk = sock.recv(min(remaining, BUFFER_SIZE))
        if not chunk:
            raise ConnectionError("Connection closed before all data received")
        parts.append(chunk)
        remaining -= len(chunk)
    return b"".join(parts)


# ---------- data-channel transfer (in-memory) ----------

def send_data(sock, payload: bytes):
    """Send *payload* preceded by an 8-byte size header."""
    send_all(sock, struct.pack(SIZE_HEADER_FMT, len(payload)))
    send_all(sock, payload)
    return len(payload)


def recv_data(sock) -> bytes:
    """Receive an 8-byte size header then that many bytes of payload."""
    raw = recv_exact(sock, SIZE_HEADER_LEN)
    size = struct.unpack(SIZE_HEADER_FMT, raw)[0]
    if size == 0:
        return b""
    return recv_exact(sock, size)


# ---------- data-channel transfer (streamed file) ----------

def send_file(sock, filepath):
    """Send a file: 8-byte size header then file bytes in chunks."""
    file_size = os.path.getsize(filepath)
    send_all(sock, struct.pack(SIZE_HEADER_FMT, file_size))
    total = 0
    with open(filepath, "rb") as fh:
        while total < file_size:
            chunk = fh.read(BUFFER_SIZE)
            if not chunk:
                break
            send_all(sock, chunk)
            total += len(chunk)
    return total


def recv_file(sock, filepath):
    """Receive a file: read 8-byte size header then write that many bytes."""
    raw = recv_exact(sock, SIZE_HEADER_LEN)
    file_size = struct.unpack(SIZE_HEADER_FMT, raw)[0]
    total = 0
    with open(filepath, "wb") as fh:
        while total < file_size:
            to_read = min(file_size - total, BUFFER_SIZE)
            chunk = sock.recv(to_read)
            if not chunk:
                raise ConnectionError("Connection closed during file transfer")
            fh.write(chunk)
            total += len(chunk)
    return total


# ---------- control-channel wrapper ----------

class ControlChannel:
    """Buffered, newline-delimited reader / writer over a TCP socket."""

    def __init__(self, sock):
        self.sock = sock
        self._buf = b""

    def send_line(self, line: str):
        """Send *line* followed by '\\n'."""
        send_all(self.sock, (line + "\n").encode("utf-8"))

    def recv_line(self) -> str:
        """Block until a full '\\n'-terminated line arrives; return it stripped."""
        while b"\n" not in self._buf:
            data = self.sock.recv(BUFFER_SIZE)
            if not data:
                raise ConnectionError("Control connection closed")
            self._buf += data
        idx = self._buf.index(b"\n")
        line = self._buf[:idx].decode("utf-8").strip()
        self._buf = self._buf[idx + 1:]
        return line

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass
