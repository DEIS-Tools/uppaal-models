#!/usr/bin/env python3
"""Coffee machine implementation for online testing with UPPAAL TRON.

A software stand-in for the prototype of Sect. 3.5 of the tutorial: a main
loop waits for a coin; if none arrives within the purge timeout it hands out a
free tea, otherwise it brews coffee as an eight-step progress bar and then
emits cof.  Coins inserted while brewing are ignored.

Interface (model channels): input coin, outputs cof and tea.
Correct timing, in model time units (default 1 mtu = 1 s):
  coffee after 8 x 0.5 = 4.0  (requirement: 4 <= u <= 6)
  free tea after 6.5 idle     (requirement: 2 <= u <= 7)

Mutants (--mutant N):
  1  slow brewing, 8 x 0.8 = 6.4: violates u<=6  (the mutant of Sect. 3.5)
  2  hasty brewing, 8 x 0.4 = 3.2: violates u>=4
  3  impatient free tea after 1.5: violates u>=2
"""

import argparse
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tronsocket import Tron, log  # noqa: E402

STEP = {0: 0.5, 1: 0.8, 2: 0.4, 3: 0.5}      # brewing step, in mtu
PURGE = {0: 6.5, 1: 6.5, 2: 6.5, 3: 1.5}     # idle time before free tea, in mtu


class CoffeeMachine:
    def __init__(self, tron, mtu, mutant):
        self.tron, self.mtu = tron, mtu
        self.step, self.purge = STEP[mutant], PURGE[mutant]
        self.coin = tron.add_input("coin")
        self.cof = tron.add_output("cof")
        self.tea = tron.add_output("tea")
        self.cond = threading.Condition()
        self.brewing = False
        self.deadline = None

    def later(self, units):
        return time.monotonic() + units * self.mtu

    def on_input(self, cid, values):
        with self.cond:
            if cid != self.coin:
                log("unexpected input channel %d %r" % (cid, values))
                return
            if self.brewing:
                log("coin ignored while brewing")
                return
            log("coin: brewing coffee")
            self.brewing = True
            self.deadline = self.later(8 * self.step)
            self.cond.notify()

    def run(self):
        with self.cond:
            self.deadline = self.later(self.purge)
            while not self.tron.closed.is_set():
                now = time.monotonic()
                if now < self.deadline:
                    self.cond.wait(min(self.deadline - now, 0.5))
                    continue
                if self.brewing:
                    log("cof!")
                    self.tron.report(self.cof)
                    self.brewing = False
                else:
                    log("tea! (purge timeout)")
                    self.tron.report(self.tea)
                self.deadline = self.later(self.purge)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=int(os.environ.get("TRON_PORT", 9999)))
    ap.add_argument("--unit", type=int, default=1_000_000,
                    help="model time unit in microseconds (default 1 s)")
    ap.add_argument("--timeout", type=int, default=60,
                    help="test duration in model time units (default 60)")
    ap.add_argument("--mutant", type=int, choices=sorted(STEP), default=0)
    ap.add_argument("--debug", action="store_true", help="log raw protocol bytes")
    args = ap.parse_args()
    Tron.debug = args.debug

    tron = Tron(port=args.port)
    machine = CoffeeMachine(tron, args.unit / 1e6, args.mutant)
    tron.set_time_unit(args.unit)
    tron.set_timeout(args.timeout)
    log("configured, mutant %d; starting test" % args.mutant)
    tron.start(machine.on_input)
    machine.run()


if __name__ == "__main__":
    main()
