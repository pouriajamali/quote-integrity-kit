# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
"""G5-owned acceptance of pinned CMP evidence before native quote evaluation.

The producer's closed recipe does not evaluate an option. The compound G5
context binds that auxiliary result to a separately identified native quote
evaluation and its independently declared expected output. No chain-to-option
mapping, model/rights authentication or hostile-filesystem guarantee is made.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import platform
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ARCHIVE_SHA256 = "011fc84f72566d5160272d895bd5eec04fb608a91eea572780ee3bfe19d71435"
VERSION = "1.1.0"
CONTRACTS = {
    "recipe": "0663826657ba2789464d5aec2bf4f0f72d6f3064482f315ba9f60f15eb088055",
    "manifest": "145ae4bf34b173f38284486de8f4f937a8e7b246a3911e9bd0d7fca0413d8a83",
    "profile": "872ed41eff65c160acb42d41f88fb56ec2a52ea0292eb2b36c9ae703024eadad",
    "admission-report": "e0963413fd86de75677b0a104b11626d95670f3efe6814979d17b94f9c4cd8d7",
}
AXES = {"rowQuality", "coverage", "freshness", "provenance", "useLicense"}
RELATION = "SEPARATE_AUXILIARY_DATASET_GATE_NO_OPTION_MAPPING"


class Refused(ValueError):
    pass


def require(ok, code):
    if not ok:
        raise Refused(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                       allow_nan=False) + "\n").encode("ascii")


def read(path, cap=1024 * 1024):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "FILE_MISSING_OR_TYPE")
    with path.open("rb") as stream:
        raw = stream.read(cap + 1)
    require(len(raw) <= cap, "FILE_CAP")
    return raw


def strict_json(raw):
    def pairs(items):
        obj = {}
        for key, value in items:
            require(key not in obj, "DUPLICATE_JSON_PROPERTY")
            obj[key] = value
        return obj
    def constant(_):
        raise Refused("NONFINITE_JSON")
    require(not raw.startswith(b"\xef\xbb\xbf"), "JSON_BOM")
    try:
        return json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=pairs,
                          parse_constant=constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as e:
        raise Refused("JSON_INVALID") from e


def exact(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "CONTEXT_FIELDS")


def prepare_kit(archive, out):
    raw = read(archive, 256 * 1024)
    require(sha(raw) == ARCHIVE_SHA256, "TIMELEAK_ARCHIVE_DIGEST")
    require(platform.python_implementation() == "CPython" and sys.version_info[:2] == (3, 13),
            "CONSUMER_PYTHON_VERSION")
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and sum(x.file_size for x in z.infolist()) < 1024 * 1024,
                "ARCHIVE_INVENTORY")
        for name in names:
            parts = PurePosixPath(name)
            require(not parts.is_absolute() and parts.parts[0] == "timeleak" and
                    all(p not in ("", ".", "..") for p in parts.parts) and
                    "\\" not in name and ":" not in name, "ARCHIVE_PATH")
            path = out.joinpath(*parts.parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(z.read(name))
    root = out / "timeleak"
    for name, digest in CONTRACTS.items():
        body = read(root / "schemas" / (name + ".schema.json"))
        require(sha(body) == digest and strict_json(body)["$id"] == "urn:timeleak:" + name + ":v1",
                "PINNED_CONTRACT_DIGEST")
    # Only the exact archive's modules are imported. The CLI starts a fresh
    # interpreter; repeated in-process tests clear the previous fixed kit.
    for name in list(sys.modules):
        if name.startswith("tl_") or name == "timeleak":
            del sys.modules[name]
    sys.path.insert(0, str(root))
    common = importlib.import_module("tl_common")
    evidence = importlib.import_module("tl_evidence")
    admission = importlib.import_module("tl_admission")
    require(common.VERSION == VERSION, "TIMELEAK_VERSION")
    return root, common, evidence, admission


def evaluate(args, launch=None):
    """The only process launch is below both successful evidence gates.

    `launch` is an in-process test seam; neither a recipe nor the CLI input can
    select a callback, shell string or executable. Native paths come from the
    C# entry point and must match the G5 evaluation context's byte identities.
    """
    launch = subprocess.run if launch is None else launch
    out = Path(args.output).absolute()
    require(not out.exists(), "OUTPUT_EXISTS")
    inputs = [Path(args.input), Path(args.context), Path(args.kit_zip),
              Path(args.cmp04_run), Path(args.cmp05_case)]
    require(not any(p.resolve() == out.resolve() or p.resolve().is_relative_to(out.resolve())
                    for p in inputs), "OUTPUT_OVERLAPS_INPUT")
    out.mkdir(parents=True, exist_ok=False)
    receipt = {"schema": "quote-integrity.cmp-acceptance/v1", "complete": False,
               "outcome": "INCOMPLETE", "downstreamStarted": False, "nativeInvocations": 0, "nativeInvocationAttempts": 0,
               "extensionVersion": VERSION, "archiveSha256": ARCHIVE_SHA256,
               "optionMapping": "NOT_DEFINED_CHAIN_DATA_NOT_OPTION_QUOTES"}
    observed = {}

    def capture(path, cap=1024 * 1024):
        p = Path(path).absolute()
        raw = read(p, cap)
        observed[p] = (sha(raw), cap)
        return raw

    try:
        context_raw = capture(args.context, 64 * 1024)
        context = strict_json(context_raw)
        exact(context, "schema purpose quote code optionProfileSha256 cmp04 cmp05")
        require(context["schema"] == "quote-integrity.evaluation-context/v1" and
                context["purpose"] == "offline-synthetic-quote-analysis", "CONTEXT_SCHEMA")
        receipt["evaluationContextSha256"] = sha(context_raw)
        raw_quote = capture(args.input)
        quote = strict_json(raw_quote)
        q = context["quote"]
        exact(q, "inputSha256 configSha256 sourceSchema profile asOf instrument currency venue expectedReportSha256")
        require(all(type(q[k]) is str and re.fullmatch("[a-f0-9]{64}", q[k]) is not None
                    for k in ("inputSha256", "configSha256", "expectedReportSha256")), "QUOTE_CONTEXT_DIGEST_FORMAT")
        require(type(quote) is dict and sha(raw_quote) == q["inputSha256"], "QUOTE_INPUT_BINDING")
        config = {k: quote.get(k) for k in ("schema", "profile", "asOf", "maxAgeSeconds", "expectedIds", "dataUse")}
        if "maxAgeSecondsByInstrument" in quote:
            config["maxAgeSecondsByInstrument"] = quote["maxAgeSecondsByInstrument"]
        require(sha(canonical(config)) == q["configSha256"], "QUOTE_CONFIG_BINDING")
        require(q["profile"] == quote.get("profile") == "synthetic-european-call-v1" and
                q["sourceSchema"] == quote.get("schema") and
                q["sourceSchema"] in ("quote-integrity-v1", "quote-integrity-scaled-v1") and
                q["asOf"] == quote.get("asOf"), "QUOTE_PROFILE_OR_CUTOFF_BINDING")
        require((q["instrument"], q["currency"], q["venue"]) ==
                ("SYNTH-20261130-C-100", "USD", "FICTIONAL"), "QUOTE_IDENTITY")
        require(type(quote.get("quotes")) is list and all(type(r) is dict and
                all(r.get(k) == q[k] for k in ("instrument", "currency", "venue"))
                for r in quote["quotes"]), "QUOTE_IDENTITY_BINDING")
        code = context["code"]
        exact(code, "cliAssemblySha256 coreAssemblySha256 consumerSha256 nativeHostSha256")
        code_paths = {"cliAssemblySha256": args.native_dll, "coreAssemblySha256": args.native_core,
                      "consumerSha256": __file__, "nativeHostSha256": args.native_executable}
        for key, path in code_paths.items():
            require(sha(capture(path, 64 * 1024 * 1024)) == code[key], "QUOTE_CODE_BINDING_" + key)
        require(sha(capture(args.option_profile)) == context["optionProfileSha256"], "QUOTE_PROFILE_BYTES")
        receipt["quoteContext"] = q
        receipt["code"] = code
        receipt["optionProfileSha256"] = context["optionProfileSha256"]

        capture(args.kit_zip, 256 * 1024)
        kit, common, evidence, admission = prepare_kit(args.kit_zip, out / "dependencies")
        cmp04 = context["cmp04"]
        exact(cmp04, "recipePath recipeSha256 manifestContract temporal outputSha256")
        require(cmp04["recipePath"] == "fixtures/pipeline.recipe.json", "CMP04_RECIPE_SELECTION")
        recipe_path = kit / cmp04["recipePath"]
        recipe_raw = capture(recipe_path)
        recipe = common.parse_json(recipe_raw)
        require(sha(recipe_raw) == cmp04["recipeSha256"] and
                cmp04["manifestContract"] == {"id": "urn:timeleak:manifest:v1", "sha256": CONTRACTS["manifest"]},
                "CMP04_CONTEXT_CONTRACT_OR_RECIPE")
        require(cmp04["temporal"] == recipe["temporal"] and
                cmp04["outputSha256"] == recipe["expectedOutputSha256"], "CMP04_CONTEXT_CUTOFF_OR_OUTPUT")
        for name in ("manifest.json", "result.json"):
            p = Path(args.cmp04_run) / name
            if p.is_file():
                capture(p)
        verified = evidence.verify(recipe_path, Path(args.cmp04_run), root=kit)
        require(verified["status"] == "MATCH" and verified["outputSha256"] == cmp04["outputSha256"], "CMP04_NOT_MATCH")
        reproduced = evidence.reproduce(recipe_path, Path(args.cmp04_run), out / "cmp04-reproduction", root=kit)
        receipt["cmp04"] = {"verification": verified, "reproduction": reproduced, "manifestContract": cmp04["manifestContract"],
                            "recipeSha256": sha(recipe_raw), "temporal": recipe["temporal"],
                            "inputs": {"dataset": recipe["dataset"], "config": recipe["config"], "code": recipe["code"]},
                            "relation": "AUXILIARY_CLOSED_RECIPE_NOT_OPTION_EVALUATOR"}

        cmp05 = context["cmp05"]
        exact(cmp05, "relation datasetSha256 profileRawSha256 expectedReportSha256 profileId policyVersion")
        require(cmp05["relation"] == RELATION, "CMP05_OPTION_MAPPING_UNSUPPORTED")
        case = Path(args.cmp05_case)
        require({p.name for p in case.iterdir()} == {"data.jsonl", "profile.json", "expected-assessment.json"}, "CMP05_INCOMPLETE_OR_EXTRA")
        data_raw = capture(case / "data.jsonl", 2 * 1024 * 1024)
        profile_raw = capture(case / "profile.json")
        expected_raw = capture(case / "expected-assessment.json")
        require((sha(data_raw), sha(profile_raw), sha(expected_raw)) ==
                (cmp05["datasetSha256"], cmp05["profileRawSha256"], cmp05["expectedReportSha256"]), "CMP05_RAW_BINDING")
        profile = common.parse_json(profile_raw)
        require(profile.get("profileId") == cmp05["profileId"] == "synthetic-chain-ticks/v1" and
                profile.get("policyVersion") == cmp05["policyVersion"] == "1.0.0", "CMP05_PROFILE_VERSION")
        report = admission.assess(case / "data.jsonl", profile, ack=args.ack_declaration)
        require(report["complete"] is True and report["schema"] == "timeleak.admission-report/v1" and
                report["profileVersion"] == "1.0.0" and set(report["axes"]) == AXES and
                report["dataSha256"] == sha(data_raw) and report["profileSha256"] == sha(common.canonical(profile)),
                "CMP05_REPORT_BINDING")
        # The owner case's expected report is a check, not a replacement for
        # actual assessment. Without acknowledgment, UNKNOWN must still block.
        expected = common.parse_json(expected_raw)
        if args.ack_declaration:
            require(common.canonical(report) == common.canonical(expected), "CMP05_EXPECTED_REPORT_MISMATCH")
        receipt["cmp05"] = report
        receipt["cmp05RawProfileSha256"] = sha(profile_raw)
        if report["outcome"] != "ADMIT":
            receipt.update(outcome=report["outcome"], reason="CMP05_" + report["outcome"], complete=True)
            return 2, receipt
        require(all(a["status"] == "PASS" for a in report["axes"].values()) and
                report["acknowledged"] is True and report["declarationBinding"] is True, "CMP05_NOT_ALL_PASS")
        # Recheck captured identities immediately before the sole native call.
        for path, (digest, cap) in observed.items():
            require(sha(read(path, cap)) == digest, "INPUT_CHANGED_BEFORE_DOWNSTREAM")
        captured = out / "captured-option.json"
        captured.write_bytes(raw_quote)
        command = [str(Path(args.native_executable).absolute())]
        if Path(args.native_executable).stem.lower() == "dotnet":
            command.append(str(Path(args.native_dll).absolute()))
        command += ["validate", str(captured), str(out / "quote")]
        receipt["nativeInvocationAttempts"] = 1
        try:
            native = launch(command, capture_output=True, text=True, timeout=30)
            receipt.update(downstreamStarted=True, nativeInvocations=1)
        except subprocess.TimeoutExpired:
            receipt.update(downstreamStarted=True, nativeInvocations=1)
            raise
        receipt["nativeExitCode"] = native.returncode
        require(native.returncode in (0, 2) and not (out / "quote" / "INCOMPLETE").exists(), "NATIVE_INCOMPLETE")
        report_bytes = read(out / "quote" / "report.json", 4 * 1024 * 1024)
        native_report = strict_json(report_bytes)
        require(sha(report_bytes) == q["expectedReportSha256"], "QUOTE_OUTPUT_DIGEST_MISMATCH")
        require(native_report["schema"] == "quote-integrity-report-v2" and
                native_report["inputSha256"] == q["inputSha256"] and
                native_report["asOf"] == q["asOf"] and native_report["profile"] == q["profile"] and
                native_report["sourceSchema"] == q["sourceSchema"], "NATIVE_REPORT_CONTEXT_BINDING")
        snapshot_raw = read(out / "quote" / "snapshot.json")
        snapshot = strict_json(snapshot_raw)
        require(snapshot["inputSha256"] == q["inputSha256"] and snapshot["reportSha256"] == sha(report_bytes) and
                snapshot["profileSha256"] == context["optionProfileSha256"] and
                snapshot["coreAssemblySha256"] == code["coreAssemblySha256"] and
                snapshot["cliAssemblySha256"] == code["cliAssemblySha256"], "NATIVE_SNAPSHOT_BINDING")
        receipt["nativeSnapshotSha256"] = sha(snapshot_raw)
        receipt["nativeReportSha256"] = sha(report_bytes)
        receipt["nativeDecision"] = native_report["decision"]
        receipt.update(complete=True, outcome="ADMIT_EVALUATION" if native.returncode == 0 else "QUOTE_HOLD_OR_REJECT")
        return native.returncode, receipt
    except Exception as e:
        # Producer errors keep their named code; no error path grants execution.
        receipt.update(outcome="INCOMPLETE", reason=getattr(e, "code", str(e) if isinstance(e, Refused) else type(e).__name__))
        return 1, receipt
    finally:
        with (out / "gate-receipt.json").open("xb") as stream:
            stream.write(canonical(receipt))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("input", "context", "cmp04-run", "cmp05-case", "kit-zip", "output",
                 "native-executable", "native-dll", "native-core", "option-profile"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--ack-declaration", action="store_true")
    args = parser.parse_args()
    try:
        code, receipt = evaluate(args)
        print(receipt["outcome"] + ": " + receipt.get("reason", "MATCHED_CONTEXT_AND_NATIVE_OUTPUT"))
        return code
    except (Refused, OSError) as e:
        print("INCOMPLETE: " + (str(e) if isinstance(e, Refused) else type(e).__name__), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
