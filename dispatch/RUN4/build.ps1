# 构建 run4 冷启动沙箱（与 run3b 同构，只换新版工具/插件）
param(
  [string]$Target = "E:\codist_run4",
  [string]$Source = "F:\codist",
  [string]$Template = "E:\codist_test",
  [switch]$Force
)

$ErrorActionPreference = "Stop"
if ((Test-Path $Target) -and -not $Force) { throw "target exists: $Target (use -Force to rebuild)" }
if (-not (Test-Path $Template)) { throw "template sandbox missing: $Template" }

function Replace-Paths([string]$path) {
  $text = Get-Content -Raw -Encoding UTF8 $path
  $text = $text.Replace($Template, $Target)
  Set-Content -Path $path -Value $text -Encoding UTF8 -NoNewline
}

function Get-TreeHash([string]$root) {
  $files = Get-ChildItem $root -Recurse -File |
    Where-Object { $_.FullName -notmatch '__pycache__|\.pyc$' } |
    Sort-Object FullName
  $sb = New-Object System.Text.StringBuilder
  foreach ($f in $files) {
    $rel = $f.FullName.Substring($root.Length + 1).Replace('\', '/')
    [void]$sb.Append($rel).Append("`n")
    [void]$sb.Append((Get-FileHash $f.FullName -Algorithm SHA256).Hash.ToLower()).Append("`n")
  }
  $bytes = [Text.Encoding]::UTF8.GetBytes($sb.ToString())
  $sha = [Security.Cryptography.SHA256]::Create().ComputeHash($bytes)
  return ([BitConverter]::ToString($sha) -replace '-', '').ToLower()
}

if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
New-Item -ItemType Directory -Force -Path $Target | Out-Null
foreach ($d in @("tool\src", "tool\bin", "plugins", "run", "reqdiscuss\codist", ".agents\plugins")) {
  New-Item -ItemType Directory -Force -Path (Join-Path $Target $d) | Out-Null
}

# 1) 骨架：AGENTS / OWNERS / marketplace
Copy-Item (Join-Path $Template "AGENTS.md") $Target
Replace-Paths (Join-Path $Target "AGENTS.md")
Copy-Item (Join-Path $Template "OWNERS.json") $Target
Copy-Item (Join-Path $Template ".agents\plugins\marketplace.json") (Join-Path $Target ".agents\plugins")
if ((Get-Content -Raw (Join-Path $Target ".agents\plugins\marketplace.json")) -match [regex]::Escape($Template)) {
  Replace-Paths (Join-Path $Target ".agents\plugins\marketplace.json")
}

# 2) 工具：当前 src/codist（只用 .py，不要 __pycache__）
$srcDst = Join-Path $Target "tool\src\codist"
New-Item -ItemType Directory -Force -Path $srcDst | Out-Null
Get-ChildItem (Join-Path $Source "src\codist") -File -Filter *.py |
  Copy-Item -Destination $srcDst
Copy-Item (Join-Path $Template "tool\bin\codist.cmd") (Join-Path $Target "tool\bin")

# 3) 插件：结构照 run3b；SKILL/AGENTS/模板用当前源；版本 0.4.0
$pluginDst = Join-Path $Target "plugins\codist"
Copy-Item (Join-Path $Template "plugins\codist") $pluginDst -Recurse
Copy-Item (Join-Path $Source "skills\codist-flow\SKILL.md") (Join-Path $pluginDst "skills\codist-flow\SKILL.md") -Force
Get-ChildItem $pluginDst -Recurse -File |
  Where-Object { $_.Extension -in @(".md", ".json") } |
  ForEach-Object {
    if ((Get-Content -Raw -Encoding UTF8 $_.FullName) -match [regex]::Escape($Template)) {
      Replace-Paths $_.FullName
    }
  }
foreach ($manifest in @((Join-Path $pluginDst ".codex-plugin\plugin.json"),
                       (Join-Path $pluginDst "plugin.json"))) {
  if (Test-Path $manifest) {
    $json = Get-Content -Raw -Encoding UTF8 $manifest | ConvertFrom-Json
    $json.version = "0.4.0"
    $json | ConvertTo-Json -Depth 10 | Set-Content -Path $manifest -Encoding UTF8
  }
}

# 4) 输入：与 run3b 同一份 30 个 md（不含 2026-11-09-review-reqs.md）
$docs = Get-ChildItem (Join-Path $Template "reqdiscuss\codist") -File -Filter *.md |
  ForEach-Object Name
foreach ($name in $docs) {
  Copy-Item (Join-Path $Source "reqdiscuss\codist\$name") (Join-Path $Target "reqdiscuss\codist")
}
$judgment = @("coverage.json", "claims.json") |
  Where-Object { Test-Path (Join-Path $Target "reqdiscuss\codist\$_") }
if ($judgment) { throw "cold-start sandbox must not ship judgments: $judgment" }

# 5) 跑批脚本与提示词（路径替换成新沙箱）
Copy-Item (Join-Path $Template "run\run-all.ps1") (Join-Path $Target "run")
Get-ChildItem (Join-Path $Template "run") -File -Filter *.prompt.md |
  Copy-Item -Destination (Join-Path $Target "run")
Get-ChildItem (Join-Path $Target "run") -File |
  Where-Object { $_.Extension -in @(".ps1", ".md") } |
  ForEach-Object { Replace-Paths $_.FullName }

# 6) 冻结记录
$toolHash = Get-TreeHash (Join-Path $Target "tool\src")
$pluginHash = Get-TreeHash $pluginDst
$toolFiles = (Get-ChildItem (Join-Path $Target "tool\src") -Recurse -File).Count
$pluginFiles = (Get-ChildItem $pluginDst -Recurse -File).Count
$docCount = (Get-ChildItem (Join-Path $Target "reqdiscuss\codist") -File -Filter *.md).Count
$freeze = @(
  "codist run4 sandbox",
  "frozen_at: $(Get-Date -Format o)",
  "tool_source_commit: $((git -C $Source rev-parse --short HEAD).Trim())",
  "tool_src_files: $toolFiles",
  "tool_src_tree_sha256: $toolHash",
  "plugin_files: $pluginFiles",
  "plugin_tree_sha256: $pluginHash",
  "plugin_version: 0.4.0",
  "reqdiscuss_md_files: $docCount",
  "judgment_files_shipped: none",
  "template: $Template"
)
Set-Content -Path (Join-Path $Target "run\00-freeze.txt") -Value ($freeze -join "`n") -Encoding UTF8
Write-Output "built $Target"
$freeze | ForEach-Object { Write-Output $_ }
