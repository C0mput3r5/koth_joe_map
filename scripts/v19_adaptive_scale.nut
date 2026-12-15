// TF2 VScript Adaptive Player-Count Scale Manager (v19_adaptive_scale.nut)
// Attached to logic_script "v19_scale_mgr".
// Triggered by logic_auto OnMultiNewRound -> OnRoundStart() (0.15s delay)
// and by trigger_capture_area OnCapTeam1 -> OnCapTeam1(), OnCapTeam2 -> OnCapTeam2().
//
// Tiers (active RED + BLU players, excluding spectators):
//   1. Seeding (<= 8p and mp_tournament != 1):
//      - Shuttered Exterior Pipe doorways (func_brush + func_nav_blocker + slingshots off)
//      - 90s KOTH timer, 3s attacker / 5s holder respawn waves, wind speed 360.0
//   2. Comp / Medium (9..18p or mp_tournament == 1):
//      - All routes open (Exterior Pipes + Monorail + Biodome + Underpass)
//      - 180s KOTH timer, 4s attacker / 8s holder respawn waves, wind speed 280.0
//   3. 12v12 Pub (19..24p and mp_tournament != 1):
//      - All routes open
//      - 180s KOTH timer, 4s attacker / 9s holder respawn waves, wind speed 240.0

g_Tier <- "PUB_12V12";
g_HolderWave <- 9.0;
g_AttackerWave <- 4.0;
g_NeutralWave <- 6.0;
g_KothTimer <- 180;
g_WindSpeed <- 240.0;

function CountActivePlayers() {
    local count = 0;
    local maxClients = MaxClients().tointeger();
    for (local i = 1; i <= maxClients; i++) {
        local p = PlayerInstanceFromIndex(i);
        if (p != null && p.IsValid()) {
            local team = p.GetTeam();
            if (team == 2 || team == 3) {
                count++;
            }
        }
    }
    return count;
}

function SetPipeShutters(closed) {
    if (closed) {
        EntFire("v19_pipe_shutter", "Enable", "", 0.0);
        EntFire("v19_pipe_nav_blocker", "BlockNav", "", 0.0);
        EntFire("pipe_slingshot_north", "Disable", "", 0.0);
        EntFire("pipe_slingshot_south", "Disable", "", 0.0);
    } else {
        EntFire("v19_pipe_shutter", "Disable", "", 0.0);
        EntFire("v19_pipe_nav_blocker", "UnblockNav", "", 0.0);
        EntFire("pipe_slingshot_north", "Enable", "", 0.0);
        EntFire("pipe_slingshot_south", "Enable", "", 0.0);
    }
}

function ApplyWindSpeed(speedVal) {
    local windRed = Entities.FindByName(null, "wind_red_push");
    if (windRed != null && windRed.IsValid()) {
        windRed.KeyValueFromFloat("speed", speedVal);
    }
    local windBlu = Entities.FindByName(null, "wind_blu_push");
    if (windBlu != null && windBlu.IsValid()) {
        windBlu.KeyValueFromFloat("speed", speedVal);
    }
}

function ApplyKothTimers(seconds) {
    local secStr = seconds.tostring();
    local kothLogic = Entities.FindByClassname(null, "tf_logic_koth");
    if (kothLogic != null && kothLogic.IsValid()) {
        EntFireByHandle(kothLogic, "SetRedTimer", secStr, 0.0, null, null);
        EntFireByHandle(kothLogic, "SetBlueTimer", secStr, 0.0, null, null);
    } else {
        EntFire("koth_logic", "SetRedTimer", secStr, 0.0);
        EntFire("koth_logic", "SetBlueTimer", secStr, 0.0);
    }
}

function OnRoundStart() {
    local inWaiting = 0;
    try {
        inWaiting = GameRules_GetProp("m_bInWaitingForPlayers");
    } catch (e) {
        inWaiting = 0;
    }

    if (inWaiting) {
        // Keep all routes open during Waiting For Players warmup
        g_Tier = "WARMUP";
        g_HolderWave = 9.0;
        g_AttackerWave = 4.0;
        g_NeutralWave = 6.0;
        SetPipeShutters(false);
        ApplyWindSpeed(240.0);
        printl("[v19_scale] WaitingForPlayers active: routes open, default settings");
        return;
    }

    local activePlayers = CountActivePlayers();
    local isTournament = 0;
    try {
        isTournament = Convars.GetInt("mp_tournament");
    } catch (e) {
        isTournament = 0;
    }

    local closePipes = false;
    if (isTournament == 1) {
        g_Tier = "COMP_MED";
        g_KothTimer = 180;
        g_AttackerWave = 4.0;
        g_HolderWave = 8.0;
        g_NeutralWave = 6.0;
        g_WindSpeed = 280.0;
        closePipes = false;
    } else if (activePlayers <= 8) {
        g_Tier = "SEEDING";
        g_KothTimer = 90;
        g_AttackerWave = 3.0;
        g_HolderWave = 5.0;
        g_NeutralWave = 4.0;
        g_WindSpeed = 360.0;
        closePipes = true;
    } else if (activePlayers <= 18) {
        g_Tier = "COMP_MED";
        g_KothTimer = 180;
        g_AttackerWave = 4.0;
        g_HolderWave = 8.0;
        g_NeutralWave = 6.0;
        g_WindSpeed = 280.0;
        closePipes = false;
    } else {
        g_Tier = "PUB_12V12";
        g_KothTimer = 180;
        g_AttackerWave = 4.0;
        g_HolderWave = 9.0;
        g_NeutralWave = 6.0;
        g_WindSpeed = 240.0;
        closePipes = false;
    }

    SetPipeShutters(closePipes);
    ApplyKothTimers(g_KothTimer);
    ApplyWindSpeed(g_WindSpeed);

    local neutralStr = format("%.1f", g_NeutralWave);
    EntFire("koth_gamerules", "SetRedTeamRespawnWaveTime", neutralStr, 0.0);
    EntFire("koth_gamerules", "SetBlueTeamRespawnWaveTime", neutralStr, 0.0);

    printl(format("[v19_scale] players=%d tournament=%d tier=%s pipes_closed=%s timer=%ds waves=%.0fs/%.0fs wind=%.0f",
        activePlayers, isTournament, g_Tier, closePipes ? "true" : "false",
        g_KothTimer, g_AttackerWave, g_HolderWave, g_WindSpeed));
}

function OnCapTeam1() {
    // RED captured CP: RED = holder, BLU = attacker
    EntFire("koth_gamerules", "SetRedTeamRespawnWaveTime", format("%.1f", g_HolderWave), 0.0);
    EntFire("koth_gamerules", "SetBlueTeamRespawnWaveTime", format("%.1f", g_AttackerWave), 0.0);
}

function OnCapTeam2() {
    // BLU captured CP: BLU = holder, RED = attacker
    EntFire("koth_gamerules", "SetBlueTeamRespawnWaveTime", format("%.1f", g_HolderWave), 0.0);
    EntFire("koth_gamerules", "SetRedTeamRespawnWaveTime", format("%.1f", g_AttackerWave), 0.0);
}
