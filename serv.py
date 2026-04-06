#!/usr/bin/env python3
"""
Simplified FTP Server — CPSC 471 PA1

Usage:  python serv.py <PORT_NUMBER>

The server listens for a single control connection at a time.
For each data-transfer command (GET, PUT, LS) the server opens a
separate TCP data connection to the client's ephemeral port
(previously communicated via PORT).
"""

import sys
import os
import socket
import subprocess
import traceback

try:
    from netutil import ControlChannel, send_file, recv_file, send_data
except ImportError as e:
    print(
        "ERROR: cannot import netutil.py — it must be in the same folder as serv.py.\n"
        f"Details: {e}",
        file=sys.stderr,
        flush=True,
    )
    sys.exit(1)


def _open_data(host, port):
    """Connect to the client's data listener; return the socket."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((host, port))
    return s


def handle_client(ctrl, addr):
    """Process commands from one FTP client session."""
    print(f"Control connection established with {addr}", flush=True)

    data_host = None
    data_port = None

    while True:
        try:
            line = ctrl.recv_line()
        except ConnectionError:
            print("Client disconnected.", flush=True)
            break

        tokens = line.split(None, 1)
        if not tokens:
            continue

        cmd = tokens[0].upper()
        arg = tokens[1].strip() if len(tokens) > 1 else None

        if cmd == "QUIT":
            ctrl.send_line("221 Goodbye.")
            print("Client sent QUIT.", flush=True)
            break

        elif cmd == "PORT":
            parts = line.split()
            if len(parts) != 3:
                ctrl.send_line("501 Syntax error in PORT command.")
                print("FAILURE: Malformed PORT command.", flush=True)
                continue
            data_host = parts[1]
            try:
                data_port = int(parts[2])
            except ValueError:
                ctrl.send_line("501 Invalid port number.")
                print("FAILURE: Invalid port in PORT command.", flush=True)
                continue
            ctrl.send_line("200 PORT command successful.")

        elif cmd == "LS":
            if data_host is None:
                ctrl.send_line("503 Send PORT first.")
                print("FAILURE: LS without prior PORT.", flush=True)
                continue

            try:
                ds = _open_data(data_host, data_port)
            except Exception as e:
                ctrl.send_line("425 Cannot open data connection.")
                print(f"FAILURE: LS — data connection failed ({e}).", flush=True)
                data_host = data_port = None
                continue

            ctrl.send_line("150 Opening data connection for LS.")

            try:
                listing = subprocess.check_output(
                    ["ls", "-l"], stderr=subprocess.STDOUT
                )
            except Exception:
                listing = b""

            send_data(ds, listing)
            ds.close()
            data_host = data_port = None

            ctrl.send_line("226 Transfer complete.")
            print("SUCCESS: LS completed.", flush=True)

        elif cmd == "GET":
            if not arg:
                ctrl.send_line("501 Syntax: GET <filename>.")
                print("FAILURE: GET without filename.", flush=True)
                continue

            filename = arg

            if data_host is None:
                ctrl.send_line("503 Send PORT first.")
                print(f"FAILURE: GET {filename} — no PORT.", flush=True)
                continue

            if not os.path.isfile(filename):
                ctrl.send_line(f"550 {filename}: File not found.")
                print(f"FAILURE: GET {filename} — file not found.", flush=True)
                data_host = data_port = None
                continue

            try:
                ds = _open_data(data_host, data_port)
            except Exception as e:
                ctrl.send_line("425 Cannot open data connection.")
                print(
                    f"FAILURE: GET {filename} — data connection failed ({e}).",
                    flush=True,
                )
                data_host = data_port = None
                continue

            ctrl.send_line("150 Opening data connection for GET.")

            nbytes = send_file(ds, filename)
            ds.close()
            data_host = data_port = None

            ctrl.send_line("226 Transfer complete.")
            print(f"SUCCESS: Sent {filename} ({nbytes} bytes).", flush=True)

        elif cmd == "PUT":
            if not arg:
                ctrl.send_line("501 Syntax: PUT <filename>.")
                print("FAILURE: PUT without filename.", flush=True)
                continue

            filename = arg

            if data_host is None:
                ctrl.send_line("503 Send PORT first.")
                print(f"FAILURE: PUT {filename} — no PORT.", flush=True)
                continue

            try:
                ds = _open_data(data_host, data_port)
            except Exception as e:
                ctrl.send_line("425 Cannot open data connection.")
                print(
                    f"FAILURE: PUT {filename} — data connection failed ({e}).",
                    flush=True,
                )
                data_host = data_port = None
                continue

            ctrl.send_line("150 Opening data connection for PUT.")

            try:
                nbytes = recv_file(ds, filename)
                ds.close()
                ctrl.send_line("226 Transfer complete.")
                print(f"SUCCESS: Received {filename} ({nbytes} bytes).", flush=True)
            except Exception as e:
                ds.close()
                ctrl.send_line("452 Error writing file.")
                print(f"FAILURE: PUT {filename} — {e}.", flush=True)

            data_host = data_port = None

        else:
            ctrl.send_line("502 Command not implemented.")
            print(f"Unknown command: {cmd}", flush=True)


def main():
    # Catch empty/truncated copies (common if serv.py was overwritten by mistake).
    try:
        if os.path.getsize(__file__) < 800:
            print(
                "ERROR: This serv.py file is too small or empty. "
                "Re-copy serv.py and netutil.py from your PA1 project folder, "
                "or run:  bash install_test_layout.sh",
                file=sys.stderr,
                flush=True,
            )
            sys.exit(1)
    except OSError:
        pass

    if len(sys.argv) != 2:
        print(f"Usage: python {sys.argv[0]} <PORT_NUMBER>", file=sys.stderr)
        sys.exit(1)

    port = int(sys.argv[1])

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind(("", port))
    server_sock.listen(1)

    print(f"FTP server listening on port {port}", flush=True)

    while True:
        conn, addr = server_sock.accept()
        ctrl = ControlChannel(conn)
        try:
            handle_client(ctrl, addr)
        except Exception as e:
            print(f"Error with client {addr}: {e}", flush=True)
        finally:
            ctrl.close()
            print(f"Connection with {addr} closed.\n", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nServer stopped.", flush=True)
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr, flush=True)
        traceback.print_exc()
        sys.exit(1)
