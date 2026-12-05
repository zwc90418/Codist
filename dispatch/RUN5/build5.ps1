# run5: rerun phase 04 only, drawing schema @7 (2026-11-11)
#
# Goal: does the @7 rule set catch real defects or produce noise? Tool code is
# identical to run4 (copy of run4's tool/src); the only variable is the drawing
# schema plus the prompt's field requirements. Input side = run4 seq1-4 prefix
# (PRD/ARCH/milestones already registered), so the comparison is single-variable.
#
# Usage: powershell -File dispatch\RUN5\build5.ps1

$ErrorActionPreference = "Stop"
$Source = "E:\codist_run4"
$Target = "E:\codist_run5"
$Repo   = "F:\codist"

if (Test-Path $Target) { throw "target exists: $Target" }
if (-not (Test-Path $Source)) { throw "missing run4: $Source" }

robocopy $Source $Target /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed: $LASTEXITCODE" }

$Py = "C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe"
if (-not (Test-Path $Py)) { $Py = "C:\WINDOWS\py.exe"; }
& $Py "$Repo\dispatch\RUN5\patch.py" $Target $Repo
if ($LASTEXITCODE -ne 0) { throw "patch.py failed: $LASTEXITCODE" }

Write-Output "built $Target"
