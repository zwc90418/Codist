# DRW-0016 / T04+T05+T06 evidence runner.
# Appends one line per invocation to <base>/run/gates.log; each non-ANNOTATION
# line carries the command, process exit code and sha256 of the captured output.

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
Set-Location $repo

function Run-One {
    param(
        [string]$Base,
        [string]$Seq,
        [string]$Slug,
        [string]$Command
    )
    $outdir = Join-Path $repo (Join-Path $Base 'run')
    New-Item -ItemType Directory -Force -Path $outdir | Out-Null
    $outfile = Join-Path $outdir ("{0}-{1}.out" -f $Seq, $Slug)
    $relout = "run/{0}-{1}.out" -f $Seq, $Slug
    $gates = Join-Path $outdir 'gates.log'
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

function Start-TaskLog {
    param([string]$Base)
    $outdir = Join-Path $repo (Join-Path $Base 'run')
    New-Item -ItemType Directory -Force -Path $outdir | Out-Null
    $gates = Join-Path $outdir 'gates.log'
    if (-not (Test-Path -LiteralPath $gates)) {
        Add-Content -LiteralPath $gates -Encoding utf8 -Value (
            "ANNOTATION base=$Base; out paths below are relative to base; env PYTHONPATH=src PYTHONIOENCODING=utf-8"
        )
        Add-Content -LiteralPath $gates -Encoding utf8 -Value (
            'ANNOTATION append-only: every non-ANNOTATION line is written by run_evidence.ps1 with the process exit code and the sha256 of the output file'
        )
    }
}

Start-TaskLog 'dispatch/DRW-0016/T04'
Run-One 'dispatch/DRW-0016/T04' '01' 'ac-resolvability' 'py -m unittest tests.test_audit_fixes.AcResolvability -v'
Run-One 'dispatch/DRW-0016/T04' '02' 'entry-producer' 'py -m unittest tests.test_audit_fixes.EntryProducer -v'
Run-One 'dispatch/DRW-0016/T04' '03' 'no-src-probe' 'py -m unittest tests.drawing.check_file.no_src.probe -v'
Run-One 'dispatch/DRW-0016/T04' '04' 'ghost-probe' 'py -m unittest tests.drawing_selfproof.check_selfproof.ghost.probe -v'

Start-TaskLog 'dispatch/DRW-0016/T05'
Run-One 'dispatch/DRW-0016/T05' '01' 'upstream-pin' 'py -m unittest tests.test_audit_fixes.UpstreamPin -v'
Run-One 'dispatch/DRW-0016/T05' '02' 'stale-pin-probe' 'py -m unittest tests.milestones.check.stale_pin.probe -v'
Run-One 'dispatch/DRW-0016/T05' '03' 'milestones-check' 'py -m codist.milestones check --root .'

Start-TaskLog 'dispatch/DRW-0016/T06'
Run-One 'dispatch/DRW-0016/T06' '01' 'impact-channel' 'py -m unittest tests.test_audit_impact_channel -v'
Run-One 'dispatch/DRW-0016/T06' '02' 'grant-status' 'py -m codist.impact status --root tests/fixtures/audit/grant-channel'
Run-One 'dispatch/DRW-0016/T06' '03' 'waiver-grant' 'py -m unittest tests.test_audit_fixes.WaiverGrant -v'
