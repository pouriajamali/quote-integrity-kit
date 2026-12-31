# Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
param([Parameter(Mandatory=$true)][string]$Work)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
. (Join-Path $PSScriptRoot 'env.ps1')
$repo=Split-Path -Parent $PSScriptRoot
$dest=[System.IO.Path]::GetFullPath($Work)
if(Test-Path -LiteralPath $dest){throw 'Use a new work directory'}
New-Item -ItemType Directory -Path $dest | Out-Null
Push-Location -LiteralPath $repo
try {
  dotnet restore tests/QuoteIntegrity.Checks --locked-mode
  dotnet restore src/QuoteIntegrity.Cli --locked-mode
  dotnet run --project tests/QuoteIntegrity.Checks -c Release --no-restore -- fixtures/literal-corpus.json
  python -B scripts/numeric_reference.py (Join-Path $dest 'numeric.json')
  dotnet run --project tests/QuoteIntegrity.Checks -c Release --no-restore -- --numeric (Join-Path $dest 'numeric.json')
  dotnet publish src/QuoteIntegrity.Cli -c Release --no-restore --no-self-contained -o (Join-Path $dest 'app')
  $app=Join-Path $dest 'app/quote-integrity.exe'
  python -B scripts/check_cli.py $app (Join-Path $dest 'cli')
  python -B scripts/check_observations.py $app (Join-Path $dest 'observations')
  python -B scripts/check_adapters.py $app (Join-Path $dest 'adapters')
  python -B scripts/check_properties.py $app (Join-Path $dest 'properties')
  python -B tests/check_cmp_acceptance.py --cli $app --portable-inputs vendor/timeleak --work (Join-Path $dest 'cmp')
  python -B tests/check_pilot.py
  dotnet pack src/QuoteIntegrity -c Release --no-restore -o (Join-Path $dest 'packages')
  Write-Output 'Full local suite passed; no model inference or hosted CI was started.'
} finally { Pop-Location }
