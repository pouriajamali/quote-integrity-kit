# Local validation and distribution

Author/Maintainer: [Pouria Jamali](https://github.com/pouriajamali).

Run scripts/verify.ps1 from the source ZIP on Windows with SDK10.0.303,
Microsoft.NETCore.App.Ref/Host10.0.11 and CPython3.13. It uses no external app
packages, paid provider, live market or hosted CI. The native apphost targets
.NET10.0.11 with LatestPatch; actual accepted runtime 10.0.16 is recorded by
--environment. Other OS/architecture/clean-machine support is not asserted.

The script performs locked restores, literal/framing tests, independent Decimal
reference, actual publish/CLI/adapter/property/CMP paths and frozen pilot-score
verification, then packs the library. A new work directory is mandatory. The
portable producer case files and archive are exact pinned bytes from the
accepted G1 handoff; producer-inputs.json is a public inventory, not private
coordination metadata. The original --handoff regression mode remains supported.

Input <=1MiB/depth8/1000 rows and expected ids; each output report <=4MiB.
The CLI refuses oversize/malformed/ambiguous inputs before a report directory,
keeps incomplete markers during writes and refuses existing output unchanged.
CMP context <=64KiB; native child timeout30s, gate launcher120s. These are finite
bounds/controls, not hostile-filesystem, power-loss, OS memory or concurrency
safety guarantees. Timeouts are not throughput/latency benchmark results.

Distribution is qualified from a clean source ZIP and a runtime ZIP extracted
to a path containing spaces; published files are fetched and compared by blob
identity/checksum before acceptance. BUILD-MANIFEST.json and SHA256SUMS identify
the tested source, runtime, platform and artifact bytes. Version 1.1.0 includes a detached SSH signature over SHA256SUMS.txt. Local package consumption uses a fresh package cache and
a C# example outside product source with explicit expected values. That is
project-authored consumption, not an outside adopter.

Negative tests include wrong contract/cutoff/output/incomplete CMP evidence,
ADMIT/HOLD/HOLD/REJECT and8 zero-launch spies, native-output tamper detection,
unknown option rights under separately admitted CMP data, scaling/overflow,
missing/zero, expiry equality, stale/crossed, revision cutoff, malformed/duplicate/
unknown fields and resource caps. HTML escapes displayed data; arbitrary raw
vendor fields are not copied into the report. Model outputs never alter rules.
