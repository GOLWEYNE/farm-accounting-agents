# Runs the two acceptance tests of the agent team and saves the answers in agent-output/tests/.
# Usage:  .\test-agents.ps1            (uses "claude" from PATH)
#         .\test-agents.ps1 -Claude "C:\path\to\claude.exe"
param([string]$Claude = "claude")

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force "agent-output\tests" | Out-Null
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$allowed = @(
  "Read", "Grep", "Glob", "Write", "Edit", "Agent", "WebSearch", "WebFetch",
  "Bash(python:*)", "Bash(python3:*)", "Bash(py:*)", "Bash(pip:*)", "Bash(mkdir:*)", "Bash(ls:*)", "Bash(cd:*)", "Bash(cat:*)"
)

$tests = @(
  @{ name = "1-feed-allocation"; prompt = "Verify the feed allocation table in kx-buhgalteria/kx-zhem-shop-2026-2027.md: conditional heads, shares, every amount and all totals. Delegate the arithmetic to intercompany-reconciler. Report differences and QUESTIONS." },
  @{ name = "2-asset-audit-kx"; prompt = "Run the asset-registry-auditor on the profile of the КХ farm (kx-buhgalteria/kx-profili.md) and report what it finds: totals, duplicates, missing documents, dates, тексеру керек items. End with QUESTIONS." }
)

foreach ($t in $tests) {
  $out = "agent-output\tests\$($t.name).md"
  Write-Host ""
  Write-Host "===== TEST $($t.name) =====" -ForegroundColor Cyan
  $result = & $Claude --agent chief-farm-accountant -p $t.prompt --allowedTools $allowed
  $result | Write-Host
  $result | Out-File -FilePath $out -Encoding utf8
  Write-Host "----- saved to $out -----" -ForegroundColor DarkGray
}
