[CmdletBinding()]
param(
    [string]$Repo = "Bihandu-De-Silva/DCheck",
    [string]$IssuesPath = ".\ISSUES.md",
    [string]$TempDir = ".\.gh-issues-tmp",
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $IssuesPath)) {
    throw "ISSUES.md not found at: $IssuesPath"
}

$rawText = Get-Content -LiteralPath $IssuesPath -Raw -Encoding UTF8
$lines = $rawText -split "\r?\n"

$issues = New-Object System.Collections.Generic.List[object]
$current = $null
$inFence = $false
$bodyLines = New-Object System.Collections.Generic.List[string]

for ($i = 0; $i -lt $lines.Count; $i++) {
    $line = $lines[$i]

    if ($line -match '^### #(\d+)\s+[—-]\s+(.+)$') {
        if ($null -ne $current) { $issues.Add($current) }
        $current = [PSCustomObject]@{
            Number    = [int]$Matches[1]
            Title     = $Matches[2].Trim()
            Milestone = ""
            Labels    = @()
            Body      = ""
        }
        $inFence = $false
        $bodyLines.Clear()
        continue
    }

    if ($null -eq $current) { continue }

    if (-not $inFence) {
        if ($line -match '^\-\s+\*\*Milestone:\*\*\s+(.+)$') {
            $current.Milestone = $Matches[1].Trim()
        }
        elseif ($line -match '^\-\s+\*\*Labels:\*\*\s+(.+)$') {
            $current.Labels = @(
                $Matches[1].Split(",") |
                ForEach-Object { $_.Trim().Trim("``") } |
                Where-Object { $_ -ne "" }
            )
        }
        elseif ($line -match '^```markdown\s*$') {$inFence = $true; $bodyLines.Clear()
        }
    }
    else {
        if ($line -match '^```\s*$') {
            $current.Body = ($bodyLines -join "`n")
            $inFence = $false
        }
        else {
            $bodyLines.Add($line)
        }
    }
}

if ($null -ne $current) { $issues.Add($current) }

$ordered = @($issues | Sort-Object Number)
if ($ordered.Count -eq 0) {
    throw "No issues parsed from $IssuesPath"
}

Write-Host "Parsed $($ordered.Count) issues from $IssuesPath"

if (-not $DryRun) {
    New-Item -ItemType Directory -Path $TempDir -Force | Out-Null
}

foreach ($issue in $ordered) {
    if ([string]::IsNullOrWhiteSpace($issue.Body)) {
        throw "Issue #$($issue.Number) ('$($issue.Title)') has an empty body."
    }

    $bodyFile = Join-Path $TempDir ("issue-{0:D2}.md" -f $issue.Number)
    if (-not $DryRun) {
        [System.IO.File]::WriteAllText($bodyFile, $issue.Body, [System.Text.UTF8Encoding]::new($false))
    }

    $ghArgs = @(
        "issue", "create",
        "--repo", $Repo,
        "--title", $issue.Title,
        "--body-file", $bodyFile
    )

    if (-not [string]::IsNullOrWhiteSpace($issue.Milestone)) {
        $ghArgs += @("--milestone", $issue.Milestone)
    }

    foreach ($lbl in $issue.Labels) {
        $ghArgs += @("--label", $lbl)
    }

    if ($DryRun) {
        Write-Host ("[DRY-RUN] #{0}: {1} | milestone='{2}' | labels=[{3}]" -f `
            $issue.Number, $issue.Title, $issue.Milestone, ($issue.Labels -join ", "))
    }
    else {
        Write-Host ("Creating #{0}: {1}" -f $issue.Number, $issue.Title)
        $createdUrl = & gh @ghArgs
        Write-Host ("  -> {0}" -f $createdUrl)
    }
}
