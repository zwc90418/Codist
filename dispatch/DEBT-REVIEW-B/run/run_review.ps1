param(
  [Parameter(Mandatory = $true)][string[]]$Ids
)

$ErrorActionPreference = "Continue"
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$repo = "F:\codist"
$runDir = Join-Path $repo "dispatch\DEBT-REVIEW-B\run"
$reviewDir = Join-Path $repo "dispatch\DEBT-REVIEW-B\reviews"

$revs = @{
  "DRW-0013" = 1
  "DRW-0014" = 1
  "DRW-0015" = 2
  "DRW-0016" = 4
  "DRW-0018" = 3
  "DRW-0019" = 4
}

foreach ($id in $Ids) {
  $rev = $revs[$id]
  $prompt = Join-Path $repo "dispatch\DEBT-REVIEW-B\prompts\$id.r1.md"
  $out = Join-Path $reviewDir "$id.rev$rev.r1.md"
  $log = Join-Path $runDir "$id.rev$rev.r1.log"
  $meta = Join-Path $runDir "$id.rev$rev.r1.exit.json"
  $started = (Get-Date).ToString("o")
  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  Get-Content $prompt -Raw -Encoding UTF8 |
    codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" `
      -s read-only -C $repo -o $out - *> $log
  $code = $LASTEXITCODE
  $sw.Stop()
  $finished = (Get-Date).ToString("o")
  [pscustomobject]@{
    id = $id
    rev = $rev
    exit = $code
    started = $started
    finished = $finished
    seconds = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    prompt = "dispatch/DEBT-REVIEW-B/prompts/$id.r1.md"
    report = "dispatch/DEBT-REVIEW-B/reviews/$id.rev$rev.r1.md"
    log = "dispatch/DEBT-REVIEW-B/run/$id.rev$rev.r1.log"
    cmd = "Get-Content dispatch/DEBT-REVIEW-B/prompts/$id.r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/DEBT-REVIEW-B/reviews/$id.rev$rev.r1.md -"
  } | ConvertTo-Json -Depth 4 | Set-Content -Path $meta -Encoding UTF8
  Write-Output "$id rev$rev exit=$code seconds=$($sw.Elapsed.TotalSeconds)"
}
