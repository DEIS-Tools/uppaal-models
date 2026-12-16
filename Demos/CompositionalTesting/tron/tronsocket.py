"""Minimal Python client for the UPPAAL TRON 1.5 SocketAdapter (real time).

Protocol as in Sect. 3.3 of the TRON manual (manual.pdf) and the reference
Java implementation com.uppaal.tron.Reporter shipped with TRON: the
implementation first configures the test interface with synchronous one-byte
commands, then TRON sends inputs and the implementation reports outputs
asynchronously.  All integers are big-endian (network order).  Only the real
time framework is supported, i.e. TRON must not be started with -Q.

Typical use::

    tron = Tron(port=9999)            # connect to "tron ... -I SocketAdapter M.xml -- 9999"
    coin = tron.add_input("coin")
    cof = tron.add_output("cof")
    tron.set_time_unit(1_000_000)     # one model time unit = 1 s
    tron.set_timeout(60)              # test for 60 model time units
    tron.start(on_input)              # on_input(chan_id, values) runs in a thread
    ...
    tron.report(cof)                  # thread safe
"""

import socket
import struct
import sys
import threading
import time

CMD_INPUT, CMD_OUTPUT = 1, 2
CMD_VAR_INPUT, CMD_VAR_OUTPUT = 3, 4
CMD_TIME_UNIT, CMD_TIMEOUT = 5, 6
CMD_START, CMD_ERROR_MSG = 64, 127


class TronError(Exception):
    pass


class Tron:
    debug = False  # log raw protocol bytes to stderr

    def __init__(self, host="localhost", port=9999, connect_timeout=10.0):
        """Connect to TRON listening on PORT, retrying while it starts up."""
        deadline = time.monotonic() + connect_timeout
        while True:
            try:
                self.sock = socket.create_connection((host, port))
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.1)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.lock = threading.Lock()
        self.names = {}
        self.closed = threading.Event()

    # -- low level -----------------------------------------------------------
    def _recv(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise EOFError("connection closed by TRON")
            buf += chunk
        if self.debug:
            log("recv", buf.hex(" "))
        return buf

    def _int(self):
        return struct.unpack(">i", self._recv(4))[0]

    def _string(self):
        n = self._recv(1)[0]
        return self._recv(n).decode(errors="replace") if n else ""

    def _call(self, payload):
        self.sock.sendall(payload)
        result = self._int()
        if result < 0:
            raise TronError(self.error_message(result))
        return result

    @staticmethod
    def _nstr(text):
        data = text.encode()
        return struct.pack(">B", len(data)) + data

    def error_message(self, code):
        self.sock.sendall(struct.pack(">Bi", CMD_ERROR_MSG, code))
        return self._string()

    # -- configuration -------------------------------------------------------
    def add_input(self, name):
        cid = self._call(struct.pack(">B", CMD_INPUT) + self._nstr(name))
        self.names[cid] = name
        return cid

    def add_output(self, name):
        cid = self._call(struct.pack(">B", CMD_OUTPUT) + self._nstr(name))
        self.names[cid] = name
        return cid

    def add_var_to_input(self, cid, var):
        self._call(struct.pack(">Bi", CMD_VAR_INPUT, cid) + self._nstr(var))

    def add_var_to_output(self, cid, var):
        self._call(struct.pack(">Bi", CMD_VAR_OUTPUT, cid) + self._nstr(var))

    def set_time_unit(self, microseconds):
        self._call(struct.pack(">Bq", CMD_TIME_UNIT, int(microseconds)))

    def set_timeout(self, units):
        self._call(struct.pack(">Bi", CMD_TIMEOUT, int(units)))

    def start(self, on_input):
        """Finish configuration and start testing; on_input(cid, values) is
        called from a background thread for every input TRON offers."""
        self.sock.sendall(struct.pack(">B", CMD_START))
        problem = self._string()  # empty string means success
        if problem:
            raise TronError("TRON configuration problem: " + problem)
        threading.Thread(target=self._listen, args=(on_input,), daemon=True).start()

    # -- test execution ------------------------------------------------------
    def _listen(self, on_input):
        try:
            while True:
                cid = self._int()
                n = struct.unpack(">H", self._recv(2))[0]
                values = struct.unpack(">%di" % n, self._recv(4 * n)) if n else ()
                on_input(cid, values)
        except (EOFError, OSError):
            pass
        finally:
            self.closed.set()

    def report(self, cid, values=()):
        """Report an output on channel cid with the bound variable values."""
        packet = struct.pack(">iH", cid, len(values))
        packet += struct.pack(">%di" % len(values), *values) if values else b""
        with self.lock:
            try:
                self.sock.sendall(packet)
            except OSError:
                self.closed.set()

    def wait(self):
        """Block until TRON closes the connection (end of the test)."""
        self.closed.wait()


def log(*args):
    print("[iut %8.3f]" % time.monotonic(), *args, file=sys.stderr, flush=True)
