<#
.SYNOPSIS
    Compiles src/koth_playtest_v4.vmf into build/koth_playtest_v4.bsp using
    Steam's local TF2 vbsp.exe, vvis.exe, and vrad.exe, audits the compile log
    for leaks / microbrush / zero area child patch issues, and optionally copies
    the .bsp to TF2's tf/maps directory.

.EXAMPLE
    .\scripts\compile_v3.ps1
    .\scripts\compile_v3.ps1 -Fast -CopyToTf2 -RunQa
#>
[CmdletBinding()]
param(
    [string]$MapName = "",
    [string]$VmfPath = "src\koth_playtest_v5.vmf",
    [string]$BuildDir = "build",
    [string]$Tf2Dir = "",
    [switch]$Fast,
    [switch]$NoRad,
    [switch]$CopyToTf2,
    [switch]$RunQa
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($MapName) {
    $VmfPath = "src\$MapName.vmf"
}

# Resolve workspace root from script location (scripts\compile_v3.ps1 -> repo root)
$RepoRoot = Split-Path -Parent $PSScriptRoot
$ResolvedVmf = if ([System.IO.Path]::IsPathRooted($VmfPath)) { $VmfPath } else { Join-Path $RepoRoot $VmfPath }
$ResolvedBuild = if ([System.IO.Path]::IsPathRooted($BuildDir)) { $BuildDir } else { Join-Path $RepoRoot $BuildDir }

if (-not (Test-Path $ResolvedVmf)) {
    Write-Error "VMF file not found: $ResolvedVmf"
    exit 1
}

function Find-Tf2Directory {
    param([string]$Override)
    if ($Override -and (Test-Path $Override)) {
        return (Resolve-Path $Override).Path
    }

    $candidates = New-Object System.Collections.Generic.List[string]
    $regSteam = (Get-ItemProperty -Path "HKCU:\Software\Valve\Steam" -ErrorAction SilentlyContinue).SteamPath
    if ($regSteam) {
        $steamNorm = $regSteam -replace "/", "\"
        $candidates.Add((Join-Path $steamNorm "steamapps\common\Team Fortress 2"))

        # Parse libraryfolders.vdf for additional Steam library drives
        $libVdf = Join-Path $steamNorm "steamapps\libraryfolders.vdf"
        if (Test-Path $libVdf) {
            $vdfContent = Get-Content $libVdf -Raw -ErrorAction SilentlyContinue
            $matches = [regex]::Matches($vdfContent, '"path"\s+"([^"]+)"')
            foreach ($m in $matches) {
                $libPath = ($m.Groups[1].Value -replace "\\\\", "\")
                $candidates.Add((Join-Path $libPath "steamapps\common\Team Fortress 2"))
            }
        }
    }

    foreach ($drive in @("C:", "D:", "E:", "F:")) {
        $candidates.Add("$drive\Program Files (x86)\Steam\steamapps\common\Team Fortress 2")
        $candidates.Add("$drive\SteamLibrary\steamapps\common\Team Fortress 2")
    }

    foreach ($cand in ($candidates | Select-Object -Unique)) {
        if ((Test-Path (Join-Path $cand "tf\gameinfo.txt")) -and (Test-Path (Join-Path $cand "bin"))) {
            return (Resolve-Path $cand).Path
        }
    }
    return $null
}

$Tf2Root = Find-Tf2Directory -Override $Tf2Dir
if (-not $Tf2Root) {
    Write-Error "Could not locate Steam 'Team Fortress 2' installation. Pass -Tf2Dir '<path>' explicitly."
    exit 1
}

# Prefer 64-bit bin\x64 (TF2 x64 update), fall back to bin\
$BinDir = Join-Path $Tf2Root "bin\x64"
if (-not (Test-Path (Join-Path $BinDir "vbsp.exe"))) {
    $BinDir = Join-Path $Tf2Root "bin"
}

$Vbsp = Join-Path $BinDir "vbsp.exe"
$Vvis = Join-Path $BinDir "vvis.exe"
$Vrad = Join-Path $BinDir "vrad.exe"
$GameDir = Join-Path $Tf2Root "tf"

foreach ($exe in @($Vbsp, $Vvis, $Vrad)) {
    if (-not (Test-Path $exe)) {
        Write-Error "Required Source compile tool missing: $exe"
        exit 1
    }
}

New-Item -ItemType Directory -Path $ResolvedBuild -Force | Out-Null

$MapName = [System.IO.Path]::GetFileNameWithoutExtension($ResolvedVmf)
$StagedVmf = Join-Path $ResolvedBuild "$MapName.vmf"
$OutBsp = Join-Path $ResolvedBuild "$MapName.bsp"
$OutPrt = Join-Path $ResolvedBuild "$MapName.prt"
$CompileLog = Join-Path $ResolvedBuild "${MapName}_compile.log"

Write-Host "=== TF2 Map Compile: $MapName ===" -ForegroundColor Cyan
Write-Host "  TF2 Root : $Tf2Root"
Write-Host "  Bin Dir  : $BinDir"
Write-Host "  Source   : $ResolvedVmf"
Write-Host "  Output   : $OutBsp"
Write-Host "  Log      : $CompileLog"
Write-Host ""

# Stage VMF in build\ so VBSP/VVIS/VRAD emit .bsp/.prt/.lin directly into build\
Copy-Item -Path $ResolvedVmf -Destination $StagedVmf -Force

$AllLogLines = New-Object System.Collections.Generic.List[string]

function Invoke-CompileStage {
    param(
        [string]$StageName,
        [string]$ExePath,
        [string[]]$Arguments
    )
    Write-Host "[$StageName] Running: $ExePath $($Arguments -join ' ')" -ForegroundColor Yellow
    $AllLogLines.Add("===== $StageName =====")
    $AllLogLines.Add("CMD: $ExePath $($Arguments -join ' ')")

    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $output = & $ExePath @Arguments 2>&1
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prevPref

    foreach ($line in $output) {
        $AllLogLines.Add($line.ToString())
    }
    if ($code -ne 0) {
        Write-Host "[$StageName] FAILED with exit code $code" -ForegroundColor Red
        return $false
    }
    Write-Host "[$StageName] Completed (exit code 0)" -ForegroundColor Green
    return $true
}

$compileOk = $true
try {
    # 1. VBSP
    $vbspArgs = @("-game", $GameDir, $StagedVmf)
    if (-not (Invoke-CompileStage -StageName "VBSP" -ExePath $Vbsp -Arguments $vbspArgs)) {
        $compileOk = $false
    }

    # Check for immediate leak before running VVIS/VRAD
    $hasEarlyLeak = ($AllLogLines -match "\*\*\*\*\s*leaked\s*\*\*\*\*|Entity .* leaked!").Count -gt 0
    if ($hasEarlyLeak) {
        Write-Host "[ABORT] Leak detected during VBSP -- skipping VVIS and VRAD." -ForegroundColor Red
        $compileOk = $false
    }

    # 2. VVIS
    if ($compileOk) {
        $vvisArgs = @("-game", $GameDir)
        if ($Fast) { $vvisArgs += "-fast" }
        $vvisArgs += $OutBsp
        if (-not (Invoke-CompileStage -StageName "VVIS" -ExePath $Vvis -Arguments $vvisArgs)) {
            $compileOk = $false
        }
    }

    # 3. VRAD
    if ($compileOk -and (-not $NoRad)) {
        $vradArgs = @("-game", $GameDir, "-both")
        if ($Fast) { $vradArgs += "-fast" }
        $vradArgs += $OutBsp
        if (-not (Invoke-CompileStage -StageName "VRAD" -ExePath $Vrad -Arguments $vradArgs)) {
            $compileOk = $false
        }
    }
}
finally {
    # Clean up staged .vmf copy in build\ (keep .bsp, .prt, .log)
    if (Test-Path $StagedVmf) {
        Remove-Item $StagedVmf -Force -ErrorAction SilentlyContinue
    }
    $AllLogLines | Set-Content -Path $CompileLog -Encoding UTF8
}

# ---------------------------------------------------------------------------
# Parse Compile Log for Leaks, Microbrushes & Zero Area Child Patches
# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "=== Compile Log Audit ===" -ForegroundColor Cyan

$leakMatches = @($AllLogLines | Where-Object { $_ -match "\*\*\*\*\s*leaked\s*\*\*\*\*|Entity .* leaked!" })
$microbrushMatches = @($AllLogLines | Where-Object { $_ -match "microbrush|degenerate|FindPortalSide" })
$zeroPatchMatches = @($AllLogLines | Where-Object { $_ -match "zero area child patch" })
$fatalMatches = @($AllLogLines | Where-Object { $_ -match "MAX_MAP_|^Error:" })

Write-Host ("  Leaks                   : {0}" -f $leakMatches.Count) -ForegroundColor $(if ($leakMatches.Count -gt 0) { "Red" } else { "Green" })
Write-Host ("  Microbrush / Degenerate : {0}" -f $microbrushMatches.Count) -ForegroundColor $(if ($microbrushMatches.Count -gt 0) { "Yellow" } else { "Green" })
Write-Host ("  Zero Area Child Patches : {0}" -f $zeroPatchMatches.Count) -ForegroundColor $(if ($zeroPatchMatches.Count -gt 0) { "Yellow" } else { "Green" })
Write-Host ("  Fatal / MAX_MAP Errors  : {0}" -f $fatalMatches.Count) -ForegroundColor $(if ($fatalMatches.Count -gt 0) { "Red" } else { "Green" })

foreach ($m in ($leakMatches | Select-Object -First 5)) { Write-Host "    [LEAK] $m" -ForegroundColor Red }
foreach ($m in ($microbrushMatches | Select-Object -First 5)) { Write-Host "    [WARN] $m" -ForegroundColor Yellow }
foreach ($m in ($zeroPatchMatches | Select-Object -First 5)) { Write-Host "    [WARN] $m" -ForegroundColor Yellow }
foreach ($m in ($fatalMatches | Select-Object -First 5)) { Write-Host "    [ERR ] $m" -ForegroundColor Red }

if (-not $compileOk -or $leakMatches.Count -gt 0 -or $fatalMatches.Count -gt 0 -or (-not (Test-Path $OutBsp))) {
    Write-Host ""
    Write-Host "BUILD FAILED. Inspect full log: $CompileLog" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "BUILD SUCCEEDED: $OutBsp" -ForegroundColor Green
if (Test-Path $OutPrt) {
    Write-Host "Portal file generated: $OutPrt" -ForegroundColor Green
}

# Optional: Copy compiled .bsp to TF2's tf\maps folder
if ($CopyToTf2) {
    $TfMapsDir = Join-Path $GameDir "maps"
    New-Item -ItemType Directory -Path $TfMapsDir -Force | Out-Null
    $DestBsp = Join-Path $TfMapsDir "$MapName.bsp"
    Copy-Item -Path $OutBsp -Destination $DestBsp -Force
    Write-Host "Copied BSP to TF2 maps folder: $DestBsp" -ForegroundColor Cyan
}

# Optional: Run automated QA + unittest suite now that .prt exists
if ($RunQa) {
    Write-Host ""
    Write-Host "=== Running Automated QA Suite ===" -ForegroundColor Cyan
    & python (Join-Path $RepoRoot "scripts\run_qa.py") --vmf $ResolvedVmf --prt $OutPrt --with-tests
    if ($LASTEXITCODE -ne 0) {
        Write-Host "QA suite reported failures!" -ForegroundColor Red
        exit 1
    }
}

exit 0
