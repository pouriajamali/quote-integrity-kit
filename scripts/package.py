# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
"""Package the exact committed source and an already locally validated app."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--validation",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(); root=Path(__file__).resolve().parents[1]; out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    git=lambda *args:subprocess.check_output(["git",*args],cwd=root,text=True).strip()
    commit=git("rev-parse","HEAD"); tree=git("rev-parse","HEAD^{tree}")
    assert not git("status","--porcelain"), "Commit project work before packaging"
    source=out/"quote-integrity-1.2.0-source.zip"
    subprocess.run(["git","archive","--format=zip","--output",str(source),"HEAD"],cwd=root,check=True)
    runtime=out/"quote-integrity-1.2.0-win-x64.zip"
    app=a.validation.resolve()/"app"
    environment=json.loads(subprocess.check_output([str(app/"quote-integrity.exe"),"--environment"],text=True))
    payload={}
    with zipfile.ZipFile(runtime,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        def add(path,name):
            z.write(path,name); payload[name]=sha(path)
        for path in app.rglob("*"):
            if path.is_file(): add(path,"app/"+path.relative_to(app).as_posix())
        for path in (root/"vendor/timeleak").rglob("*"):
            if path.is_file(): add(path,"producer-inputs/"+path.relative_to(root/"vendor/timeleak").as_posix())
        for name in ["fixtures/observations.json","fixtures/instrument-freshness.json","fixtures/clean.json","fixtures/demo.json","tests/check_cmp_acceptance.py",
                     "integration/quote_evidence.py","LICENSE","NOTICE.md","docs/CMP-CONSUMER.md"]:
            add(root/name,name)
        dotnet=Path(shutil.which("dotnet")).parent
        for name in ["LICENSE.txt","ThirdPartyNotices.txt"]:
            add(dotnet/name,"notices/dotnet-"+name)
        quick='''Quote Integrity Kit 1.2.0 — Author/Maintainer: Pouria Jamali https://github.com/pouriajamali
Framework-dependent Windows x64. Install-compatible .NET10.0.11+10.0 patch required, tested with 10.0.16.
Run app/quote-integrity.exe validate-observations fixtures/observations.json "observation run"
Expect exit 0, quote freshness PASS and trade volume zero.
Run app/quote-integrity.exe --environment
Run app/quote-integrity.exe validate fixtures/instrument-freshness.json "freshness run"
Expect exit 2 with one stale and one accepted quote.
Run app/quote-integrity.exe demo "new demo"
Expected1accepted/2quarantined; exit0 means demo matched expectations.
Plain CLI needs no SDK/Python/model. Complete report requires JSON+HTML and no INCOMPLETE marker.
CMP acceptance additionally needs CPython3.13:
python -B tests/check_cmp_acceptance.py --cli app/quote-integrity.exe --portable-inputs producer-inputs --work "new cmp checks"
Expected 26 CLI cases, 8 zero-launch spies and output-tamper detection.
No source/rights authentication, market execution or option-pricing model claim. Model authority NONE.
MIT project; producer MIT/CC0 notices preserved. See the release page for signed checksums.
'''
        z.writestr("QUICKSTART.txt",quick)
        z.writestr("BUILD-MANIFEST.json",json.dumps(dict(version="1.2.0",author="Pouria Jamali",sourceCommit=commit,
            sourceTree=tree,SDK="10.0.303",hostPack="10.0.11",environment=environment,payloadSha256=payload),indent=2)+"\n")
    package=a.validation.resolve()/"packages/PouriaJamali.QuoteIntegrity.1.2.0.nupkg"
    shutil.copyfile(package,out/package.name)
    artifacts=[source,runtime,out/package.name]
    manifest=dict(version="1.2.0",author="Pouria Jamali",maintainer="https://github.com/pouriajamali",sourceCommit=commit,
        sourceTree=tree,SDK="10.0.303",hostPack="10.0.11",environment=environment,ci="NOT_RUN_FORBIDDEN",
        artifacts=[dict(file=f.name,bytes=f.stat().st_size,sha256=sha(f)) for f in artifacts])
    m=out/"BUILD-MANIFEST.json"; m.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8",newline="\n")
    (out/"SHA256SUMS.txt").write_text("".join(sha(f)+"  "+f.name+"\n" for f in [*artifacts,m]),encoding="ascii",newline="\n")
    print(json.dumps(manifest))
