#!/bin/sh
# Copies a known-good server/client layout into /tmp for local testing.
# Run from anywhere:  bash "/path/to/PA1/install_test_layout.sh"

set -e
PA1="$(cd "$(dirname "$0")" && pwd)"

for f in serv.py cli.py netutil.py; do
  if ! test -f "$PA1/$f"; then
    echo "Missing $PA1/$f" >&2
    exit 1
  fi
done

if ! test -s "$PA1/serv.py"; then
  echo "ERROR: $PA1/serv.py is empty. Restore serv.py before testing." >&2
  exit 1
fi

mkdir -p /tmp/ftp_server /tmp/ftp_client

cp "$PA1/serv.py" "$PA1/netutil.py" /tmp/ftp_server/
cp "$PA1/cli.py" "$PA1/netutil.py" /tmp/ftp_client/
printf '%s\n' "Hello FTP" > /tmp/ftp_server/testfile.txt

echo "Installed:"
echo "  Server files -> /tmp/ftp_server  (includes testfile.txt)"
echo "  Client files -> /tmp/ftp_client"
echo ""
echo "Terminal A:  cd /tmp/ftp_server && python3 -u serv.py 1234"
echo "Terminal B:  cd /tmp/ftp_client && python3 cli.py localhost 1234"
