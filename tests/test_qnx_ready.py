import json
import tempfile
import unittest
from pathlib import Path

from qnx_ready.analyzer import analyze
from qnx_ready.generator import generate
from qnx_ready.report import render_html, render_json

ROOT = Path(__file__).resolve().parents[1]

class AnalyzerTests(unittest.TestCase):
    def test_linux_blockers_lower_score(self):
        report = analyze(ROOT / "examples" / "linux-app")
        symbols = {f.symbol for f in report.findings}
        self.assertIn("sys/epoll.h", symbols)
        self.assertIn("epoll_create1", symbols)
        self.assertLess(report.score, 75)

    def test_qnx_evidence_detected(self):
        report = analyze(ROOT / "examples" / "qnx-app")
        self.assertEqual(report.score, 100)
        self.assertTrue(any("ChannelCreate" in x for x in report.qnx_evidence))

    def test_reports_render(self):
        report = analyze(ROOT / "examples" / "linux-app")
        self.assertEqual(json.loads(render_json(report))["grade"], report.grade)
        self.assertIn("QNX Ready", render_html(report))

class GeneratorTests(unittest.TestCase):
    def test_generate_aarch64(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = generate(tmp, "robot controller", "aarch64")
            names = {p.name for p in written}
            self.assertEqual(names, {"Makefile.qnx", "qnx8-toolchain.cmake", "main.c"})
            makefile = (Path(tmp) / "Makefile.qnx").read_text()
            self.assertIn("gcc_ntoaarch64le", makefile)
            sample = (Path(tmp) / "src" / "main.c").read_text()
            self.assertIn("MsgReceivePulse", sample)
            self.assertIn("SIGEV_PULSE_INIT", sample)

if __name__ == "__main__":
    unittest.main()
