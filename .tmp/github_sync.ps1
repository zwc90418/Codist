param(
  [Parameter(Mandatory=$true)][string]$Branch,
  [Parameter(Mandatory=$true)][string]$CommitMessage,
  [Parameter(Mandatory=$true)][string]$SafeList = ".tmp/remediation-v3-safe-commit-files.txt"
)

$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath $SafeList)) { throw "Safe list not found: $SafeList" }
$current = git branch --show-current
if ($LASTEXITCODE -ne 0) { throw "Cannot read current branch" }
if ($current -ne "main") { throw "Expected clean starting branch main, got $current" }

git switch -c $Branch
if ($LASTEXITCODE -ne 0) { throw "Cannot create branch $Branch" }
git add -f --pathspec-from-file=$SafeList
if ($LASTEXITCODE -ne 0) { throw "git add failed" }
git commit -m $CommitMessage
if ($LASTEXITCODE -ne 0) { throw "git commit failed" }
git push -u origin $Branch
if ($LASTEXITCODE -ne 0) { throw "git push failed" }

$cred = "protocol=https`nhost=github.com`n`n" | git credential fill
if ($LASTEXITCODE -ne 0) { throw "git credential fill failed" }
$token = ($cred | Where-Object { $_ -like 'password=*' }) -replace '^password=',''
if (-not $token) { throw "No GitHub token from credential helper" }
$headers = @{ Authorization = "Bearer $token"; Accept = "application/vnd.github+json"; "User-Agent" = "codist-remediation" }
$head = [uri]::EscapeDataString("zwc90418:$Branch")
$existing = @(Invoke-RestMethod -Method Get -Headers $headers -Uri "https://api.github.com/repos/zwc90418/Codist/pulls?state=open&head=$head")
if ($existing.Count -gt 0) {
  $pr = $existing[0]
} else {
  $body = @{ title = $CommitMessage; head = $Branch; base = "main"; body = "Codist remediation V3 legalization and repair dispatch preparation. Stop after PR creation; do not merge or continue T01." } | ConvertTo-Json
  $pr = Invoke-RestMethod -Method Post -Headers $headers -ContentType "application/json" -Uri "https://api.github.com/repos/zwc90418/Codist/pulls" -Body $body
}
if ($pr.merged) { throw "Refusing to continue from an already merged PR" }
[pscustomobject]@{ branch=$Branch; pr_number=$pr.number; pr_url=$pr.html_url; merged=$false; stop_after_pr=$true } | ConvertTo-Json
