#!/usr/bin/env python3
"""Cooling controller implementation for online testing with UPPAAL TRON.

Implements the cooling controller C^r of Example 1 (Fig. 4a) of the tutorial:
it switches the cooling device On within the reaction time r after the
temperature reading becomes High, and Off within r after it becomes Low.
Readings of Med never change the device state (one of the choices that the
non-deterministic specification leaves open).

Interface (model channels): inputs Low, Med, High; outputs On, Off.
The controller reacts after --react model time units (default 3, i.e. r/2
for the specification C^6 used in the test models).

Mutants (--mutant N):
  1  the faulty controller C^r' of Example 3 (Fig. 7a): while about to switch
     on, a Low reading is ignored, so it switches on although it is cold
  2  a slow controller: reacts after r+2 = 8 time units, like C^8 in Example 3
"""

import argparse
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tronsocket import Tron, log  # noqa: E402


class CoolingController:
    def __init__(self, tron, mtu, react, mutant):
        self.tron, self.mtu, self.mutant = tron, mtu, mutant
        self.react = 8 if mutant == 2 else react
        self.low = tron.add_input("Low")
        self.med = tron.add_input("Med")
        self.high = tron.add_input("High")
        self.on = tron.add_output("On")
        self.off = tron.add_output("Off")
        self.cond = threading.Condition()
        self.mode = "off"       # off, up (switching on), on, dn (switching off)
        self.deadline = None    # when the pending switch is performed

    def schedule(self, mode):
        self.mode = mode
        self.deadline = time.monotonic() + self.react * self.mtu
        self.cond.notify()

    def on_input(self, cid, values):
        with self.cond:
            reading = {self.low: "Low", self.med: "Med", self.high: "High"}[cid]
            before = self.mode
            if reading == "High" and self.mode in ("off", "dn"):
                self.schedule("up")         # spec: off/dn --High?--> up
            elif reading == "Low" and self.mode == "on":
                self.schedule("dn")         # spec: on --Low?--> dn
            elif reading == "Low" and self.mode == "up" and self.mutant != 1:
                self.schedule("dn")         # spec: up --Low?--> dn (C^r' lacks it)
            log("%s: %s -> %s" % (reading, before, self.mode))

    def run(self):
        with self.cond:
            while not self.tron.closed.is_set():
                if self.deadline is None:
                    self.cond.wait(0.5)
                    continue
                now = time.monotonic()
                if now < self.deadline:
                    self.cond.wait(min(self.deadline - now, 0.5))
                    continue
                self.deadline = None
                if self.mode == "up":
                    log("On!")
                    self.tron.report(self.on)
                    self.mode = "on"
                elif self.mode == "dn":
                    log("Off!")
                    self.tron.report(self.off)
                    self.mode = "off"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=int(os.environ.get("TRON_PORT", 9999)))
    ap.add_argument("--unit", type=int, default=100_000,
                    help="model time unit in microseconds (default 0.1 s)")
    ap.add_argument("--timeout", type=int, default=600,
                    help="test duration in model time units (default 600)")
    ap.add_argument("--react", type=float, default=3,
                    help="reaction time in model time units (default 3)")
    ap.add_argument("--mutant", type=int, choices=(0, 1, 2), default=0)
    ap.add_argument("--debug", action="store_true", help="log raw protocol bytes")
    args = ap.parse_args()
    Tron.debug = args.debug

    tron = Tron(port=args.port)
    controller = CoolingController(tron, args.unit / 1e6, args.react, args.mutant)
    tron.set_time_unit(args.unit)
    tron.set_timeout(args.timeout)
    log("configured, mutant %d; starting test" % args.mutant)
    tron.start(controller.on_input)
    controller.run()


if __name__ == "__main__":
    main()
