===========================================================================
              CPSC 471 — Programming Assignment 1
              Simplified FTP Client and Server
===========================================================================

Team Members  (REQUIRED — replace placeholders before submitting)
------------
  Name:  <YOUR NAME>
  Email: <YOUR_EMAIL>@csu.fullerton.edu

  Add one block per person (groups of at most 5). Only one member submits
  the tar on Canvas.


Programming Language
--------------------
  Python 3  (tested with Python 3.10+)


Files Included
--------------
  serv.py                 — FTP server
  cli.py                  — FTP client
  netutil.py              — Shared networking helpers (send_all, recv_exact, etc.)
  PROTOCOL.txt            — Application-layer protocol design (submit with code)
  README.txt              — This file

  install_test_layout.sh  — Local testing helper only; omit from Canvas tar if you
                            want a minimal submission (not required by the PDF).


Submission (Canvas)
-------------------
  1. Put only source + PROTOCOL + README inside one directory named exactly:

       p1-<your_csuf_login>/

     Example: p1-nnikoo1/  (use your real campus userid from the assignment PDF.)

  2. Do NOT include __pycache__/, *.pyc, or executables. From the parent of that
     folder, create the archive (Linux / macOS):

       tar -cvf p1-<your_csuf_login>.tar p1-<your_csuf_login>/

  3. Upload the .tar file to Canvas.

  Rubric cross-check (100 points)
  -------------------------------
  - Protocol design (10): PROTOCOL.txt documents control vs data, messages, framing,
    and transfer sequences.
  - Program runs (5): grader runs python3 serv.py <port> and python3 cli.py <host> <port>.
  - get (25), put (25), ls (10): interactive commands; client prints bytes transferred;
    server prints SUCCESS/FAILURE per operation.
  - Correct format (5): ftp> prompt; line-based control replies with numeric codes.
  - Two connections (15): one persistent control socket; separate data TCP per ls/get/put
    (client ephemeral listen, server connects — described in PROTOCOL.txt and Notes below).
  - README (5): real names, emails, language, and run instructions (no placeholders).


How to Run
----------
  1. Start the server (pick any available port, e.g. 1234):

       python3 -u serv.py 1234

     The -u flag makes "FTP server listening..." appear right away. The
     shell should NOT show a new prompt until you press Ctrl+C (the server
     is blocking on accept).

  2. In a separate terminal, start the client:

       python3 cli.py localhost 1234

     Or, for a remote host:

       python3 cli.py <server_hostname_or_ip> 1234

  3. At the ftp> prompt:

       ftp> ls                   — list files on the server
       ftp> get <filename>       — download a file from the server
       ftp> put <filename>       — upload a file to the server
       ftp> quit                 — disconnect and exit

  If the server returns to a prompt instantly with no output, the
  serv.py you are running is probably empty or not the full file. From
  your PA1 project directory run:

       bash install_test_layout.sh

  Then start the server and client using the two cd /tmp/... commands
  that script prints (separate folders avoid get/put path clashes).


Notes
-----
  - Both client and server operate on files in their current working
    directory (the directory from which they were launched).

  - The server handles one client session at a time.  After a client
    disconnects, the server waits for the next connection.

  - For each data transfer (ls, get, put), the client opens an
    ephemeral listening port and communicates it to the server via
    the PORT command.  The server then connects back to that port
    for the data transfer (FTP active mode).

  - File transfers use an 8-byte big-endian size header followed by
    the file payload, ensuring correct handling of arbitrarily large
    files.

  - Tested on macOS; should work on any POSIX system with Python 3.10+.

  - Assignment PDF: for file transfers, the client reports filename and byte count;
    for ls, the client reports how many bytes were received for the listing.


Optional confidence test before you tar
---------------------------------------
  Create a ~500 KB file, put it from client to server, get it back under another
  name (or use two folders), and compare file sizes or shasum to verify large
  transfers and partial send/recv loops.
