# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
"""Offline verification of the frozen pilot receipt; never invokes a model."""
import hashlib
import json
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
frozen=root/"evaluation/frozen-cli"
protocol=json.loads((frozen/"protocol.json").read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert protocol["runnerSha256"]==sha(root/"evaluation/pilot.py")
for name,digest in protocol["bindings"].items():
    assert sha(frozen/name)==digest
sys.path.insert(0,str(root/"evaluation"))
from score_recorded import decode,metrics
report=json.loads((root/"evaluation/results/final-score.json").read_bytes())
assert report["protocolSha256"]==sha(frozen/"protocol.json")
assert len(report["rows"])==16
assert metrics(report["rows"],"rule")==report["rule"]
assert metrics(report["rows"],"content")==report["rawInterface"]
assert metrics(report["rows"],"decoded")==report["decodedDiagnostic"]
for row in report["rows"]:
    assert decode(row["content"])==row["decoded"]
assert report["rule"]["correctGroundedCitation"]==16
assert report["authority"]=="NONE" and report["remoteInferenceRequests"]==0
assert decode("N:none [end of text]")=="N:none"
assert decode("N:none extra")=="N:none extra"
print("Frozen pilot protocol, 16 observations, raw/framed metrics and non-authority receipt verified; no inference")
