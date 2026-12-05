# DRW-0016 / T04+T05+T06 combined gates.
# Appends one line per invocation to dispatch/DRW-0016/T04-T06/run/gates.log.

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
Set-Location $repo
$base = 'dispatch/DRW-0016/T04-T06'
$outdir = Join-Path $repo (Join-Path $base 'run')
New-Item -ItemType Directory -Force -Path $outdir | Out-Null
$gates = Join-Path $outdir 'gates.log'
if (-not (Test-Path -LiteralPath $gates)) {
    Add-Content -LiteralPath $gates -Encoding utf8 -Value (
        "ANNOTATION base=$base; out paths below are relative to base; env PYTHONPATH=src PYTHONIOENCODING=utf-8"
    )
    Add-Content -LiteralPath $gates -Encoding utf8 -Value (
        'ANNOTATION append-only: every non-ANNOTATION line is written by run_gates.ps1 with the process exit code and the sha256 of the output file'
    )
}

function Run-Gate {
    param([string]$Seq, [string]$Slug, [string]$Command)
    $outfile = Join-Path $outdir ("{0}-{1}.out" -f $Seq, $Slug)
    $relout = "run/{0}-{1}.out" -f $Seq, $Slug
    $inner = 'set "PYTHONPATH=src" && set "PYTHONIOENCODING=utf-8" && ' +
             $Command + ' > "' + $outfile + '" 2>&1'
    & cmd.exe /d /c $inner | Out-Null
    $code = $LASTEXITCODE
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $outfile).Hash.ToLower()
    Add-Content -LiteralPath $gates -Encoding utf8 -Value (
        "$Seq $Slug exit=$code out=$relout sha256=$hash cmd=$Command"
    )
    Write-Host ("{0} {1} exit={2}" -f $Seq, $Slug, $code)
}

Run-Gate '90' 'unittest-all' 'py -m unittest discover -s tests -t .'
Run-Gate '91' 'plan' 'py -m codist.plan --check'
Run-Gate '92' 'claims' 'py -m codist.claims check'
Run-Gate '93' 'registry' 'py -m codist.drawing registry rebuild --check'
Run-Gate '94' 'drawing16' 'py -m codist.drawing check drawings/DRW-0016.md'
Run-Gate '95' 'prd' 'py -m codist.prd check prd/PRD-0001.md'
Run-Gate '96' 'review-debt' 'py -m codist.review_debt check'
Run-Gate '97' 'doctor' 'py -m codist.doctor'
