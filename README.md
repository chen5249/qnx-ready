# QNX Ready

**Know whether your C/C++ project is ready for QNX 8.0 — before you install the SDP.**

QNX Ready is a dependency-free host tool for Windows, macOS, and Linux. It scans a
project for Linux-only headers and APIs, recognizes QNX-specific and portable POSIX
usage, scores the porting effort, explains the QNX-native replacement for every
blocker, and generates ready-to-use QNX build scaffolding.

Built for the **QNX Global Hackathon** (Developer Tooling & Host Tools).

## Why

Teams evaluating QNX usually start with a Linux codebase and one question:
*how hard is the port?* The expensive surprises are Linux-only mechanisms —
`epoll`, `eventfd`, `timerfd`, `inotify`, `ioctl`, evdev, spidev — whose QNX
equivalents (channels, pulses, `devctl`, resource managers) require design
changes, not just recompilation. QNX Ready surfaces those in seconds and maps
each one to the idiomatic QNX approach.

## Quick start

No installation or QNX SDP required for analysis (Python 3.10+):

```bash
git clone https://github.com/chen5249/qnx-ready.git
cd qnx-ready
python3 -m qnx_ready scan examples/linux-app
python3 -m qnx_ready scan examples/qnx-app
```

Or install the CLI:

```bash
pip install .
qnx-ready scan /path/to/your/project --format html -o report.html
qnx-ready doctor
```

Example output:

```text
QNX Ready — QNX 8.0 portability report
Score: 48/100  Grade: D
1 source files, 4 distinct portability issues, 2 high-severity blockers, 0 QNX evidence items.

Findings:
  [HIGH  ] main.c:1 sys/epoll.h
           Replace epoll with QNX pulse/event delivery or poll()/select().
  [MEDIUM] main.c:2 sys/timerfd.h
           Use POSIX timer_create()/timer_settime() with SIGEV_PULSE.
```

## Generate QNX build files

```bash
qnx-ready generate --app robot-controller --target aarch64 --out ./robot-controller
```

This writes:

- `Makefile.qnx` — `qcc -Vgcc_ntoaarch64le` build with a `deploy` target
  (scp + ssh to a QNX target or QEMU guest);
- `cmake/qnx8-toolchain.cmake` — CMake toolchain using `QNX_HOST`/`QNX_TARGET`;
- `src/main.c` — a working QNX 8.0 sample showing the idiomatic replacement
  for Linux `timerfd`/`epoll`: `ChannelCreate`, `SIGEV_PULSE_INIT`,
  `timer_create(CLOCK_MONOTONIC, …)`, `MsgReceivePulse`, and `slog2f` logging.

Targets: `x86_64` (`gcc_ntox86_64`, QEMU-friendly), `aarch64`
(`gcc_ntoaarch64le`, e.g. Raspberry Pi 5), `armv7` (`gcc_ntoarmv7le`).

## Build the sample on QNX 8.0

1. Get free QNX SDP 8.0 via
   [QNX Everywhere](https://qnx.software/en/developers/get-started/qnx-everywhere).
2. Source the environment: `source ~/qnx800/qnxsdp-env.sh`
   (path depends on your install).
3. Build and deploy:

```bash
make -f Makefile.qnx
make -f Makefile.qnx deploy TARGET_HOST=root@<qnx-target-or-qemu>
```

Expected output on the QNX target:

```text
tick 1: pulse value=0
tick 2: pulse value=0
...
tick 5: pulse value=0
```

## CI gate

```bash
qnx-ready scan . --fail-under 80   # exit code 2 when the score drops
```

## How scoring works

Distinct blockers are weighted by severity (high −18, medium −8, low −2);
existing QNX API evidence adds a small bonus. Grades: A ≥90, B ≥75, C ≥55,
D ≥35, otherwise F. The full rule set lives in
[`qnx_ready/analyzer.py`](qnx_ready/analyzer.py) and is easy to extend.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Evidence of QNX use (for reviewers)

- `qnx_ready/analyzer.py` — QNX header/API knowledge base
  (`sys/neutrino.h`, `ChannelCreate`, `MsgReceivePulse`, `devctl`, `slog2f`, …)
  and Linux→QNX migration guidance.
- `qnx_ready/generator.py` — emits `qcc` variant flags, a QNX CMake toolchain,
  and a QNX pulse/timer sample using `SIGEV_PULSE_INIT`.
- `examples/qnx-app/main.c` — QNX Neutrino channel + slog2 sample (scores 100).
- `examples/linux-app/main.c` — Linux-only sample used to demo blocker detection.

## License

MIT — see [LICENSE](LICENSE).
