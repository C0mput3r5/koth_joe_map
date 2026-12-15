// TF2 VScript Adaptive Player-Count Scale Manager (v22_adaptive_scale.nut)
// Attached to logic_script "v22_scale_mgr".
// Triggered by logic_auto OnMultiNewRound -> OnRoundStart() (0.15s delay)
// and by trigger_capture_area OnCapTeam1 -> OnCapTeam1(), OnCapTeam2 -> OnCapTeam2().
//
// Tiers (active RED + BLU players, excluding spectators):
//   1. Seeding (<= 8p and mp_tournament != 1):
//      - 90s KOTH timer, 3s attacker / 5s holder respawn waves (4s neutral)
//   2. Comp / Medium (9..18p or mp_tournament == 1):
//      - 180s KOTH timer, 4s attacker / 8s holder respawn waves (6s neutral)
//   3. 12v12 Pub (19..24p and mp_tournament != 1):
//      - 180s KOTH timer, 4s attacker / 9s holder respawn waves (6s neutral)

g_Tier <- "PUB_12V12";
g_HolderWave <- 9.0;
g_AttackerWave <- 4.0;
g_NeutralWave <- 6.0;
g_KothTimer <- 180;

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
        g_Tier = "WARMUP";
        g_HolderWave = 9.0;
        g_AttackerWave = 4.0;
        g_NeutralWave = 6.0;
        printl("[v22_scale] WaitingForPlayers active: default warmup settings");
        return;
    }

    local activePlayers = CountActivePlayers();
    local isTournament = 0;
    try {
        isTournament = Convars.GetInt("mp_tournament");
    } catch (e) {
        isTournament = 0;
    }

    if (isTournament == 1) {
        g_Tier = "COMP_MED";
        g_KothTimer = 180;
        g_AttackerWave = 4.0;
        g_HolderWave = 8.0;
        g_NeutralWave = 6.0;
    } else if (activePlayers <= 8) {
        g_Tier = "SEEDING";
        g_KothTimer = 90;
        g_AttackerWave = 3.0;
        g_HolderWave = 5.0;
        g_NeutralWave = 4.0;
    } else if (activePlayers <= 18) {
        g_Tier = "COMP_MED";
        g_KothTimer = 180;
        g_AttackerWave = 4.0;
        g_HolderWave = 8.0;
        g_NeutralWave = 6.0;
    } else {
        g_Tier = "PUB_12V12";
        g_KothTimer = 180;
        g_AttackerWave = 4.0;
        g_HolderWave = 9.0;
        g_NeutralWave = 6.0;
    }

    ApplyKothTimers(g_KothTimer);

    local neutralStr = format("%.1f", g_NeutralWave);
    EntFire("koth_gamerules", "SetRedTeamRespawnWaveTime", neutralStr, 0.0);
    EntFire("koth_gamerules", "SetBlueTeamRespawnWaveTime", neutralStr, 0.0);

    printl(format("[v22_scale] players=%d tournament=%d tier=%s timer=%ds waves=%.0fs/%.0fs",
        activePlayers, isTournament, g_Tier, g_KothTimer, g_AttackerWave, g_HolderWave));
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
