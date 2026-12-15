// TF2 VScript Bot Simulation Telemetry Logger (`bot_sim_telemetry.nut`)
// Emits structured single-line telemetry records to console.log for parsing by
// scripts/analyze_bot_telemetry.py. Safe to re-execute across round restarts.

const BOTSIM_SAMPLE_INTERVAL = 2.0;
const BOTSIM_STUCK_DIST = 32.0;
const BOTSIM_STUCK_SECS = 6.0;

::BotSimClassNames <- {
    [0] = "unknown",
    [1] = "scout",
    [2] = "sniper",
    [3] = "soldier",
    [4] = "demoman",
    [5] = "medic",
    [6] = "heavy",
    [7] = "pyro",
    [8] = "spy",
    [9] = "engineer"
};

::BotSimTeamName <- function(team) {
    if (team == 2) return "RED";
    if (team == 3) return "BLU";
    return "SPEC";
};

::BotSimClassName <- function(cls) {
    if (cls in ::BotSimClassNames) return ::BotSimClassNames[cls];
    return "unknown";
};

::BotSimFmtVec <- function(v) {
    return format("%.1f %.1f %.1f", v.x, v.y, v.z);
};

// Track last positions for stuck-bot detection: entindex -> {x, y, z, since, reported}
if (!("BotSimTrack" in getroottable())) {
    ::BotSimTrack <- {};
}
::BotSimNextSample <- 0.0;

// Clean up any prior listener table before re-registering
if ("BotSimEvents" in getroottable()) {
    delete ::BotSimEvents;
}

::BotSimEvents <- {
    OnGameEvent_player_death = function(params) {
        try {
            local victim = ("userid" in params) ? GetPlayerFromUserID(params.userid) : null;
            local attacker = ("attacker" in params) ? GetPlayerFromUserID(params.attacker) : null;
            local weapon = ("weapon" in params) ? params.weapon : "unknown";

            local vTeam = "SPEC";
            local vCls = "unknown";
            local vPos = "0.0 0.0 0.0";
            local vUid = ("userid" in params) ? params.userid : -1;
            if (victim != null && victim.IsValid()) {
                vTeam = ::BotSimTeamName(victim.GetTeam());
                vCls = ::BotSimClassName(victim.GetPlayerClass());
                vPos = ::BotSimFmtVec(victim.GetOrigin());
                local vIdx = victim.entindex();
                if (vIdx in ::BotSimTrack) {
                    delete ::BotSimTrack[vIdx];
                }
            }

            local aTeam = "WORLD";
            local aCls = "world";
            local aPos = vPos;
            local aUid = ("attacker" in params) ? params.attacker : -1;
            if (attacker != null && attacker.IsValid()) {
                aTeam = ::BotSimTeamName(attacker.GetTeam());
                aCls = ::BotSimClassName(attacker.GetPlayerClass());
                aPos = ::BotSimFmtVec(attacker.GetOrigin());
            }

            printl(format("[BOTSIM_KILL] t=%.2f a_uid=%d a_team=%s a_class=%s a_pos=(%s) v_uid=%d v_team=%s v_class=%s v_pos=(%s) weapon=%s",
                Time(), aUid, aTeam, aCls, aPos, vUid, vTeam, vCls, vPos, weapon));
        } catch (e) {
            printl("[BOTSIM_ERR] player_death: " + e);
        }
    }

    OnGameEvent_teamplay_point_captured = function(params) {
        try {
            local team = ("team" in params) ? ::BotSimTeamName(params.team) : "UNKNOWN";
            local cpname = ("cpname" in params) ? params.cpname : "cp";
            local cp = ("cp" in params) ? params.cp : 0;
            printl(format("[BOTSIM_CAP] t=%.2f team=%s cp=%d cpname=%s", Time(), team, cp, cpname));
        } catch (e) {
            printl("[BOTSIM_ERR] point_captured: " + e);
        }
    }

    OnGameEvent_teamplay_round_win = function(params) {
        try {
            local team = ("team" in params) ? ::BotSimTeamName(params.team) : "UNKNOWN";
            local reason = ("winreason" in params) ? params.winreason : 0;
            printl(format("[BOTSIM_WIN] t=%.2f winner=%s reason=%d", Time(), team, reason));
        } catch (e) {
            printl("[BOTSIM_ERR] round_win: " + e);
        }
    }
};

__CollectGameEventCallbacks(::BotSimEvents);

::BotSimThink <- function() {
    local now = Time();
    if (now < ::BotSimNextSample) {
        return 0.5;
    }
    ::BotSimNextSample = now + BOTSIM_SAMPLE_INTERVAL;

    try {
        local ent = null;
        while ((ent = Entities.FindByClassname(ent, "player")) != null) {
            if (!ent.IsValid()) continue;
            local team = ent.GetTeam();
            if (team != 2 && team != 3) continue;
            // m_lifeState == 0 means alive
            if (NetProps.GetPropInt(ent, "m_lifeState") != 0) continue;

            local idx = ent.entindex();
            local org = ent.GetOrigin();
            local cls = ::BotSimClassName(ent.GetPlayerClass());
            local tname = ::BotSimTeamName(team);

            if (idx in ::BotSimTrack) {
                local prev = ::BotSimTrack[idx];
                local dx = org.x - prev.x;
                local dy = org.y - prev.y;
                local dz = org.z - prev.z;
                local dist = sqrt(dx * dx + dy * dy + dz * dz);
                if (dist <= BOTSIM_STUCK_DIST) {
                    local dur = now - prev.since;
                    if (dur >= BOTSIM_STUCK_SECS && (now - prev.last_rep) >= BOTSIM_STUCK_SECS) {
                        prev.last_rep = now;
                        printl(format("[BOTSIM_STUCK] t=%.2f idx=%d team=%s class=%s pos=(%s) dur=%.1f",
                            now, idx, tname, cls, ::BotSimFmtVec(org), dur));
                    }
                } else {
                    prev.x = org.x;
                    prev.y = org.y;
                    prev.z = org.z;
                    prev.since = now;
                    prev.last_rep = 0.0;
                }
            } else {
                ::BotSimTrack[idx] <- {
                    x = org.x,
                    y = org.y,
                    z = org.z,
                    since = now,
                    last_rep = 0.0
                };
            }
        }
    } catch (e) {
        printl("[BOTSIM_ERR] think: " + e);
    }
    return 0.5;
};

local hostEnt = Entities.FindByClassname(null, "tf_gamerules");
if (hostEnt == null) {
    hostEnt = Entities.First();
}
if (hostEnt != null) {
    hostEnt.ValidateScriptScope();
    hostEnt.GetScriptScope().BotSimThink <- ::BotSimThink;
    AddThinkToEnt(hostEnt, "BotSimThink");
    printl("[BOTSIM_INIT] telemetry_ready host=" + hostEnt.GetClassname() + " t=" + Time());
} else {
    printl("[BOTSIM_ERR] no_host_entity_for_think");
}
