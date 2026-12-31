# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
"""Literal offline controls for independent quote and trade clocks."""
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cli = Path(sys.argv[1]).resolve()
work = Path(sys.argv[2]).resolve()
work.mkdir(parents=True, exist_ok=False)
base = json.loads((root / "fixtures/observations.json").read_bytes())
results = []

def run(name, data, code, decision=None, freshness=None, error=None):
    path = work / (name + ".json")
    path.write_text(json.dumps(data), encoding="utf-8")
    out = work / name
    proc = subprocess.run([str(cli), "validate-observations", str(path), str(out)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == code, (name, proc.stderr)
    if error:
        assert error in proc.stderr and not out.exists(), (name, proc.stderr)
    else:
        raw = (out / "report.json").read_bytes()
        report = json.loads(raw)
        assert report["decision"] == decision and report["quoteFreshness"] == freshness, (name, report)
        assert report["inputSha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
        snap = json.loads((out / "snapshot.json").read_bytes())
        assert snap["reportSha256"] == hashlib.sha256(raw).hexdigest()
        html = (out / "report.html").read_text(encoding="utf-8")
        assert report["inputSha256"] in html and "Independent trade bars" in html
        assert not (out / "INCOMPLETE").exists()
        if report["quotes"] is None:
            assert report["quoteSnapshot"] is None and "midpoint" not in raw.decode()
        else:
            assert report["quotes"]["rows"][0]["midpoint"] == "5.105"
        if name == "escaped-source":
            assert ("&lt;script&gt;" in html or "\\u003Cscript\\u003E" in html) and "<script>" not in html
        if name in ("unmatched-instrument", "unknown-symbol"):
            assert report["tradeBars"][0]["quoteFreshness"] == "UNKNOWN"
        else:
            assert report["tradeBars"][0]["quoteFreshness"] == freshness
    results.append(dict(case=name, expectedExit=code, actualExit=proc.returncode))

run("zero-volume-fresh", base, 0, "ADMIT_PROFILE", "PASS")
positive = copy.deepcopy(base)
positive["tradeBars"][0]["volume"] = "99"
positive["quoteSnapshot"]["quotes"][0]["eventTime"] = "2026-11-20T11:58:59Z"
run("positive-volume-stale", positive, 2, "REJECT", "FAIL")
missing = copy.deepcopy(base)
missing["quoteSnapshot"] = None
run("bar-without-quote", missing, 2, "HOLD", "UNKNOWN")
for age, code in [(60, 0), (59, 2)]:
    data = copy.deepcopy(base)
    data["quoteSnapshot"]["maxAgeSecondsByInstrument"] = {"SYNTH-20261130-C-100": age}
    data["quoteSnapshot"]["quotes"][0]["eventTime"] = "2026-11-20T11:59:00Z"
    run("age-limit-" + str(age), data, code, "ADMIT_PROFILE" if code == 0 else "REJECT", "PASS" if code == 0 else "FAIL")
for name, field, value in [
    ("future-bar", "observedAt", "2026-11-20T12:00:01Z"),
    ("bar-order", "startTime", "2026-11-20T12:00:00Z"),
    ("unknown-symbol", "instrument", "OTHER"),
    ("wrong-currency", "currency", "EUR"),
    ("bad-ohlc", "low", "8.00"),
    ("negative-volume", "volume", "-1"),
    ("bar-unknown-rights", "dataUse", "unknown"),
]:
    data = copy.deepcopy(base)
    data["tradeBars"][0][field] = value
    run(name, data, 2, "REJECT", "PASS")
data = copy.deepcopy(base)
data["tradeBars"][0]["instrument"] = "SYNTH-20261130-C-110"
run("unmatched-instrument", data, 2, "HOLD", "PASS")
data = copy.deepcopy(base)
data["quoteSnapshot"]["asOf"] = "2026-11-20T12:00:01Z"
run("cutoff-mismatch", data, 1, error="QUOTE_CUTOFF_MISMATCH")
data = copy.deepcopy(base)
data["quoteSnapshot"]["dataUse"] = "unknown"
run("quote-unknown-rights", data, 2, "HOLD", "PASS")
data = copy.deepcopy(base)
data["quoteSnapshot"]["quotes"][0]["observedAt"] = "2026-11-20T12:00:01Z"
run("future-quote", data, 2, "REJECT", "FAIL")
data = copy.deepcopy(base)
del data["tradeBars"][0]["endTime"]
run("missing-bar-field", data, 1, error="OBSERVATION_FIELDS")
data = copy.deepcopy(base)
data["tradeBars"][0]["source"] = "<script>"
run("escaped-source", data, 0, "ADMIT_PROFILE", "PASS")
data = copy.deepcopy(base)
data["tradeBars"][0]["startTime"] = "2026-11-20T11:00:00Z"
data["tradeBars"][0]["endTime"] = "2026-11-20T11:01:00Z"
run("independent-old-bar-clock", data, 0, "ADMIT_PROFILE", "PASS")
(work / "results.json").write_text(json.dumps(results, indent=2) + "\n")
print(f"Independent trade bars and quotes: {len(results)} controls passed")
