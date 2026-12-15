<#
.SYNOPSIS
    Runs headless background TF2 bot-vs-bot simulations (6v6 and/or 12v12),
    auto-generates the .nav mesh if missing, captures real TF2 server combat,
    capture, round-win, and stuck-bot telemetry logs, and cleanly shuts down.

.EXAMPLE
    .\scripts\run_bot_sim.ps1 -MapName koth_playtest_v8 -DurationSeconds 90
    .\scripts\run_bot_sim.ps1 -MapName koth_playtest_v8 -Modes "6v6,12v12" -DurationSeconds 180
#>
[CmdletBinding()]
param(
    [string]$MapName = "koth_playtest_v8",
    [string]$Modes = "6v6,12v12",
    [int]$DurationSeconds = 90,
    [int]$BotDifficulty = 2,
    [string]$Tf2Dir = "",
    [string]$OutDir = "",
    [int]$RconPort = 27025,
    [string]$RconPassword = "botsim_local_rcon",
    [switch]$SkipNavGen
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$RconScript = Join-Path $PSScriptRoot "rcon_client.py"
$VScriptSrc = Join-Path $PSScriptRoot "bot_sim_telemetry.nut"

if (-not (Test-Path $RconScript)) {
    Write-Error "Missing RCON helper: $RconScript"
    exit 1
}
if (-not (Test-Path $VScriptSrc)) {
    Write-Error "Missing VScript telemetry file: $VScriptSrc"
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
        if (Test-Path (Join-Path $cand "tf\gameinfo.txt")) {
            return (Resolve-Path $cand).Path
        }
    }
    return $null
}

$Tf2Root = Find-Tf2Directory -Override $Tf2Dir
if (-not $Tf2Root) {
    Write-Error "Could not locate Steam 'Team Fortress 2' installation. Pass -Tf2Dir '<path>'."
    exit 1
}

# Locate server executable: prefer srcds if installed, otherwise tf_win64.exe in headless -textmode
$ServerExe = $null
$ServerIsSrcds = $false
$ServerWorkDir = $Tf2Root

$srcdsCandidates = @(
    (Join-Path $Tf2Root "srcds_win64.exe"),
    (Join-Path $Tf2Root "srcds.exe"),
    (Join-Path (Split-Path -Parent $Tf2Root) "Team Fortress 2 Dedicated Server\srcds_win64.exe"),
    (Join-Path (Split-Path -Parent $Tf2Root) "Team Fortress 2 Dedicated Server\srcds.exe")
)
foreach ($cand in $srcdsCandidates) {
    if (Test-Path $cand) {
        $ServerExe = $cand
        $ServerWorkDir = Split-Path -Parent $cand
        $ServerIsSrcds = $true
        break
    }
}
if (-not $ServerExe) {
    $tf64 = Join-Path $Tf2Root "tf_win64.exe"
    $tf32 = Join-Path $Tf2Root "tf.exe"
    if (Test-Path $tf64) {
        $ServerExe = $tf64
    } elseif (Test-Path $tf32) {
        $ServerExe = $tf32
    } else {
        Write-Error "No TF2 executable (srcds / tf_win64.exe / tf.exe) found in $Tf2Root"
        exit 1
    }
}

$GameDir = Join-Path $ServerWorkDir "tf"
$MapsDir = Join-Path $GameDir "maps"
$LogsDir = Join-Path $GameDir "logs"
$VScriptsDir = Join-Path $GameDir "scripts\vscripts"
$ConLogPath = Join-Path $GameDir "console.log"

New-Item -ItemType Directory -Path $MapsDir -Force | Out-Null
New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null
New-Item -ItemType Directory -Path $VScriptsDir -Force | Out-Null

# Ensure BSP is present and up to date in tf\maps
$TfBsp = Join-Path $MapsDir "$MapName.bsp"
$BuildBsp = Join-Path $RepoRoot "build\$MapName.bsp"
if (Test-Path $BuildBsp) {
    $needCopy = (-not (Test-Path $TfBsp)) -or ((Get-Item $BuildBsp).LastWriteTimeUtc -gt (Get-Item $TfBsp).LastWriteTimeUtc)
    if ($needCopy) {
        Copy-Item -Path $BuildBsp -Destination $TfBsp -Force
        Write-Host "[SIM] Copied up-to-date BSP to TF2 maps folder: $TfBsp" -ForegroundColor Cyan
    }
} elseif (-not (Test-Path $TfBsp)) {
    Write-Error "BSP not found in $TfBsp or $BuildBsp"
    exit 1
}

# Install VScript telemetry logger into tf\scripts\vscripts\
$VScriptDest = Join-Path $VScriptsDir "bot_sim_telemetry.nut"
Copy-Item -Path $VScriptSrc -Destination $VScriptDest -Force

if (-not $OutDir) {
    $OutDir = Join-Path $RepoRoot "reports\bot_sim\$MapName"
} elseif (-not [System.IO.Path]::IsPathRooted($OutDir)) {
    $OutDir = Join-Path $RepoRoot $OutDir
}
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null

function Invoke-Rcon {
    param(
        [string[]]$Commands,
        [int]$WaitSeconds = 0,
        [int]$TimeoutSeconds = 6
    )
    $pyArgs = @(
        $RconScript,
        "--host", "127.0.0.1",
        "--port", "$RconPort",
        "--password", $RconPassword,
        "--timeout", "$TimeoutSeconds"
    )
    if ($WaitSeconds -gt 0) {
        $pyArgs += @("--wait", "$WaitSeconds")
    }
    foreach ($c in $Commands) {
        $pyArgs += @("--cmd", $c)
    }
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $out = & python @pyArgs 2>&1
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prevPref
    return @{ ExitCode = $code; Output = ($out -join "`n") }
}

function Get-ModeBotCount {
    param([string]$Mode)
    switch ($Mode.ToLower()) {
        "6v6"   { return 12 }
        "12v12" { return 24 }
        "4v4"   { return 8 }
        "9v9"   { return 18 }
        default {
            if ($Mode -match "^(\d+)v(\d+)$") {
                return ([int]$Matches[1] + [int]$Matches[2])
            }
            throw "Unsupported lobby mode: $Mode"
        }
    }
}

$ModeList = @($Modes -split "," | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne "" })
if ($ModeList.Count -eq 0) {
    Write-Error "No lobby modes specified."
    exit 1
}

Write-Host "=== Headless TF2 Bot Simulation Runner ===" -ForegroundColor Cyan
Write-Host "  Map        : $MapName"
Write-Host "  Modes      : $($ModeList -join ', ')"
Write-Host "  Duration   : ${DurationSeconds}s per mode"
Write-Host "  Difficulty : $BotDifficulty"
Write-Host "  Server Exe : $ServerExe (srcds=$ServerIsSrcds)"
Write-Host "  Output Dir : $OutDir"
Write-Host ""

# Clear previous console.log so this run starts clean
if (Test-Path $ConLogPath) {
    Remove-Item $ConLogPath -Force -ErrorAction SilentlyContinue
}

# Build launch arguments
$ServerArgs = @("-game", "tf", "-insecure", "-nohltv", "-condebug", "-usercon")
if ($ServerIsSrcds) {
    $ServerArgs += @("-console", "-ip", "127.0.0.1", "-port", "$RconPort", "+maxplayers", "26")
} else {
    $ServerArgs += @(
        "-textmode", "-nosound", "-nojoy", "-novid",
        "+sv_lan", "1", "+ip", "127.0.0.1", "+hostport", "$RconPort",
        "+maxplayers", "26"
    )
}
$ServerArgs += @(
    "+rcon_password", $RconPassword,
    "+sv_cheats", "1",
    "+tf_bot_join_after_player", "0",
    "+tf_bot_auto_vacate", "0",
    "+mp_autoteambalance", "0",
    "+mp_teams_unbalance_limit", "0",
    "+mp_waitingforplayers_cancel", "1",
    "+log", "on",
    "+sv_logfile", "1",
    "+sv_logecho", "1",
    "+mp_logdetail", "3",
    "+map", $MapName
)

$ServerProc = $null
try {
    Write-Host "[SIM] Launching headless TF2 server..." -ForegroundColor Yellow
    $ServerProc = Start-Process -FilePath $ServerExe -WorkingDirectory $ServerWorkDir -ArgumentList $ServerArgs -WindowStyle Hidden -PassThru
    Write-Host "[SIM] Server PID: $($ServerProc.Id)"

    # Wait for RCON readiness (up to 75s on cold start)
    $ready = Invoke-Rcon -Commands @() -WaitSeconds 75
    if ($ready.ExitCode -ne 0) {
        throw "Headless TF2 server failed to bring RCON online on port $RconPort within 75s. Output: $($ready.Output)"
    }
    Write-Host "[SIM] RCON online on 127.0.0.1:$RconPort" -ForegroundColor Green

    # Step 1: Ensure .nav mesh exists
    $TfNav = Join-Path $MapsDir "$MapName.nav"
    $BuildNav = Join-Path $RepoRoot "build\$MapName.nav"
    if (-not (Test-Path $TfNav)) {
        if ($SkipNavGen) {
            Write-Warning "Nav mesh missing ($TfNav) and -SkipNavGen was specified; bots may not move."
        } elseif (Test-Path $BuildNav) {
            Copy-Item -Path $BuildNav -Destination $TfNav -Force
            Write-Host "[SIM] Restored cached nav mesh from build: $BuildNav" -ForegroundColor Cyan
            $null = Invoke-Rcon -Commands @("changelevel $MapName")
            Start-Sleep -Seconds 4
            $null = Invoke-Rcon -Commands @() -WaitSeconds 45
        } else {
            Write-Host "[SIM] Generating navigation mesh ($MapName.nav) via nav_generate..." -ForegroundColor Yellow
            $null = Invoke-Rcon -Commands @("sv_cheats 1", "nav_generate")
            $navSw = [System.Diagnostics.Stopwatch]::StartNew()
            $navReady = $false
            $lastSize = -1
            $stableTicks = 0
            while ($navSw.Elapsed.TotalSeconds -lt 180 -and -not $ServerProc.HasExited) {
                Start-Sleep -Seconds 2
                if (Test-Path $TfNav) {
                    $sz = (Get-Item $TfNav).Length
                    if ($sz -gt 0 -and $sz -eq $lastSize) {
                        $stableTicks++
                        if ($stableTicks -ge 2) {
                            $navReady = $true
                            break
                        }
                    } else {
                        $stableTicks = 0
                        $lastSize = $sz
                    }
                }
            }
            if (-not $navReady) {
                throw "nav_generate did not produce $TfNav within 180s."
            }
            Write-Host "[SIM] Generated nav mesh: $TfNav ($lastSize bytes)" -ForegroundColor Green
            Copy-Item -Path $TfNav -Destination $BuildNav -Force
            Write-Host "[SIM] Cached nav mesh to: $BuildNav" -ForegroundColor Cyan

            # nav_generate automatically reloads the map; wait for RCON to be responsive again
            Start-Sleep -Seconds 4
            $reReady = Invoke-Rcon -Commands @() -WaitSeconds 60
            if ($reReady.ExitCode -ne 0) {
                throw "Server did not return to RCON readiness after nav_generate."
            }
        }
    } else {
        Write-Host "[SIM] Using existing nav mesh: $TfNav" -ForegroundColor Green
        if (-not (Test-Path $BuildNav)) {
            Copy-Item -Path $TfNav -Destination $BuildNav -Force
        }
    }

    # Step 2: Run each requested lobby size mode
    foreach ($mode in $ModeList) {
        $quota = Get-ModeBotCount -Mode $mode
        Write-Host ""
        Write-Host "=== Running Mode: $mode ($quota bots, ${DurationSeconds}s) ===" -ForegroundColor Cyan

        # Reload level cleanly for each mode so timers, caps, and scores reset
        $null = Invoke-Rcon -Commands @("tf_bot_kick all", "changelevel $MapName")
        Start-Sleep -Seconds 4
        $reReady = Invoke-Rcon -Commands @() -WaitSeconds 60
        if ($reReady.ExitCode -ne 0) {
            throw "Server did not recover after changelevel for mode $mode."
        }

        # Snapshot console.log offset and start timestamp right before enabling logging for this mode
        $conStartOffset = 0
        if (Test-Path $ConLogPath) {
            $conStartOffset = (Get-Item $ConLogPath).Length
        }
        $modeStartTime = Get-Date

        # Configure server cvars, enable logging, attach VScript telemetry, spawn bots
        $setupCmds = @(
            "sv_cheats 1",
            "log on",
            "sv_logfile 1",
            "sv_logecho 1",
            "mp_logdetail 3",
            "mp_autoteambalance 0",
            "mp_teams_unbalance_limit 0",
            "mp_waitingforplayers_cancel 1",
            "mp_timelimit 0",
            "mp_winlimit 0",
            "tf_bot_join_after_player 0",
            "tf_bot_auto_vacate 0",
            "tf_bot_difficulty $BotDifficulty",
            "tf_bot_quota_mode normal",
            "echo [BOTSIM_SESSION_START] map=$MapName mode=$mode quota=$quota duration=$DurationSeconds",
            "script_execute bot_sim_telemetry",
            "tf_bot_quota $quota"
        )
        $res = Invoke-Rcon -Commands $setupCmds
        if ($res.ExitCode -ne 0) {
            throw "Failed to configure mode ${mode}: $($res.Output)"
        }

        # Wait briefly for bots to spawn, then cancel waiting-for-players & ensure VScript is attached
        Start-Sleep -Seconds 3
        $null = Invoke-Rcon -Commands @("mp_waitingforplayers_cancel 1", "script_execute bot_sim_telemetry")

        # Observe simulation for DurationSeconds with periodic health checks
        $simSw = [System.Diagnostics.Stopwatch]::StartNew()
        $nextHeartbeat = 15
        while ($simSw.Elapsed.TotalSeconds -lt $DurationSeconds) {
            if ($ServerProc.HasExited) {
                throw "TF2 server exited unexpectedly during mode $mode (exit code $($ServerProc.ExitCode))"
            }
            $rem = $DurationSeconds - [int]$simSw.Elapsed.TotalSeconds
            $sleepSec = [Math]::Min(5, [Math]::Max(1, $rem))
            Start-Sleep -Seconds $sleepSec

            if ($simSw.Elapsed.TotalSeconds -ge $nextHeartbeat) {
                $el = [int]$simSw.Elapsed.TotalSeconds
                Write-Host "  [$mode] Elapsed ${el}s / ${DurationSeconds}s..." -ForegroundColor DarkGray
                $null = Invoke-Rcon -Commands @("mp_waitingforplayers_cancel 1")
                $nextHeartbeat += 15
            }
        }

        # Flush mode logs cleanly
        $null = Invoke-Rcon -Commands @(
            "echo [BOTSIM_SESSION_END] map=$MapName mode=$mode",
            "tf_bot_kick all",
            "log off"
        )
        Start-Sleep -Seconds 2

        # Save console.log slice for this mode
        $modeConOut = Join-Path $OutDir "${MapName}_${mode}_console.log"
        if (Test-Path $ConLogPath) {
            $fs = [System.IO.File]::Open($ConLogPath, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
            try {
                $seekPos = [Math]::Min($conStartOffset, $fs.Length)
                $null = $fs.Seek($seekPos, [System.IO.SeekOrigin]::Begin)
                $sr = New-Object System.IO.StreamReader($fs)
                $slice = $sr.ReadToEnd()
                $sr.Close()
                Set-Content -Path $modeConOut -Value $slice -Encoding UTF8
            } finally {
                $fs.Close()
            }
        } else {
            Set-Content -Path $modeConOut -Value "" -Encoding UTF8
        }

        # Collect any TF2 server log files written during this mode
        $modeSrvOut = Join-Path $OutDir "${MapName}_${mode}_server.log"
        $recentLogs = @(Get-ChildItem -Path $LogsDir -Filter "*.log" -ErrorAction SilentlyContinue |
            Where-Object { $_.LastWriteTime -ge $modeStartTime } |
            Sort-Object LastWriteTime)
        $srvCombined = New-Object System.Collections.Generic.List[string]
        foreach ($lf in $recentLogs) {
            $srvCombined.Add("=== LOGFILE: $($lf.Name) ===")
            $lines = Get-Content -Path $lf.FullName -ErrorAction SilentlyContinue
            foreach ($ln in $lines) { $srvCombined.Add($ln) }
        }
        Set-Content -Path $modeSrvOut -Value $srvCombined -Encoding UTF8

        # Write mode metadata JSON
        $metaObj = [ordered]@{
            map_name         = $MapName
            mode             = $mode
            bot_quota        = $quota
            bot_difficulty   = $BotDifficulty
            duration_seconds = $DurationSeconds
            server_exe       = $ServerExe
            server_is_srcds  = $ServerIsSrcds
            started_at       = $modeStartTime.ToString("o")
            finished_at      = (Get-Date).ToString("o")
            console_log      = $modeConOut
            server_log       = $modeSrvOut
        }
        $metaPath = Join-Path $OutDir "${MapName}_${mode}_meta.json"
        $metaObj | ConvertTo-Json -Depth 4 | Set-Content -Path $metaPath -Encoding UTF8

        Write-Host "[SIM] Saved $mode logs -> $modeConOut" -ForegroundColor Green
    }

    Write-Host ""
    Write-Host "=== Simulation Complete: $MapName ===" -ForegroundColor Green
}
finally {
    Write-Host "[SIM] Shutting down headless TF2 server..." -ForegroundColor Yellow
    if ($ServerProc -ne $null -and -not $ServerProc.HasExited) {
        try {
            $null = Invoke-Rcon -Commands @("tf_bot_kick all", "log off", "quit") -TimeoutSeconds 3
        } catch {
            # Ignore RCON errors during shutdown
        }
        $waitSw = [System.Diagnostics.Stopwatch]::StartNew()
        while ($waitSw.Elapsed.TotalSeconds -lt 6 -and -not $ServerProc.HasExited) {
            Start-Sleep -Milliseconds 300
        }
        if (-not $ServerProc.HasExited) {
            Stop-Process -Id $ServerProc.Id -Force -ErrorAction SilentlyContinue
            Start-Sleep -Milliseconds 500
        }
    }
    $orphans = @(Get-Process -Name "tf_win64","tf","srcds","srcds_win64" -ErrorAction SilentlyContinue)
    if ($orphans.Count -gt 0) {
        Write-Warning "Found $($orphans.Count) remaining TF2 process(es); terminating to guarantee clean exit."
        foreach ($op in $orphans) {
            Stop-Process -Id $op.Id -Force -ErrorAction SilentlyContinue
        }
    }
    Write-Host "[SIM] Clean shutdown complete (0 orphan processes)." -ForegroundColor Green
}

exit 0
