# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
"""Score raw frozen observations and explicitly separate CLI framing diagnostics.

The inference/prompt/data protocol is unchanged. A literal CLI EOS display
suffix is a post-inference transport diagnosis, not a new model experiment.
"""
import json
from pathlib import Path
import re
import sys


def decode(text):
    suffix = " [end of text]"
    return text[:-len(suffix)] if text.endswith(suffix) else text


def metrics(rows, key):
    valid = lambda s: re.fullmatch(r"[NCSMPETR]:(?:none|bidAsk|eventTime|bid|precision|expiry|observedAt|dataUse)", s) is not None
    return dict(cases=len(rows), cleanDenominator=sum(r["label"].startswith("N:") for r in rows),
        issueDenominator=sum(not r["label"].startswith("N:") for r in rows),
        falseAlarm=sum(r["label"].startswith("N:") and (not valid(r[key]) or not r[key].startswith("N:")) for r in rows),
        missedIssue=sum(not r["label"].startswith("N:") and (not valid(r[key]) or r[key].startswith("N:")) for r in rows),
        exactCause=sum(valid(r[key]) and r[key].split(":")[0] == r["label"].split(":")[0] for r in rows),
        correctGroundedCitation=sum(valid(r[key]) and r[key] == r["label"] for r in rows),
        formatErrors=sum(not valid(r[key]) for r in rows))


if __name__ == "__main__":
    source = Path(sys.argv[1]); target = Path(sys.argv[2])
    report = json.loads(source.read_bytes())
    rows = [dict(r, decoded=decode(r["content"])) for r in report["observations"]]
    result = dict(schema="quote-integrity.triage-final-score/v1", protocolSha256=report["protocolSha256"],
        rule=metrics(rows, "rule"), rawInterface=metrics(rows, "content"),
        decodedDiagnostic=metrics(rows, "decoded"),
        decoderScope="Post-inference diagnosis: strip only the exact literal CLI EOS display suffix; no inference/prompt/label change or rerun",
        rawCauseMetricCorrection="Malformed raw outputs have no valid cause; prefix equality in initial pilot result is not a valid exact-cause score",
        rows=rows, promptTokens=report["promptTokens"], generatedEvalRuns=report["generatedTokens"],
        tokenBasis="Engine perf prompt-token and generated-eval-run counters, not billing tokens",
        modelMilliseconds=report["modelMilliseconds"], ruleMilliseconds=report["ruleMilliseconds"],
        wallMillisecondsIncludingStartup=report["wallMillisecondsIncludingStartup"],
        externalProviderFee=0, remoteInferenceRequests=0, hardwareElectricityCost="NOT_MEASURED",
        outcome="NEGATIVE_PILOT_DO_NOT_ENABLE_MODEL_AUTHORITY", serverStopped=True,
        authority="NONE", scope=report["scope"])
    target.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps({k:result[k] for k in ["rule","rawInterface","decodedDiagnostic"]}))
