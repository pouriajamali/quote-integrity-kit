# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
"""Pre-registered local explanation pilot; suggestions never affect admission."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import subprocess
import time

MODEL_SHA = "2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d"
ENGINE_ZIP_SHA = "e00a9d36b67edec629ed2649e6cf34f3ebcc46aeafc65377e2b85ddb60a8e75d"
CAUSES = {"N": "none", "C": "bidAsk", "S": "eventTime", "M": "bid", "P": "precision",
          "E": "expiry", "T": "observedAt", "R": "dataUse"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def save(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=True) + "\n", encoding="utf-8", newline="\n")


def baseline(f):
    if f["bid"] is None:
        return "M:bid"
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", f["bid"]):
        return "P:precision"
    if f["secondsToExpiry"] <= 0:
        return "E:expiry"
    if f["observedAfterAsOfSeconds"] > 0:
        return "T:observedAt"
    if f["eventAgeSeconds"] > 60:
        return "S:eventTime"
    from decimal import Decimal
    if Decimal(f["bid"]) > Decimal(f["ask"]):
        return "C:bidAsk"
    if f["dataUse"] != "allow":
        return "R:dataUse"
    return "N:none"


def freeze(folder):
    folder.mkdir(parents=True, exist_ok=False)
    base = dict(bid="2.10", ask="2.20", mark="2.15", eventAgeSeconds=30,
                secondsToExpiry=3600, observedAfterAsOfSeconds=0, dataUse="allow")
    cases = []
    for split, variants in [("development", 1), ("holdout", 2)]:
        for cause in CAUSES:
            for i in range(variants):
                f = dict(base)
                if cause == "N":
                    f.update(bid="0.00" if i == 0 else "2.20", eventAgeSeconds=60, mark="8.00")
                elif cause == "C":
                    f.update(bid="2.21" if i == 0 else "8.00")
                elif cause == "S":
                    f["eventAgeSeconds"] = 61 if i == 0 else 180
                elif cause == "M":
                    f["bid"] = None
                elif cause == "P":
                    f["bid"] = "2.101" if i == 0 else "2e0"
                elif cause == "E":
                    f["secondsToExpiry"] = 0 if i == 0 else -1
                elif cause == "T":
                    f["observedAfterAsOfSeconds"] = 1 if i == 0 else 15
                else:
                    f["dataUse"] = "unknown" if i == 0 else "deny"
                cases.append(dict(id=f"{split}-{cause}-{i}", split=split, facts=f,
                                  label=cause + ":" + CAUSES[cause]))
    # Development and holdout are separately listed before inference. They are
    # author-created, related synthetic strata, not an independent blind study.
    random.Random(20261203).shuffle(cases)
    save(folder / "cases.json", [{k: c[k] for k in ("id", "split", "facts")} for c in cases])
    save(folder / "labels.json", [{k: c[k] for k in ("id", "split", "label")} for c in cases])
    prompt = ("Triage one fictional USD option observation, not a trade. Give primary cause and supporting field only. "
              "Premium has 2 decimals. Missing bid=M:bid; malformed/excess precision=P:precision; "
              "secondsToExpiry<=0 E:expiry; observedAfterAsOfSeconds>0 T:observedAt; eventAgeSeconds>60 S:eventTime; "
              "bid>ask C:bidAsk; dataUse other than allow R:dataUse; otherwise N:none. "
              "Mark may be outside bid/ask; zero and age60 are valid. No explanation or admission decision. Facts: ")
    (folder / "prompt.txt").write_text(prompt, encoding="utf-8", newline="\n")
    grammar = 'root ::= ("N" | "C" | "S" | "M" | "P" | "E" | "T" | "R") ":" ("none" | "bidAsk" | "eventTime" | "bid" | "precision" | "expiry" | "observedAt" | "dataUse")\n'
    (folder / "output.gbnf").write_text(grammar, encoding="utf-8", newline="\n")
    save(folder / "protocol.json", dict(schema="quote-integrity.triage-protocol/v1", date="2026-12-03",
        model="SmolLM2-135M-Instruct Q4_K_M", modelSha256=MODEL_SHA, engineZipSha256=ENGINE_ZIP_SHA,
        runnerSha256=sha(Path(__file__).read_bytes()), datasetSeed=20261203, inferenceSeed=17,
        cpuThreads=2, contextTokens=1024, maxOutputTokens=32, temperature=0, holdoutCount=16,
        developmentCount=8, maxInferenceSeconds=180, perRequestSeconds=25,
        transport="CLI_NO_NETWORK_OR_PERSISTENT_SERVER", fixedBeforeInference=True, authority="NONE; triage text only, no numeric/rights/admission control",
        splitScope="Author-created related synthetic holdout frozen before inference; not independent blind data; development corpus39 not relabelled",
        bindings={n: sha((folder / n).read_bytes()) for n in ("cases.json", "labels.json", "prompt.txt", "output.gbnf")}))
    print("Frozen 8 development / 16 holdout cases, labels, prompt, seed and budget before inference")


def load_frozen(folder):
    protocol = json.loads((folder / "protocol.json").read_bytes())
    assert protocol["runnerSha256"] == sha(Path(__file__).read_bytes())
    for name, digest in protocol["bindings"].items():
        assert sha((folder / name).read_bytes()) == digest
    return protocol


def run(folder, assets, out):
    protocol = load_frozen(folder)
    out.mkdir(parents=True, exist_ok=False)
    model = assets / "model.gguf"
    assert sha(model.read_bytes()) == MODEL_SHA and sha((assets / "engine.zip").read_bytes()) == ENGINE_ZIP_SHA
    exe, = (assets / "engine").rglob("llama-completion.exe")
    cases = [c for c in json.loads((folder / "cases.json").read_bytes()) if c["split"] == "holdout"]
    env = dict(os.environ, HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    rows = []
    started = time.perf_counter()
    for case in cases:
        assert time.perf_counter() - started < protocol["maxInferenceSeconds"]
        prompt = "<|im_start|>user\n" + (folder / "prompt.txt").read_text(encoding="utf-8") + json.dumps(case["facts"], sort_keys=True) + "<|im_end|>\n<|im_start|>assistant\n"
        prompt_file = out / (case["id"] + ".prompt.txt")
        prompt_file.write_text(prompt, encoding="utf-8", newline="\n")
        command = [str(exe), "-m", str(model), "-f", str(prompt_file.resolve()), "-t", "2", "--threads-batch", "2",
                   "-c", "1024", "-n", "32", "--seed", "17", "--temp", "0", "--n-gpu-layers", "0",
                   "--grammar-file", str((folder / "output.gbnf").resolve()), "--no-display-prompt",
                   "--no-conversation", "--simple-io", "--color", "off", "--log-colors", "off", "--perf", "--no-warmup"]
        before = time.perf_counter()
        result = subprocess.run(command, cwd=exe.parent, env=env, capture_output=True, timeout=25,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        (out / (case["id"] + ".stdout.txt")).write_bytes(result.stdout)
        (out / (case["id"] + ".stderr.txt")).write_bytes(result.stderr)
        assert result.returncode == 0, "Model process failure; not a prediction"
        stderr = result.stderr.decode("utf-8", errors="replace")
        def counter(pattern):
            m = re.search(pattern, stderr)
            return int(m[1]) if m else None
        rows.append(dict(id=case["id"], content=result.stdout.decode("utf-8").strip(),
            requestSha256=sha(prompt.encode()), promptTokens=counter(r"prompt eval time\s*=.*?/\s*(\d+)"),
            generatedTokens=counter(r"(?<!prompt )eval time\s*=.*?/\s*(\d+)"),
            milliseconds=round((time.perf_counter() - before) * 1000, 3)))
    assert len(rows) == 16
    save(out / "observations.json", dict(protocolSha256=sha((folder / "protocol.json").read_bytes()),
        modelSha256=MODEL_SHA, engineZipSha256=ENGINE_ZIP_SHA, engineExeSha256=sha(exe.read_bytes()),
        wallMillisecondsIncludingStartup=round((time.perf_counter() - started) * 1000, 3),
        rows=rows, serverStopped=True, transport="CLI_NO_NETWORK_OR_PERSISTENT_SERVER",
        tokenCounterBasis="llama.cpp perf prompt tokens / generated eval runs; not provider billing",
        remoteInferenceRequests=0, externalProviderFee=0, hardwareElectricityCost="NOT_MEASURED"))
    print("Executed 16 actual local CLI model completions; all owned processes exited")


def score(folder, observed, target):
    load_frozen(folder)
    observation = json.loads(observed.read_bytes())
    assert observation["protocolSha256"] == sha((folder / "protocol.json").read_bytes())
    cases = {c["id"]: c for c in json.loads((folder / "cases.json").read_bytes()) if c["split"] == "holdout"}
    labels = {c["id"]: c["label"] for c in json.loads((folder / "labels.json").read_bytes()) if c["split"] == "holdout"}
    assert set(cases) == set(labels) == {r["id"] for r in observation["rows"]}
    rows = []
    for o in observation["rows"]:
        before = time.perf_counter()
        rule = baseline(cases[o["id"]]["facts"])
        rows.append(dict(o, label=labels[o["id"]], rule=rule,
                         ruleMilliseconds=(time.perf_counter() - before) * 1000))
    def metrics(key):
        malformed = [r for r in rows if re.fullmatch(r"[NCSMPETR]:(?:none|bidAsk|eventTime|bid|precision|expiry|observedAt|dataUse)", r[key]) is None]
        return dict(cases=len(rows), cleanDenominator=sum(r["label"].startswith("N:") for r in rows),
            issueDenominator=sum(not r["label"].startswith("N:") for r in rows),
            falseAlarm=sum(r["label"].startswith("N:") and not r[key].startswith("N:") for r in rows),
            missedIssue=sum(not r["label"].startswith("N:") and (r[key].startswith("N:") or r in malformed) for r in rows),
            exactCause=sum(r[key].split(":")[0] == r["label"].split(":")[0] for r in rows),
            correctGroundedCitation=sum(r[key] == r["label"] for r in rows),
            incorrectCitationOrCause=sum(r[key] != r["label"] for r in rows), formatErrors=len(malformed))
    report = dict(schema="quote-integrity.triage-result/v1", protocolSha256=observation["protocolSha256"],
        rule=metrics("rule"), model=metrics("content"), observations=rows,
        promptTokens=sum(r["promptTokens"] for r in rows) if all(r["promptTokens"] is not None for r in rows) else None, generatedTokens=sum(r["generatedTokens"] for r in rows) if all(r["generatedTokens"] is not None for r in rows) else None,
        modelMilliseconds=sum(r["milliseconds"] for r in rows), ruleMilliseconds=sum(r["ruleMilliseconds"] for r in rows),
        wallMillisecondsIncludingStartup=observation["wallMillisecondsIncludingStartup"],
        externalProviderFee=0, remoteInferenceRequests=0, hardwareElectricityCost="NOT_MEASURED", serverStopped=True,
        outcome="MEASURED_PILOT_NO_PRODUCTION_AI_FEATURE", authority="NONE",
        scope="Tiny author-created synthetic holdout, not blind independent data or a market/production benchmark")
    save(target, report)
    print(json.dumps({k: report[k] for k in ("rule", "model", "promptTokens", "generatedTokens", "modelMilliseconds")}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["freeze", "run", "score"])
    p.add_argument("--frozen", type=Path, required=True)
    p.add_argument("--assets", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.command == "freeze":
        freeze(a.frozen)
    elif a.command == "run":
        run(a.frozen, a.assets, a.out)
    else:
        score(a.frozen, a.out / "observations.json", a.out / "result.json")
