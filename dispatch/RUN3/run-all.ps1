param(
  [string]$Phase = "all",
  [string]$From = ""
)

# run3 cold-start experiment runner (codex gpt-6.1-sol).
# Usage:
#   pwsh -File run\run-all.ps1
#   pwsh -File run\run-all.ps1 -Phase 03-milestones
#   pwsh -File run\run-all.ps1 -From 04-drawing

$ErrorActionPreference = "Stop"
$root = "E:\codist_test"
$all = @("01-prd", "02-arch", "03-milestones", "04-drawing", "05-review")

if ($Phase -ne "all") {
    $phases = @($Phase)
} elseif ($From) {
    $phases = $all | Where-Object { [string]::CompareOrdinal($_, $From) -ge 0 }
} else {
    $phases = $all
}


# Guard: a cold-start sandbox must NOT ship pre-made judgments (run3a lesson, 2026-11-08).
foreach ($j in @("coverage.json", "claims.json")) {
    $path = Join-Path $root "reqdiscuss\codist\$j"
    if (Test-Path $path) {
        throw "cold-start sandbox must not ship $j (found: $path). Judgments are the agent's product, not input."
    }
}

$env:PYTHONIOENCODING = "utf-8"
$env:PATH = "$root\tool\bin;" + $env:PATH

foreach ($p in $phases) {
    $prompt = Join-Path $root "run\$p.prompt.md"
    $log = Join-Path $root "run\$p.log"
    $out = Join-Path $root "run\$p.out.md"
    if (-not (Test-Path $prompt)) { throw "missing prompt: $prompt" }
    "=== $p start $(Get-Date -Format o) ===" | Tee-Object -FilePath $log -Append | Out-Null
    cmd /c "codex exec -m gpt-6.1-sol -c model_reasoning_effort=high -s workspace-write --skip-git-repo-check -C `"$root`" -o `"$out`" - < `"$prompt`" >> `"$log`" 2>&1"
    $code = $LASTEXITCODE
    "=== $p exit=$code ===" | Tee-Object -FilePath $log -Append | Out-Null
    Write-Output "$p exit=$code"
    if ($code -ne 0) { Write-Output "stopped at $p"; break }
}
