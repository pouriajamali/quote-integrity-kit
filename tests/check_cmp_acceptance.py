# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
"""G5-owned tests of its actual CLI and independently declared option report.

Requires a locally published G5 apphost and the unchanged pinned G1 handoff.
Never runs a G1 consumer wrapper or treats chain rows as option quotes.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")


def literal_quote_report(raw, unknown_rights=False):
    # Literal values derived from PROFILE.md, NOT a call to Evaluator or a
    # baseline CLI output. Only the original input-byte digest is calculated.
    return {
        "schema": "quote-integrity-report-v2", "profile": "synthetic-european-call-v1",
        "sourceSchema": "quote-integrity-v1", "inputSha256": sha(raw), "sourceKind": "ORIGINAL_SYNTHETIC",
        "asOf": "2026-11-20T12:00:00Z", "decision": "HOLD" if unknown_rights else "ADMIT_PROFILE",
        "rowQuality": "PASS", "coverage": "PASS", "freshness": "PASS",
        "useDeclaration": "UNKNOWN" if unknown_rights else "DECLARED_ALLOW", "accepted": 1,
        "quarantined": 0, "coverageReasons": [],
        "rows": [{"ordinal": 1, "id": "q1", "decision": "ACCEPT", "reasons": [],
                  "bidUnits": "510", "askUnits": "511", "markUnits": "700", "midpoint": "5.105",
                  "bidContractCents": "51000", "askContractCents": "51100"}],
        "limits": ["DECLARED_CONTEXT_ONLY", "DECLARED_SET_COVERAGE_ONLY", "SOURCE_AUTHENTICITY_NOT_PROVEN",
                   "LEGAL_RIGHTS_NOT_PROVEN", "FILL_NOT_PROVEN", "NO_PRICING_MODEL_VALIDATION"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--handoff")
    inputs.add_argument("--portable-inputs")
    parser.add_argument("--work", required=True)
    opt = parser.parse_args()
    cli = Path(opt.cli).resolve()
    handoff = Path(opt.handoff or opt.portable_inputs).resolve()
    work = Path(opt.work).resolve()
    work.mkdir(parents=True, exist_ok=False)
    handoff_raw = (handoff / ("handoff.json" if opt.handoff else "producer-inputs.json")).read_bytes()
    inventory = json.loads(handoff_raw)
    if opt.handoff:
        assert sha(handoff_raw) == "79becf5a3bd8380833e8c9898df4bb632d14b7398edd09adfd2dac3a6d38dc1f"
    else:
        assert inventory["schema"] == "quote-integrity.producer-inputs/v1"
        assert inventory["originalHandoffSha256"] == "79becf5a3bd8380833e8c9898df4bb632d14b7398edd09adfd2dac3a6d38dc1f"
    for f in inventory["files"]:
        raw = (handoff / f["path"]).read_bytes()
        assert sha(raw) == f["sha256"] and len(raw) == f["bytes"]
    archive = handoff / "timeleak-offline-1.1.0.zip"
    import zipfile
    with zipfile.ZipFile(archive) as z:
        recipe_raw = z.read("timeleak/fixtures/pipeline.recipe.json")
    recipe = json.loads(recipe_raw)
    raw = (ROOT / "fixtures" / "clean.json").read_bytes()
    option = work / "option.json"
    option.write_bytes(raw)
    original = json.loads(raw)
    code = {"cliAssemblySha256": sha((cli.parent / "quote-integrity.dll").read_bytes()),
            "coreAssemblySha256": sha((cli.parent / "QuoteIntegrity.dll").read_bytes()),
            "consumerSha256": sha((cli.parent / "integration" / "quote_evidence.py").read_bytes()),
            "nativeHostSha256": sha(cli.read_bytes())}
    profile_digest = sha((cli.parent / "profiles" / "synthetic-european-call-v1.json").read_bytes())
    context_base = {
        "schema": "quote-integrity.evaluation-context/v1", "purpose": "offline-synthetic-quote-analysis",
        "quote": {"inputSha256": sha(raw),
                  "configSha256": sha(canonical({k: original[k] for k in ("schema", "profile", "asOf", "maxAgeSeconds", "expectedIds", "dataUse")})),
                  "sourceSchema": "quote-integrity-v1", "profile": "synthetic-european-call-v1",
                  "asOf": "2026-11-20T12:00:00Z", "instrument": "SYNTH-20261130-C-100", "currency": "USD", "venue": "FICTIONAL",
                  # .NET's declared platform indentation newline, plus the
                  # CLI's final LF. Hash raw bytes, never normalized output.
                  "expectedReportSha256": sha((json.dumps(literal_quote_report(raw), indent=2).replace("\n", os.linesep) + "\n").encode("utf-8"))},
        "code": code, "optionProfileSha256": profile_digest,
        "cmp04": {"recipePath": "fixtures/pipeline.recipe.json", "recipeSha256": sha(recipe_raw),
                  "manifestContract": {"id": "urn:timeleak:manifest:v1", "sha256": "145ae4bf34b173f38284486de8f4f937a8e7b246a3911e9bd0d7fca0413d8a83"},
                  "temporal": recipe["temporal"], "outputSha256": recipe["expectedOutputSha256"]}}
    results = []

    def context_for(case):
        data = copy.deepcopy(context_base)
        folder = handoff / "admission" / case
        data["cmp05"] = {"relation": "SEPARATE_AUXILIARY_DATASET_GATE_NO_OPTION_MAPPING",
                         "datasetSha256": sha((folder / "data.jsonl").read_bytes()),
                         "profileRawSha256": sha((folder / "profile.json").read_bytes()),
                         "expectedReportSha256": sha((folder / "expected-assessment.json").read_bytes()),
                         "profileId": "synthetic-chain-ticks/v1", "policyVersion": "1.0.0"}
        return data

    def run(name, cmp04="valid", cmp05="valid", expected_code=0, reason=None,
            mutation=None, ack=True, input_path=None, case_override=None, archive_path=None,
            native_expected=False, expected_report=None):
        context = context_for(cmp05)
        if mutation:
            mutation(context)
        context_path = work / (name + "-context.json")
        context_path.write_bytes(canonical(context))
        output = work / name
        args = [str(cli), "validate-gated", "--python", sys.executable,
                "--input", str(input_path or option), "--context", str(context_path),
                "--cmp04-run", str(handoff / "evidence" / cmp04),
                "--cmp05-case", str(case_override or handoff / "admission" / cmp05),
                "--kit-zip", str(archive_path or archive), "--output", str(output)]
        if ack:
            args.append("--ack-declaration")
        p = subprocess.run(args, capture_output=True, text=True, timeout=120)
        receipt = json.loads((output / "gate-receipt.json").read_bytes())
        assert p.returncode == expected_code, (name, p.returncode, p.stdout, p.stderr, receipt)
        if reason:
            assert receipt["reason"] == reason, (name, receipt)
        if expected_code == 0 or native_expected:
            assert receipt["complete"] is True and receipt["outcome"] == ("ADMIT_EVALUATION" if expected_code == 0 else "QUOTE_HOLD_OR_REJECT")
            assert receipt["downstreamStarted"] and receipt["nativeInvocations"] == 1
            assert receipt["cmp04"]["verification"]["status"] == receipt["cmp04"]["reproduction"]["status"] == "MATCH"
            assert receipt["cmp05"]["outcome"] == "ADMIT"
            assert set(receipt["cmp05"]["axes"]) == {"rowQuality", "coverage", "freshness", "provenance", "useLicense"}
            assert receipt["cmp05"]["unproven"] == ["legal-rights", "identity", "authenticity", "external-chain-completeness", "finality", "actual-source-freshness"]
            report = json.loads((output / "quote" / "report.json").read_bytes())
            if expected_report is None:
                expected_report = literal_quote_report((input_path or option).read_bytes(), unknown_rights=native_expected)
            assert report == expected_report
            assert receipt["nativeReportSha256"] == context["quote"]["expectedReportSha256"]
        else:
            assert receipt["nativeInvocationAttempts"] == receipt["nativeInvocations"] == 0 and not receipt["downstreamStarted"], (name, receipt)
            assert not (output / "quote").exists() and not (output / "captured-option.json").exists()
        results.append({"case": name, "exit": p.returncode, "outcome": receipt["outcome"],
                        "reason": receipt.get("reason"), "nativeInvocations": receipt["nativeInvocations"],
                        "receiptSha256": sha((output / "gate-receipt.json").read_bytes())})
        return context, receipt

    valid_context, _ = run("valid")
    override_option = {**original, "maxAgeSecondsByInstrument": {"SYNTH-20261130-C-100": 30}}
    override_raw = canonical(override_option)
    override_path = work / "option-with-age-limit.json"
    override_path.write_bytes(override_raw)
    override_report = literal_quote_report(override_raw)
    override_report["rows"][0].update(instrument="SYNTH-20261130-C-100", effectiveMaxAgeSeconds=30)
    override_config = {k: override_option[k] for k in (
        "schema", "profile", "asOf", "maxAgeSeconds", "expectedIds", "dataUse", "maxAgeSecondsByInstrument"
    )}

    def bind_override(c):
        c["quote"].update(
            inputSha256=sha(override_raw),
            configSha256=sha(canonical(override_config)),
            expectedReportSha256=sha((json.dumps(override_report, indent=2).replace("\n", os.linesep) + "\n").encode("utf-8")),
        )

    run("instrument-age-limit", mutation=bind_override, input_path=override_path, expected_report=override_report)
    run("instrument-age-limit-unbound", expected_code=1, reason="QUOTE_CONFIG_BINDING",
        mutation=lambda c: c["quote"].update(inputSha256=sha(override_raw)), input_path=override_path)
    for case, reason in [("wrong-contract-digest", "MANIFEST_CONTRACT_DIGEST"),
                         ("wrong-cutoff", "MANIFEST_INTENT_BINDING"),
                         ("changed-output", "OUTPUT_DIGEST_MISMATCH"),
                         ("incomplete", "INCOMPLETE_OR_EXTRA_ARTIFACTS")]:
        run("cmp04-" + case, cmp04=case, expected_code=1, reason=reason)
    for case, status in [("unknown-rights", "HOLD"), ("unknown-grid", "HOLD"), ("reorg-unknown-grid", "REJECT")]:
        _, r = run("cmp05-" + case, cmp05=case, expected_code=2, reason="CMP05_" + status)
        assert r["cmp05"]["outcome"] == status
    run("no-declaration-ack", expected_code=2, reason="CMP05_HOLD", ack=False)
    for name, mut, reason in [
        ("context-quote-data", lambda c: c["quote"].update(inputSha256="0" * 64), "QUOTE_INPUT_BINDING"),
        ("context-quote-config", lambda c: c["quote"].update(configSha256="0" * 64), "QUOTE_CONFIG_BINDING"),
        ("malformed-output-intent", lambda c: c["quote"].update(expectedReportSha256=None), "QUOTE_CONTEXT_DIGEST_FORMAT"),
        ("context-quote-cutoff", lambda c: c["quote"].update(asOf="2026-11-20T12:00:01Z"), "QUOTE_PROFILE_OR_CUTOFF_BINDING"),
        ("context-quote-code", lambda c: c["code"].update(coreAssemblySha256="0" * 64), "QUOTE_CODE_BINDING_coreAssemblySha256"),
        ("context-option-profile", lambda c: c.update(optionProfileSha256="0" * 64), "QUOTE_PROFILE_BYTES"),
        ("context-cmp04-cutoff", lambda c: c["cmp04"]["temporal"].update(maximumAdmittedRevision=17), "CMP04_CONTEXT_CUTOFF_OR_OUTPUT"),
        ("context-cmp04-contract", lambda c: c["cmp04"]["manifestContract"].update(sha256="0" * 64), "CMP04_CONTEXT_CONTRACT_OR_RECIPE"),
        ("context-cmp05-raw", lambda c: c["cmp05"].update(datasetSha256="0" * 64), "CMP05_RAW_BINDING"),
        ("context-cmp05-report", lambda c: c["cmp05"].update(expectedReportSha256="0" * 64), "CMP05_RAW_BINDING"),
        ("no-option-mapping", lambda c: c["cmp05"].update(relation="OPTION_QUOTE_MAPPING"), "CMP05_OPTION_MAPPING_UNSUPPORTED"),
        ("wrong-cmp05-version", lambda c: c["cmp05"].update(policyVersion="2.0.0"), "CMP05_PROFILE_VERSION"),
    ]:
        run(name, mutation=mut, expected_code=1, reason=reason)
    incomplete = work / "incomplete-admission"
    incomplete.mkdir()
    shutil.copyfile(handoff / "admission" / "valid" / "data.jsonl", incomplete / "data.jsonl")
    run("cmp05-incomplete", expected_code=1, reason="CMP05_INCOMPLETE_OR_EXTRA", case_override=incomplete)
    corrupt_zip = work / "corrupt-timeleak.zip"
    corrupt_zip.write_bytes(b"X" + archive.read_bytes()[1:])
    run("corrupt-timeleak", expected_code=1, reason="TIMELEAK_ARCHIVE_DIGEST", archive_path=corrupt_zip)
    unknown_quote = copy.deepcopy(original)
    unknown_quote["dataUse"] = "unknown"
    unknown_raw = canonical(unknown_quote)
    unknown_path = work / "own-option-unknown-rights.json"
    unknown_path.write_bytes(unknown_raw)
    def unknown_context(c):
        c["quote"]["inputSha256"] = sha(unknown_raw)
        c["quote"]["configSha256"] = sha(canonical({k: unknown_quote[k] for k in ("schema", "profile", "asOf", "maxAgeSeconds", "expectedIds", "dataUse")}))
        c["quote"]["expectedReportSha256"] = sha((json.dumps(literal_quote_report(unknown_raw, True), indent=2).replace("\n", os.linesep) + "\n").encode("utf-8"))
    run("cmp05-does-not-authorize-option-rights", expected_code=2, mutation=unknown_context,
        input_path=unknown_path, native_expected=True)
    # A duplicate context property cannot select a more permissive intent.
    duplicated = work / "duplicate-context.json"
    duplicated.write_text(json.dumps(valid_context)[:-1] + ',"purpose":"offline-synthetic-quote-analysis"}', encoding="utf-8")

    spec = importlib.util.spec_from_file_location("g5_consumer", ROOT / "integration" / "quote_evidence.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    native_args = dict(input=str(option), context=str(duplicated), cmp04_run=str(handoff / "evidence" / "valid"),
                       cmp05_case=str(handoff / "admission" / "valid"), kit_zip=str(archive),
                       native_executable=str(cli), native_dll=str(cli.parent / "quote-integrity.dll"),
                       native_core=str(cli.parent / "QuoteIntegrity.dll"),
                       option_profile=str(cli.parent / "profiles" / "synthetic-european-call-v1.json"), ack_declaration=True)
    calls = []
    def never_start(*args, **kwargs):
        calls.append(args)
        raise AssertionError("Downstream should not start")
    spy_cases = [("duplicate-context", duplicated, "valid", "valid")]
    for c4 in ["wrong-contract-digest", "wrong-cutoff", "changed-output", "incomplete"]:
        spy_cases.append(("spy-" + c4, work / "valid-context.json", c4, "valid"))
    for c5 in ["unknown-rights", "unknown-grid", "reorg-unknown-grid"]:
        spy_cases.append(("spy-" + c5, work / ("cmp05-" + c5 + "-context.json"), "valid", c5))
    for name, context, c4, c5 in spy_cases:
        args = SimpleNamespace(**(native_args | dict(context=str(context), output=str(work / name),
            cmp04_run=str(handoff / "evidence" / c4), cmp05_case=str(handoff / "admission" / c5))))
        code, r = gate.evaluate(args, launch=never_start)
        assert code in (1, 2) and not calls and not r["downstreamStarted"] and r["nativeInvocationAttempts"] == 0
    # Detect changed actual native output after a genuine native invocation.
    def alter_native(command, **kwargs):
        result = subprocess.run(command, **kwargs)
        report = Path(command[-1]) / "report.json"
        report.write_bytes(report.read_bytes() + b" ")
        return result
    args = SimpleNamespace(**(native_args | dict(context=str(work / "valid-context.json"), output=str(work / "actual-output-tampered"))))
    code, r = gate.evaluate(args, launch=alter_native)
    assert code == 1 and r["reason"] == "QUOTE_OUTPUT_DIGEST_MISMATCH" and r["downstreamStarted"]
    summary = {"schema": "g5.cmp-consumer-tests/v1", "cliCases": results, "cliCaseCount": len(results),
               "negativeLaunchSpies": len(spy_cases), "spyProcessCalls": len(calls),
               "actualOutputTamperDetected": True, "inputInventorySha256": sha(handoff_raw),
               "inputMode": "original-handoff" if opt.handoff else "portable-public-byte-identical-inputs",
               "archiveSha256": sha(archive.read_bytes()),
               "nativeIdentity": valid_context["code"],
               "scope": "Actual G5 validate-gated CLI path plus fail-closed process spies; synthetic auxiliary CMP data is not option data"}
    (work / "test-results.json").write_bytes(canonical(summary))
    print(f"G5 CMP acceptance: {len(results)} actual CLI cases passed; {len(spy_cases)} negative launch spies made0 calls; actual output tamper detected")


if __name__ == "__main__":
    main()
