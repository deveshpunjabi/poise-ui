$ErrorActionPreference = "Stop"

$DryRun = $false
$Force = $false
$TargetDir = Join-Path ".claude" (Join-Path "skills" "poise-ui")

$i = 0
while ($i -lt $args.Count) {
    $arg = [string]$args[$i]
    if ($arg -eq "--dry-run") {
        $DryRun = $true
        $i += 1
    }
    elseif ($arg -eq "--force") {
        $Force = $true
        $i += 1
    }
    elseif ($arg -eq "--target") {
        if ($i + 1 -ge $args.Count) {
            [Console]::Error.WriteLine("Error: --target requires a directory argument")
            exit 2
        }
        $TargetDir = [string]$args[$i + 1]
        $i += 2
    }
    elseif ($arg.StartsWith("--target=")) {
        $TargetDir = $arg.Substring("--target=".Length)
        $i += 1
    }
    elseif ($arg -eq "-h" -or $arg -eq "--help") {
        Write-Output "Usage: ./install.ps1 [--dry-run] [--force] [--target <dir>]"
        exit 0
    }
    else {
        [Console]::Error.WriteLine("Unknown argument: $arg")
        exit 2
    }
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SrcDir = Join-Path $ScriptDir (Join-Path ".agents" (Join-Path "skills" "poise-ui"))

if (-not (Test-Path $SrcDir)) {
    [Console]::Error.WriteLine("Error: skill source directory not found: $SrcDir")
    exit 1
}

$Normalized = $TargetDir.Trim().TrimEnd('\', '/')
$HomeNorm = if ($env:USERPROFILE) { $env:USERPROFILE.TrimEnd('\', '/') } else { "" }
if (-not $Normalized -or $Normalized -in @(".", "..", "~") -or $Normalized -match '^[A-Za-z]:$' -or ($HomeNorm -and $Normalized -eq $HomeNorm)) {
    [Console]::Error.WriteLine("Error: refusing unsafe --target directory: '$TargetDir'")
    exit 2
}

if ($DryRun) {
    Write-Output "[dry-run] Would copy '$SrcDir' -> '$TargetDir'"
    exit 0
}

if ((Test-Path $TargetDir) -and (-not $Force) -and (-not (Test-Path (Join-Path $TargetDir "SKILL.md")))) {
    [Console]::Error.WriteLine("Error: target '$TargetDir' already exists and is not a skill directory (pass --force to overwrite)")
    exit 2
}

$ParentDir = Split-Path -Parent $TargetDir
if ($ParentDir -and -not (Test-Path $ParentDir)) {
    New-Item -ItemType Directory -Path $ParentDir -Force | Out-Null
}
if (Test-Path $TargetDir) {
    Remove-Item -Recurse -Force $TargetDir
}
Copy-Item -Recurse -Force -Path $SrcDir -Destination $TargetDir
Write-Output "Installed poise-ui to $TargetDir"
