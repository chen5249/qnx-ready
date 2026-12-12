# Devpost submission draft — QNX Ready

**Category:** Developer Tooling & Host Tools
**Tagline:** Know whether your C/C++ project is ready for QNX 8.0 — before you install the SDP.

## Inspiration
QNX runs systems people bet their lives on, and QNX 8.0 is now free for
non-commercial use. But most teams evaluating it start from a Linux codebase,
and the real porting cost hides in Linux-only mechanisms: epoll, eventfd,
timerfd, inotify, ioctl, evdev, spidev. Those don't fail at compile time with a
helpful message — they demand redesign around QNX channels, pulses, devctl,
and resource managers. We wanted that answer in seconds, on any host, before
installing the SDP.

## What it does
QNX Ready is a dependency-free Python host tool (Windows/macOS/Linux) that:
- scans C/C++ projects for Linux-only headers/APIs and scores portability 0–100 with a grade;
- recognizes existing QNX evidence (sys/neutrino.h, ChannelCreate, MsgReceivePulse, devctl, slog2f…) and portable POSIX usage;
- gives the idiomatic QNX replacement for every blocker;
- emits text, JSON, or HTML reports and a CI gate (`--fail-under`);
- generates QNX build scaffolding: a qcc Makefile (x86_64/aarch64/armv7), a CMake toolchain using QNX_HOST/QNX_TARGET, and a working QNX 8.0 pulse/timer sample;
- checks your SDP environment with `qnx-ready doctor`.

## How we built it
Pure Python 3.10+ standard library — zero dependencies, so it runs anywhere a
developer already is. The knowledge base in `qnx_ready/analyzer.py` maps each
Linux mechanism to its QNX-native design; `qnx_ready/generator.py` emits build
files and a sample demonstrating ChannelCreate + SIGEV_PULSE_INIT +
timer_create(CLOCK_MONOTONIC) + MsgReceivePulse + slog2f — the exact pattern
that replaces timerfd/epoll on QNX.

## Challenges
Scoring fairly: repeated call sites shouldn't tank a score, so distinct
blockers are weighted by severity and existing QNX evidence earns a bonus.
Also, guidance had to be genuinely QNX-idiomatic, not "this won't compile."

## Accomplishments
A complete loop from assessment to first QNX build: scan → score → guidance →
generated Makefile/CMake/sample → deploy target for QEMU or hardware. Full
unit-test coverage of the analyzer, generator, and report renderers.

## What we learned
QNX's pulse model is the elegant answer to half of Linux's fd-based event
zoo — once you see timerfd/epoll/eventfd collapse into one channel+pulse
pattern, the port gets simpler, not just different.

## What's next
Deeper analysis (call graphs, driver ioctl inventories), QNX SDP log parsing,
and one-click QEMU image boot-and-test from the generated scaffolding.

## Built with
Python, QNX SDP 8.0 (qcc variants gcc_ntox86_64 / gcc_ntoaarch64le /
gcc_ntoarmv7le), CMake, QNX Neutrino APIs (channels, pulses, slog2).

## Evidence of QNX use
- `qnx_ready/analyzer.py`: QNX header/API knowledge base and migration guidance.
- `qnx_ready/generator.py`: qcc flags, QNX CMake toolchain, pulse/timer sample.
- `examples/qnx-app/main.c`: Neutrino channel + slog2 sample.
- Build/run: QNX 8.0, target QEMU x86_64 (or aarch64 hardware), toolchain qcc.
  See README "Build the sample on QNX 8.0".
