# Compositional Testing and Verification of Real-Time Systems with UPPAAL TRON and UPPAAL ECDAR

Executable examples for the SETSS'26 tutorial.
Download this entire folder: [CompositionalTesting.zip](CompositionalTesting.zip)

This folder contains models, implementations and scripts for reproducing the
online-testing experiments (UPPAAL TRON), the refinement checks (UPPAAL ECDAR)
and the simulation-based conformance check (UPPAAL SMC) of the tutorial
*Compositional Testing and Verification with UPPAAL TRON and UPPAAL ECDAR*.

All commands below are run from this directory.

## UPPAAL TRON experiments

Each experiment runs UPPAAL TRON against a real, running implementation.  The
implementation is a small Python program that connects to TRON over TCP/IP with
TRON's `SocketAdapter`.  TRON plays the environment: it generates inputs from the
environment model, observes the implementation's outputs and their timing, and
checks them online against the requirement model.  The conformance relation is
`rtioco` (Sect. 3.2), and the algorithm is the one in Sect. 3.3.

### Requirements

* **UPPAAL TRON 1.5 for Linux** (`tron` on the `PATH`).  It is a 32-bit (i386)
  binary, so the system needs the 32-bit C library (`libc6:i386` on
  Debian/Ubuntu).  The manual is included as [`tron/manual.pdf`](tron/manual.pdf).
* **Python 3.8 or later**, standard library only.

The experiments run in real time, so leave the machine otherwise lightly loaded.

### Files

| file | contents |
|---|---|
| `tron/run-tron.sh` | runs one test: starts `tron` with the `SocketAdapter` and the implementation, prints the verdict, exits with TRON's status |
| `tron/tronsocket.py` | Python client for TRON's `SocketAdapter` protocol (manual Sect. 3.3, following the reference `com.uppaal.tron.Reporter` from the TRON distribution) |
| `tron/coffee/coffee.xml` | requirement model `CoffeeMachine` and environment assumption `CoffeeEnv` (Fig. 10a, b), with edge-coverage variables `e[]` |
| `tron/coffee/coffee_machine.py` | coffee machine implementation, with mutants |
| `tron/cooling/cooling-*.xml` | specification `C^6` (Fig. 4a) under one of four environments (see below) |
| `tron/cooling/cooling_controller.py` | cooling controller implementation, with mutants |

### Running a test

```
tron/run-tron.sh [-p PORT] MODEL.xml [TRON-OPTIONS...] -- IMPLEMENTATION-COMMAND...
```

TRON listens on `PORT` (default 9999), and the implementation connects to it.
The implementation finds the port in the `TRON_PORT` environment variable, which
the script sets.  To run several tests in parallel, give each one its own `-p`.

The script exits with TRON's exit status:

| status | verdict |
|---|---|
| 0 | `TEST PASSED` (the test timed out without finding a non-conformance) |
| 2 | `TEST FAILED` (a non-conformance was found) |
| 3 | `TEST INCONCLUSIVE` |

Useful TRON options (see `tron -h` and the manual):

* `-P 5,20` makes TRON choose its random delays from a short (5) or a long (20)
  interval of model time units.  Without it, TRON chooses delays within the
  bounds of the model, so an environment edge with only a lower bound (such as
  `coin!` with `z>=1`) may be delayed beyond the end of the test.
* `-X SEED` fixes the random seed.  The real-time runs are not bit-for-bit
  reproducible even with a fixed seed, because the implementation's timing
  varies slightly.
* `-v 2` prints every input, output and delay as TRON applies it.  `-v 8` prints
  diagnostics, including the last symbolic state estimate, when a test fails.
  The flags can be combined (`-v 10`); `-v 1` shows a progress indicator.

Both implementations accept these options:

| option | meaning |
|---|---|
| `--unit US` | model time unit in microseconds |
| `--timeout N` | test duration in model time units |
| `--mutant K` | run mutant `K` (0 = correct implementation) |
| `--debug` | log the raw protocol bytes |

The implementations print what they do on standard error, prefixed with
`[iut ...]`.

### Experiment 1: the coffee machine prototype (Sect. 3.5)

`coffee_machine.py` stands in for the prototype of Sect. 3.5.  A main loop waits
for a `coin?`.  If none arrives within the purge timeout of 6.5 time units, the
machine hands out a free `tea!`.  Otherwise it brews coffee as eight progress
steps of 0.5 time units, and emits `cof!` after 4 time units.  Coins inserted
while brewing are ignored.  The requirement allows coffee between 4 and 6 time
units after a coin (`u>=4`, invariant `u<=6`), and free tea between 2 and 7 time
units after the last event (`u>=2`, invariant `u<=7`).

The default time unit is one second, as in the paper.  The commands below use
`--unit 100000` (0.1 s), so a test of 100 time units takes 10 seconds.

Correct implementation:

```
tron/run-tron.sh tron/coffee/coffee.xml -P 5,20 -v 2 -- \
    python3 tron/coffee/coffee_machine.py --unit 100000 --timeout 100
```

Expected: `TEST PASSED: Time out for testing`.  The trace shows coins, coffee
4 units after each accepted coin, ignored coins while brewing, and free tea.

Mutants (add `--mutant K`, and use `-v 8` to see the diagnostics):

| mutant | fault | expected verdict |
|---|---|---|
| 1 | slow brewing, 8 × 0.8 = 6.4: the mutant of Sect. 3.5 | `TEST FAILED: IUT failed to produce output in time` (invariant `u<=6`) |
| 2 | hasty brewing, 8 × 0.4 = 3.2 | `TEST FAILED: IUT produced output too early` (guard `u>=4`) |
| 3 | free tea after only 1.5 | `TEST FAILED: Observed unacceptable output` (guard `u>=2`) |

For example:

```
tron/run-tron.sh tron/coffee/coffee.xml -P 5,20 -v 8 -- \
    python3 tron/coffee/coffee_machine.py --unit 100000 --timeout 300 --mutant 1
```

On failure the diagnostics print the last symbolic state estimate, including
the coverage variables `e[0..6]`, which record which requirement edges had been
traversed.

### Experiment 2: the cooling controller and the power of assumptions (Examples 1, 3 and 4)

`cooling_controller.py` implements the cooling controller `C^r` of Example 1
(Fig. 4a).  It switches the device `On!` 3 time units after a `High?` reading,
and `Off!` 3 time units after a `Low?` reading.  `Med?` readings never change its
state.  The test models use the specification `C^6` (reaction time `r = 6`) and
a time unit of 0.1 s.

| model | environment |
|---|---|
| `cooling-EM.xml` | `E_M`, the most discriminating environment (Fig. 4c): any reading at any time |
| `cooling-E1-d1.xml` | `E_1^d` with `d = 1` (Fig. 4d): readings change only through `Med`, at most every `d` units |
| `cooling-E1-d3.xml` | `E_1^d` with `d = 3` |
| `cooling-E2-d1.xml` | `E_2^{d,s}` with `d = 1` (Fig. 7b): additionally, the temperature does not rise while cooling is on |

Mutants:

| mutant | fault |
|---|---|
| 1 | the faulty controller `C^r'` of Example 3 (Fig. 7a): while about to switch on, it ignores a `Low?` reading, so it switches on although it is cold |
| 2 | a slow controller that reacts after 8 time units, like `C^8` against `C^6` in Example 3 |

Correct implementation:

```
tron/run-tron.sh tron/cooling/cooling-E1-d1.xml -P 2,10 -v 2 -- \
    python3 tron/cooling/cooling_controller.py --timeout 150
```

Expected: `TEST PASSED`.

The faulty controller `C^r'` under the four environments reproduces Example 4:
the fault is found only if the environment is able to exhibit it.

```
tron/run-tron.sh tron/cooling/cooling-EM.xml    -P 2,10 -v 8 -- python3 tron/cooling/cooling_controller.py --timeout 900 --mutant 1
tron/run-tron.sh tron/cooling/cooling-E1-d1.xml -P 2,10 -v 8 -- python3 tron/cooling/cooling_controller.py --timeout 900 --mutant 1
tron/run-tron.sh tron/cooling/cooling-E1-d3.xml -P 2,10 -v 8 -- python3 tron/cooling/cooling_controller.py --timeout 900 --mutant 1
tron/run-tron.sh tron/cooling/cooling-E2-d1.xml -P 2,10 -v 8 -- python3 tron/cooling/cooling_controller.py --timeout 900 --mutant 1
```

| environment | expected verdict | why (Example 4) |
|---|---|---|
| `E_M` | `TEST FAILED` | the universal environment can produce any trace |
| `E_1^1` | `TEST FAILED`, on the trace `Med`, `High`, `Med`, `Low`, then `On` where `Off` is expected | `3d < r`: the environment gets to `Low` before the controller reacts |
| `E_1^3` | `TEST PASSED` | `3d > r`: the environment is too slow to expose the fault |
| `E_2^{1,s}` | `TEST PASSED` | the environment never produces the distinguishing trace |

Each of the last two runs takes 90 seconds, the full test duration.  The slow
mutant is detected under any of the environments, for example:

```
tron/run-tron.sh tron/cooling/cooling-E1-d1.xml -P 2,10 -v 8 -- \
    python3 tron/cooling/cooling_controller.py --timeout 900 --mutant 2
```

Expected: `TEST FAILED: IUT produced output too late`.  Occasionally TRON 1.5
instead reports `TEST INCONCLUSIVE: BUG: reached unforseen diagnostic
situation`.  This happens when it offers an input at the very moment an overdue
output becomes a violation.  Rerunning with another seed (`-X`) gives the
`FAILED` verdict.

### Writing your own implementation

`tronsocket.py` can be reused for other implementations:

```python
from tronsocket import Tron

tron = Tron(port=9999)              # connect to: tron ... -I SocketAdapter MODEL.xml -- 9999
coin = tron.add_input("coin")       # model channel names
cof = tron.add_output("cof")
tron.set_time_unit(1_000_000)       # one model time unit in microseconds
tron.set_timeout(60)                # test duration in model time units
tron.start(on_input)                # on_input(channel_id, values), called from a thread
tron.report(cof)                    # report an output (thread safe)
```

The channels declared as inputs and outputs are TRON's test interface.  TRON
uses them to partition the model into environment and implementation processes
(manual Sect. 2.2).  Values of integer variables can be bound to a channel with
`add_var_to_input` and `add_var_to_output`.  Only TRON's real-time mode is
supported: do not pass `-Q` to `tron`.

## UPPAAL ECDAR experiments

The ECDAR models are in the XML format of ECDAR 0.10, and each model has a query
file next to it.  Each query is preceded by a comment that names the claim it
checks and, when the expected answer is "not satisfied", says so.

### Requirements

* **UPPAAL ECDAR 0.10** (its command-line verifier `verifytga` from `bin-Linux/`),
  with a valid `license.txt` in the ECDAR folder.  The verifier is a 32-bit
  (i386) binary, so the system needs the 32-bit C library.  The models can also be
  opened in ECDAR's graphical editor.

* Copy of license.txt into ECDAR installation folder generated by [uppaal-leases](https://github.com/orgs/UPPAALModelChecker/discussions/274#discussioncomment-10680420).

### Files

| file | contents |
|---|---|
| `ecdar/university.xml` | Small University (Sect. 4.4): `Machine` (Fig. 5b), `Researcher` (Fig. 14a), `HalfAdm1` and `HalfAdm2` (Fig. 14b, c), `Spec` and `SpecFixed` (Fig. 13), and the machines of Fig. 11: `Impl`, `MachineP` (Machine′) and `MachinePP` (Machine″) |
| `ecdar/university.q` | queries for Example 6, Sect. 4.2, Observation 1 and `SpecFixed` |
| `ecdar/buttons.xml` | two-button example (Example 7): `ButtonSpec`, the assumption `ButtonA` (two copies, `A1` and `A2`) and the guarantee `ButtonG` (Fig. 12) |
| `ecdar/buttons.q` | queries for the assume/guarantee weakening of Example 7 |

### Running the checks

With `ECDAR` set to the ECDAR folder, for example `/opt/local/uppaal-ecdar-0.10`:

```
$ECDAR/bin-Linux/verifytga -q -s ecdar/university.xml ecdar/university.q
$ECDAR/bin-Linux/verifytga -q -s ecdar/buttons.xml ecdar/buttons.q
```

`-q` suppresses the option summary and `-s` the progress indicator.  Add `-t 0`
to see a strategy: for a refinement that fails, ECDAR prints a counter-strategy
for the attacker, that is, how to reach a state where the refinement breaks.

### Experiment 3: the Small University (Sect. 4)

Expected results of `ecdar/university.q`:

| # | query | result | claim |
|---|---|---|---|
| 1 | `specification: Machine` | satisfied | `Machine` is a specification (Fig. 5b) |
| 2 | `implementation: Impl` | satisfied | `Impl` is an implementation (Fig. 11a) |
| 3 | `refinement: Impl <= Machine` | satisfied | Example 6 |
| 4 | `refinement: MachineP <= Machine` | satisfied | Machine′ refines `Machine` (Fig. 11b) |
| 5 | `consistency: MachinePP` | **not satisfied** | Machine″ is inconsistent (Fig. 11c) |
| 6 | `consistency: Researcher` | satisfied | |
| 7 | `consistency: (HalfAdm1 && HalfAdm2)` | satisfied | the Administration as a conjunction |
| 8 | `refinement: ((HalfAdm1 && HalfAdm2) \|\| Machine \|\| Researcher) <= Spec` | **not satisfied** | Observation 1 |
| 9 | `refinement: ((HalfAdm1 && HalfAdm2) \|\| Machine \|\| Researcher) <= SpecFixed` | satisfied | the fix of Fig. 13b |

The notes `unspecified output in (Spec): coin!` (and similar) in the output of
queries 8 and 9 are expected: `Spec` and `SpecFixed` speak only about `grant` and
`patent`, and ECDAR reports the other outputs of the composition as unconstrained.
To see the counter-strategy behind Observation 1, run query 8 alone with `-t 0`.
Among its rules are the three steps of the paper.  In the initial state the
`Machine` emits free `tea` once `y >= 2`.  In state `(Researcher.Tea, ..., Spec.I)`
the `Researcher` emits `pub` once `x >= 4`.  In state `(..., HalfAdm2.D, Spec.I)`
the Administration emits `patent`, which `Spec` forbids before a `grant`.

ECDAR also needs a `Universal` location and an urgent `Inconsistent` location in
every template for its quotient construction.  These locations are unreachable
from the initial location and do not change the models' behaviour.

### Experiment 4: assume/guarantee by weakening (Example 7)

Expected results of `ecdar/buttons.q`:

| # | query | result | claim |
|---|---|---|---|
| 1 | `specification: ButtonSpec` | satisfied | |
| 2 | `consistency: A1` | satisfied | the assumption `ButtonA` |
| 3 | `consistency: ButtonG` | satisfied | the guarantee |
| 4 | `consistency: (A1 \|\| ButtonG)` | satisfied | `ButtonA ‖ ButtonG` is composable |
| 5 | `refinement: ((A1 \|\| ButtonG) \ A2) <= ButtonSpec` | satisfied | Example 7, first direction |
| 6 | `refinement: ButtonSpec <= ((A1 \|\| ButtonG) \ A2)` | satisfied | Example 7, second direction |
| 7 | `refinement: ButtonSpec <= ButtonG` | **not satisfied** | without the assumption, the guarantee is too strong |
| 8 | `refinement: ButtonG <= ButtonSpec` | satisfied | |

ECDAR 0.10 has no weakening operator `>>` in queries, so the weakening
`ButtonG >> ButtonA` is written as its definition, Eq. (17):
`(ButtonA || ButtonG) \ ButtonA`, where `\` is the quotient.  A process may occur
only once in a query, so the model instantiates the assumption twice, as `A1`
and `A2`.  The bundled ECDAR demo `demo/AGtest.xml` does the same.

## UPPAAL SMC experiment

### Requirements

* **UPPAAL 5** (its command-line verifier `verifyta`), with a valid licence.  The
  results below were obtained with UPPAAL 5.1.0-beta6.

### Files

| file | contents |
|---|---|
| `smc/university-smc.xml` | the Small University (`Machine`, `Researcher`, `Administration`), the stochastic environment `Grantee` (Fig. 15b), the complement monitor `SpecComp` of `Spec` (Fig. 15a) and the complement monitor `SpecFixedComp` of `SpecFixed` |
| `smc/university-smc.q` | a simulation that stops at the first violation, and two probability estimates |

### Experiment 5: conformance checking via simulation (Sect. 5.4)

```
verifyta -q -s -r 1 smc/university-smc.xml smc/university-smc.q
```

`-r 1` fixes the seed of the random number generator, so the results below are
reproducible.  Without `-r` the seed is taken from the clock, and the numbers
vary from run to run.

| # | query | result (seed 1) |
|---|---|---|
| 1 | `simulate [<=200; 100] {...} : 1 : (SpecComp.ERR1 \|\| SpecComp.ERR2)` | a violating run found after 3 runs |
| 2 | `Pr[<=200] (<> SpecComp.ERR1 \|\| SpecComp.ERR2)` | 186 of 404 runs violate `Spec`: probability in [0.411, 0.510] (95% CI) |
| 3 | `Pr[<=200; 100000] (<> SpecFixedComp.ERR1 \|\| SpecFixedComp.ERR2)` | 0 of 100000 runs violate `SpecFixed`: probability in [0, 3.7·10⁻⁵] (95% CI) |

The run printed by query 1 is the counterexample of the paper.  The `Machine`
emits free `tea` (`Researcher.Tea` becomes 1 at about t = 2.9), the `Researcher`
publishes (`Administration.AD` becomes 1 at about t = 8.7), and the
`Administration` files a patent without a grant (`SpecComp.ERR1` becomes 1 at
about t = 10.2).  Query 3 agrees with ECDAR (Experiment 3, query 9), but as
statistical evidence only: it bounds the probability of a violation and does not
prove its absence.  Queries 1 and 2 let UPPAAL choose the number of runs.  Query 3
fixes it at 100000 instead (about 5 seconds), because with no violation in N runs
the upper end of the 95% confidence interval is about 3.7/N.  With few runs, a
rare violation could easily go unnoticed.

As described in Sect. 5.4:

* **The Administration is a single template**, the product of `HalfAdm1` and
  `HalfAdm2` (Figs. 14b, c), with locations `AC`, `AD`, `BC` and `BD`.  The
  conjunction operator of UPPAAL ECDAR is not available in UPPAAL SMC, which is
  part of the main UPPAAL tool.
* **Exponential rates.**  UPPAAL SMC needs a rate for every location that has no
  invariant and can emit an output or take an internal edge.  `Grantee` has rate
  1:10 and location `L` of the monitors rate 1000, as in Fig. 15.  The free-tea
  location `Machine.I` has rate 1 and `Researcher.Stuck` rate 1:6; these two are
  arbitrary.  The rates affect how quickly a violation is found and the
  estimated probabilities, which is why the numbers differ from the experiment
  reported in the paper, where the first violating run was found after 26 runs.
* **The rate on `L` must not be too high.**  With a strict guard `u>20`, rates of
  10⁵ and above make UPPAAL 5.1.0-beta6 abort with a time-lock error in `L` when a
  deadline is actually missed; rates up to 10⁴ work.
