# Demo video script (< 3 minutes, English, screen recording)

Record terminal at 1080p, large font. No copyrighted music. Upload public to YouTube.

**0:00–0:15 — Hook**
"QNX 8.0 is free now. But if your code comes from Linux, how hard is the port?
QNX Ready answers that in seconds — before you install the SDP."
Show repo README title.

**0:15–0:50 — Scan a Linux app**
Run: `python3 -m qnx_ready scan examples/linux-app`
Narrate score/grade and blockers: epoll and timerfd are high/medium severity,
each with the QNX-native replacement (pulses, SIGEV_PULSE).

**0:50–1:20 — Scan a QNX app**
Run: `python3 -m qnx_ready scan examples/qnx-app`
Score 100; point at QNX evidence: sys/neutrino.h, ChannelCreate, slog2f.
Open the HTML report briefly:
`python3 -m qnx_ready scan examples/linux-app --format html -o report.html`

**1:20–2:10 — Generate build scaffolding**
Run: `python3 -m qnx_ready generate --app robot-controller --target aarch64 --out /tmp/robot`
Show Makefile.qnx (qcc -Vgcc_ntoaarch64le), cmake toolchain, and src/main.c:
ChannelCreate, SIGEV_PULSE_INIT, MsgReceivePulse — "this is the idiomatic
replacement for timerfd plus epoll."

**2:10–2:40 — Doctor + CI**
Run `python3 -m qnx_ready doctor` and mention `--fail-under` CI gate.
If QNX SDP/QEMU is available, show the sample built with qcc and the five
"tick" lines on the QNX target; otherwise show the exact build commands from
the README and state target/toolchain (QNX 8.0, QEMU x86_64, qcc).

**2:40–2:55 — Close**
"Scan, score, guidance, generated build files — QNX Ready turns 'can we port
to QNX?' into a number and a next step. Link in the description."
