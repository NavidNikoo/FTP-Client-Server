#!/usr/bin/env python3
"""
Simplified FTP Client — CPSC 471 PA1

Usage:  python cli.py <server_machine> <server_port>

Connects to the server's control port, then presents an interactive
ftp> prompt supporting: get, put, ls, quit.

For each data transfer the client binds a listener on an ephemeral
port, tells the server via PORT, and waits for the server to connect.
"""

import sys
import os
import socket
import tempfile

from netutil import ControlChannel, send_file, recv_file, recv_data


def _make_data_listener():
    """Create a TCP listener on an ephemeral port.  Returns (socket, port)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("", 0))
    s.listen(1)
    return s, s.getsockname()[1]


# ------------------------------------------------------------------ #
#  Command handlers                                                    #
# ------------------------------------------------------------------ #

def do_ls(ctrl, local_ip):
    listener, port = _make_data_listener()
    try:
        ctrl.send_line(f"PORT {local_ip} {port}")
        resp = ctrl.recv_line()
        if not resp.startswith("200"):
            print(resp)
            return

        ctrl.send_line("LS")
        resp = ctrl.recv_line()
        if not resp.startswith("150"):
            print(resp)
            return

        data_sock, _ = listener.accept()
        listing = recv_data(data_sock)
        data_sock.close()

        resp = ctrl.recv_line()                     # 226

        print(listing.decode("utf-8", errors="replace"))
        print(f"ls: {len(listing)} bytes transferred.")
    finally:
        listener.close()


def do_get(ctrl, local_ip, filename):
    listener, port = _make_data_listener()
    try:
        ctrl.send_line(f"PORT {local_ip} {port}")
        resp = ctrl.recv_line()
        if not resp.startswith("200"):
            print(resp)
            return

        ctrl.send_line(f"GET {filename}")
        resp = ctrl.recv_line()

        if not resp.startswith("150"):
            # 550 (not found), 425, 503, etc.
            print(resp)
            return

        data_sock, _ = listener.accept()
        # Write to a temp file first so we never truncate the same path the
        # server is reading when client and server share one directory.
        destdir = os.path.dirname(os.path.abspath(filename)) or "."
        fd, tmppath = tempfile.mkstemp(dir=destdir, suffix=".part")
        os.close(fd)
        try:
            nbytes = recv_file(data_sock, tmppath)
        except Exception:
            try:
                os.unlink(tmppath)
            except OSError:
                pass
            raise
        data_sock.close()

        resp = ctrl.recv_line()                     # 226
        os.replace(tmppath, filename)
        print(f"Downloaded {filename} ({nbytes} bytes).")
    finally:
        listener.close()


def do_put(ctrl, local_ip, filename):
    if not os.path.isfile(filename):
        print(f"Local file '{filename}' not found.")
        return

    listener, port = _make_data_listener()
    try:
        ctrl.send_line(f"PORT {local_ip} {port}")
        resp = ctrl.recv_line()
        if not resp.startswith("200"):
            print(resp)
            return

        ctrl.send_line(f"PUT {filename}")
        resp = ctrl.recv_line()

        if not resp.startswith("150"):
            print(resp)
            return

        data_sock, _ = listener.accept()
        nbytes = send_file(data_sock, filename)
        data_sock.close()

        resp = ctrl.recv_line()                     # 226
        print(f"Uploaded {filename} ({nbytes} bytes).")
    finally:
        listener.close()


def do_quit(ctrl):
    ctrl.send_line("QUIT")
    try:
        resp = ctrl.recv_line()
        print(resp)
    except ConnectionError:
        pass


# ------------------------------------------------------------------ #
#  Main REPL                                                           #
# ------------------------------------------------------------------ #

def main():
    if len(sys.argv) != 3:
        print(f"Usage: python {sys.argv[0]} <server_machine> <server_port>")
        sys.exit(1)

    server_host = sys.argv[1]
    server_port = int(sys.argv[2])

    ctrl_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    ctrl_sock.connect((server_host, server_port))
    ctrl = ControlChannel(ctrl_sock)

    local_ip = ctrl_sock.getsockname()[0]
    print(f"Connected to {server_host}:{server_port}")

    try:
        while True:
            try:
                user_input = input("ftp> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                do_quit(ctrl)
                break

            if not user_input:
                continue

            parts = user_input.split()
            cmd = parts[0].lower()

            if cmd == "quit":
                do_quit(ctrl)
                break
            elif cmd == "ls":
                do_ls(ctrl, local_ip)
            elif cmd == "get":
                if len(parts) < 2:
                    print("Usage: get <filename>")
                    continue
                do_get(ctrl, local_ip, parts[1])
            elif cmd == "put":
                if len(parts) < 2:
                    print("Usage: put <filename>")
                    continue
                do_put(ctrl, local_ip, parts[1])
            else:
                print(f"Unknown command: {cmd}")
                print("Commands: get <file>, put <file>, ls, quit")
    finally:
        ctrl.close()
        print("Disconnected.")


if __name__ == "__main__":
    main()
