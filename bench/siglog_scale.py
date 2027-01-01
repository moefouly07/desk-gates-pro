"""What siglog.py costs as the log grows, on made-up records: python3 siglog_scale.py [signals ...]"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import siglog

T0 = datetime(2026, 1, 2, 15, tzinfo=timezone.utc)


def build(path, n):
    """n signals, each with one result line, as the tool writes them."""
    with open(path, "w", encoding="utf-8") as f:
        for i in range(1, n + 1):
            t = siglog.stamp(T0 + timedelta(minutes=i))
            f.write(json.dumps({"line": 2 * i - 1, "do": "signal", **t, "id": i, "symbol": "SPY", "when": t, "side": "LONG", "level": 727.64, "source": "SR Daily", "book": "SCALP",
                                "decision": "ACCEPT" if i % 2 else "REJECT", "market": "WITH", "reason": "bounced off support"}) + "\n")
            f.write(json.dumps({"line": 2 * i, "do": "update", **t, "id": i, "set": {}, "steps": ["+25" if i % 3 else "stop"]}) + "\n")


def best(work, runs=3):
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        work()
        times.append(time.perf_counter() - start)
    return min(times) * 1000


with tempfile.TemporaryDirectory() as tmp:
    print(f"{'signals':>8} {'file MB':>8} {'typed line ms':>14} {'report ms':>10} {'cold start ms':>14}")
    for n in [int(x) for x in sys.argv[1:]] or [20, 1000, 5000]:
        siglog.LOG = pathlib.Path(tmp) / f"{n}.jsonl"
        build(siglog.LOG, n)
        cold = best(lambda: subprocess.run([sys.executable, str(ROOT / "siglog.py"), "list"], env={**os.environ, "SIGLOG_FILE": str(siglog.LOG)}, capture_output=True, check=True))
        size, report = siglog.LOG.stat().st_size / 1e6, best(lambda: siglog.handle("report"))
        line = best(lambda: siglog.handle("spy l 727.64 a sr sc +m bounced off support"))
        print(f"{n:>8} {size:>8.2f} {line:>14.1f} {report:>10.1f} {cold:>14.1f}")
