"""Static portability analysis for C/C++ projects targeting QNX 8.0.

The analyzer is intentionally dependency-free so it can run on any
Windows, macOS, or Linux development host before QNX SDP is installed.
It identifies Linux-only headers/APIs, recognizes QNX-specific APIs,
scores porting effort, and emits concrete migration guidance.
"""
from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable

SOURCE_SUFFIXES = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"}
SKIP_DIRS = {".git", "build", "out", "node_modules", "__pycache__", ".venv"}

# header -> (severity, guidance)
LINUX_HEADERS = {
    "sys/epoll.h": ("high", "Replace epoll with QNX pulse/event delivery or poll()/select()."),
    "sys/eventfd.h": ("high", "Use a QNX channel/pulse or a pipe instead of eventfd."),
    "sys/signalfd.h": ("high", "Use sigwaitinfo() or QNX pulse delivery instead of signalfd."),
    "sys/timerfd.h": ("medium", "Use POSIX timer_create()/timer_settime() with SIGEV_PULSE."),
    "sys/inotify.h": ("high", "QNX has no inotify; poll metadata or redesign around resource-manager events."),
    "linux/input.h": ("high", "Use the QNX HID/input stack instead of Linux evdev headers."),
    "linux/i2c-dev.h": ("high", "Use the QNX I2C resource-manager interface (devctl) instead of i2c-dev."),
    "linux/spi/spidev.h": ("high", "Use the QNX SPI resource-manager interface instead of spidev."),
    "sys/ioctl.h": ("medium", "Audit every ioctl: QNX drivers normally expose devctl() commands."),
    "aio.h": ("low", "POSIX AIO exists on QNX; verify operation codes and link requirements."),
    "mqueue.h": ("low", "POSIX message queues are available; QNX pulses may give lower latency."),
}

LINUX_APIS = {
    "epoll_create": ("high", "Redesign event loop around MsgReceivePulse()/poll()."),
    "epoll_create1": ("high", "Redesign event loop around MsgReceivePulse()/poll()."),
    "epoll_ctl": ("high", "Redesign event loop around MsgReceivePulse()/poll()."),
    "epoll_wait": ("high", "Redesign event loop around MsgReceivePulse()/poll()."),
    "eventfd": ("high", "Replace with a QNX channel and pulse."),
    "signalfd": ("high", "Replace with sigwaitinfo() or pulse delivery."),
    "timerfd_create": ("medium", "Replace with timer_create() and SIGEV_PULSE."),
    "inotify_init": ("high", "No direct QNX equivalent; redesign file-change notification."),
    "ioctl": ("medium", "Check whether the target QNX driver expects devctl() instead."),
    "gettid": ("medium", "Use pthread_self() or QNX thread IDs where appropriate."),
    "prctl": ("medium", "Linux prctl has no QNX equivalent; use pthread naming/attributes."),
    "sched_setaffinity": ("medium", "Review QNX runmask/thread affinity APIs for CPU binding."),
    "clone": ("high", "Use pthread_create(); QNX does not provide Linux clone semantics."),
    "futex": ("high", "Use pthread mutex/condition variables or QNX sync primitives."),
}

QNX_HEADERS = {
    "sys/neutrino.h": "QNX Neutrino kernel API",
    "sys/dispatch.h": "QNX dispatch/resource-manager API",
    "sys/iofunc.h": "QNX resource-manager iofunc API",
    "sys/resmgr.h": "QNX resource-manager API",
    "sys/slog2.h": "QNX slog2 logging",
    "sys/procmgr.h": "QNX process manager API",
    "hw/inout.h": "QNX hardware I/O API",
    "devctl.h": "QNX devctl API",
}

QNX_APIS = {
    "ChannelCreate", "ConnectAttach", "MsgSend", "MsgReceive", "MsgReply",
    "MsgSendPulse", "MsgReceivePulse", "TimerCreate", "devctl", "slog2f",
    "procmgr_ability", "ThreadCtl", "InterruptAttach", "InterruptWait",
}

POSIX_HINTS = {
    "pthread_create": "POSIX threads are supported by QNX.",
    "clock_gettime": "Use CLOCK_MONOTONIC for deadline calculations on QNX.",
    "timer_create": "Can deliver SIGEV_PULSE on QNX for real-time timers.",
    "mmap": "Supported; check MAP_PHYS/typed-memory needs for device memory.",
    "shm_open": "POSIX shared memory is supported by QNX.",
}

INCLUDE_RE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', re.M)
CALL_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(")


@dataclass
class Finding:
    file: str
    line: int
    kind: str
    symbol: str
    severity: str
    guidance: str


@dataclass
class Report:
    root: str
    files_scanned: int = 0
    lines_scanned: int = 0
    findings: list[Finding] = field(default_factory=list)
    qnx_evidence: list[str] = field(default_factory=list)
    posix_evidence: list[str] = field(default_factory=list)
    score: int = 100
    grade: str = "A"
    summary: str = ""

    def to_dict(self):
        data = asdict(self)
        return data


def iter_sources(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if path.suffix.lower() in SOURCE_SUFFIXES:
                yield path


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def analyze(root: str | Path) -> Report:
    root_path = Path(root).expanduser().resolve()
    if not root_path.exists():
        raise FileNotFoundError(f"path does not exist: {root_path}")
    report = Report(root=str(root_path))
    qnx_seen: set[str] = set()
    posix_seen: set[str] = set()

    files = [root_path] if root_path.is_file() else list(iter_sources(root_path))
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        report.files_scanned += 1
        report.lines_scanned += text.count("\n") + 1
        rel = str(path.relative_to(root_path)) if root_path.is_dir() else path.name

        for match in INCLUDE_RE.finditer(text):
            header = match.group(1)
            if header in LINUX_HEADERS:
                severity, guidance = LINUX_HEADERS[header]
                report.findings.append(Finding(rel, line_number(text, match.start()),
                    "linux-header", header, severity, guidance))
            if header in QNX_HEADERS:
                qnx_seen.add(f"{header} ({QNX_HEADERS[header]}) in {rel}")

        for match in CALL_RE.finditer(text):
            symbol = match.group(1)
            if symbol in LINUX_APIS:
                severity, guidance = LINUX_APIS[symbol]
                report.findings.append(Finding(rel, line_number(text, match.start()),
                    "linux-api", symbol, severity, guidance))
            if symbol in QNX_APIS:
                qnx_seen.add(f"{symbol}() in {rel}")
            if symbol in POSIX_HINTS:
                posix_seen.add(f"{symbol}(): {POSIX_HINTS[symbol]}")

    # De-duplicate identical findings while preserving order.
    unique, seen = [], set()
    for item in report.findings:
        key = (item.file, item.line, item.kind, item.symbol)
        if key not in seen:
            seen.add(key); unique.append(item)
    report.findings = unique
    report.qnx_evidence = sorted(qnx_seen)
    report.posix_evidence = sorted(posix_seen)

    penalty = {"high": 18, "medium": 8, "low": 2}
    # Repeated call sites matter less than distinct blockers.
    distinct = {(f.kind, f.symbol): f.severity for f in report.findings}
    report.score = max(0, 100 - sum(penalty[s] for s in distinct.values()))
    if report.qnx_evidence:
        report.score = min(100, report.score + 5)
    report.grade = ("A" if report.score >= 90 else "B" if report.score >= 75
                    else "C" if report.score >= 55 else "D" if report.score >= 35 else "F")
    blockers = sum(1 for s in distinct.values() if s == "high")
    report.summary = (
        f"{report.files_scanned} source files, {len(distinct)} distinct portability issues, "
        f"{blockers} high-severity blockers, {len(report.qnx_evidence)} QNX evidence items."
    )
    return report
