# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
"""Independent literal controls for the integer adapter and snapshot bindings."""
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
base = json.loads((root / "fixtures" / "clean.json").read_text(encoding="utf-8"))
scaled = copy.deepcopy(base)
scaled["schema"] = "quote-integrity-scaled-v1"
row = scaled["quotes"][0]
for key, value in [("bid", "510"), ("ask", "511"), ("mark", "700")]:
    del row[key]
    row[key + "Units"] = value

def assess(name, data, expected_code, expected_error=None):
    path = work / (name + ".json")
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    output = work / name
    p = subprocess.run([str(cli), "validate", str(path), str(output)], capture_output=True, text=True, timeout=20)
    assert p.returncode == expected_code, (name, p.returncode, p.stderr)
    if expected_error:
        assert p.stderr.strip() == "Incomplete: " + expected_error, (name, p.stderr)
        assert not output.exists(), name
        return None
    report_bytes = (output / "report.json").read_bytes()
    report = json.loads(report_bytes)
    snapshot = json.loads((work / name / "snapshot.json").read_bytes())
    assert snapshot["inputSha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert snapshot["reportSha256"] == hashlib.sha256(report_bytes).hexdigest()
    assert snapshot["coreAssemblySha256"] == hashlib.sha256((cli.parent / "QuoteIntegrity.dll").read_bytes()).hexdigest()
    assert snapshot["cliAssemblySha256"] == hashlib.sha256((cli.parent / "quote-integrity.dll").read_bytes()).hexdigest()
    assert snapshot["cmp04"] == snapshot["cmp05"] == "NOT_REQUESTED_USE_VALIDATE_GATED"
    return report

decimal_report = assess("decimal", base, 0)
scaled_report = assess("scaled", scaled, 0)
assert decimal_report["rows"] == scaled_report["rows"]
assert scaled_report["rows"][0]["bidUnits"] == "510" and scaled_report["rows"][0]["midpoint"] == "5.105"
assert scaled_report["sourceSchema"] == "quote-integrity-scaled-v1"
assert decimal_report["sourceSchema"] == "quote-integrity-v1"
controls = [
    ("fraction-is-not-units", "510.0", ["BID_PRICE_FORMAT"]),
    ("exponent-is-not-units", "5e2", ["BID_PRICE_FORMAT"]),
    ("plus-is-not-units", "+510", ["BID_PRICE_FORMAT"]),
    ("missing-is-not-zero", None, ["MISSING_BID"]),
    ("overflow", "9223372036854775808", ["BID_PRICE_RANGE"]),
    ("contract-overflow", "92233720368547759", ["CONTRACT_PREMIUM_OVERFLOW"]),
    ("negative", "-1", ["NEGATIVE_BID"]),
    ("crossed", "512", ["CROSSED"]),
    ("wrong-token-type", 510, ["FIELD_TYPE", "MISSING_BID"]),
]
for name, value, reasons in controls:
    data = copy.deepcopy(scaled)
    data["quotes"][0]["bidUnits"] = value
    r = assess(name, data, 2)
    assert r["rows"][0]["reasons"] == reasons, (name, r["rows"])
print("Adapters: decimal/integer row equivalence + 9 rejection controls passed; 11 input/report/code snapshot bindings checked")

fresh = json.loads((root / "fixtures" / "instrument-freshness.json").read_bytes())
override_field = "maxAgeSecondsByInstrument"
first, second = [row["instrument"] for row in fresh["quotes"]]
result = assess("freshness-decimal", fresh, 2)
assert result["decision"] == "REJECT" and result["freshness"] == "FAIL"
assert (result["accepted"], result["quarantined"]) == (1, 1)
assert [(r["instrument"], r["effectiveMaxAgeSeconds"], r["decision"], r["reasons"]) for r in result["rows"]] == [
    (first, 29, "QUARANTINE", ["STALE"]), (second, 30, "ACCEPT", [])
]
html = (work / "freshness-decimal" / "report.html").read_text(encoding="utf-8")
assert "Instrument / effective age limit (s)" in html
assert f"{first} / 29" in html and f"{second} / 30" in html

scaled_fresh = copy.deepcopy(fresh)
scaled_fresh["schema"] = "quote-integrity-scaled-v1"
for row in scaled_fresh["quotes"]:
    for field, units in [("bid", "510"), ("ask", "511"), ("mark", None)]:
        del row[field]
        row[field + "Units"] = units
assert assess("freshness-scaled", scaled_fresh, 2)["rows"] == result["rows"]
boundary = {**fresh, override_field: {first: 30}}
assert [r["effectiveMaxAgeSeconds"] for r in assess("freshness-exact-override", boundary, 0)["rows"]] == [30, 30]
assert [r["effectiveMaxAgeSeconds"] for r in assess("freshness-empty-overrides", {**fresh, override_field: {}}, 0)["rows"]] == [30, 30]
assert all("effectiveMaxAgeSeconds" not in r and "instrument" not in r for r in decimal_report["rows"])
legacy = {k: v for k, v in fresh.items() if k != override_field}
assert [r["reasons"] for r in assess("freshness-legacy-identity", legacy, 2)["rows"]] == [[], ["INSTRUMENT_MISMATCH"]]

bad_overrides = [None, [], {first: -1}, {first: 604801}, {first: 29.5}, {first: "29"},
                 {first: True}, {first.lower(): 29}, {"UNKNOWN": 29}]
for i, value in enumerate(bad_overrides):
    assess(f"freshness-invalid-{i}", {**fresh, override_field: value}, 1, "AGE_OVERRIDE")
duplicate = json.dumps(fresh).replace(f'"{first}": 29', f'"{first}": 29, "{first}": 60', 1)
assess("freshness-duplicate", duplicate, 1, "DUPLICATE_PROPERTY")
print("Instrument freshness: 5 CLI comparisons, 10 malformed-map refusals, and legacy report fields checked")
