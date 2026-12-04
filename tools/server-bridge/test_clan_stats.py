#!/usr/bin/env python3
"""Clan pages (accounts 1.8.0): matches together, private members, the joined-date rule, voided players, the cache."""
import pathlib
import random
import sys
import tempfile
import time
import urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tcp_stats

checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(detail)))


NAMES = ["Ana", "Ben", "Cas", "Dio"]
G = {n: n[0] * 32 for n in NAMES}
P = {n: tcp_stats.player_id(G[n]) for n in NAMES}
NOW = int(time.time())


def report(n, age_h=2, ranked=False):
    ended = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - age_h * 3600 + n))
    teams = ["specops", "specops", "terrorists", "terrorists"]
    players = [{"guid": G[nm], "name": nm, "team": t, "kills": 0, "deaths": 0, "headshots": 0, "damage": 900, "damageTaken": 500,
                "roundsWon": 6 if t == "specops" else 4, "objectives": 1 if nm == "Ana" else 0, "won": t == "specops", "timePlayed": 900, "idle": 0,
                "ip": "ip" + nm, "hits": {}, "weapons": {}} for nm, t in zip(NAMES, teams)]
    return {"schema": "tcp-match/2", "id": "cl-%03d" % n, "server": "TrueCombat: Platinum | Official #2 Unranked (EU)",
            "map": "obj_village", "mode": "Team elimination", "practice": False, "cheats": False, "started": ended,
            "ended": ended, "duration": 900, "rounds": 10, "winner": "specops", "eac": {"start": 2, "end": 2, "min": 2},
            "password": False, "ranked": ranked, "botSeconds": 0, "maxBots": 0, "players": players,
            "kills": [[10000, 1, 0, 2, "M4", 0, 800, []], [20000, 1, 0, 3, "M4", 0, 800, []], [30000, 2, 2, 1, "AK-47", 0, 600, []]],
            "events": [["o", 9000, 1, 0, "plant"]]}


def roster(tag, who, joined=None, private=()):
    return {"id": hash(tag) % 1000, "tag": tag, "members": [
        {"id": P[n], "joined": (joined or {}).get(n, NOW - 90 * 86400), "name": None if n in private else n} for n in who]}


tmp = pathlib.Path(tempfile.mkdtemp())
store = tcp_stats.StatsStore(str(tmp / "s.db"), min_matches=1, require_anticheat=False)
for i in range(1, 4):
    st, info = store.ingest(report(i), "official2")
    check("match %d stored" % i, st == "stored", info)
store.ingest(report(4, age_h=24 * 40), "official2")             # 40 days ago: counts in all-time, not this month

check("unknown clan has no page", store.clan("NOPE") is None and tcp_stats.handle_get(store, "/clan.json", {"tag": ["NOPE"]})[0] == 404)
check("bad tag refused", store.clan("a b") is None and store.clan("<x>") is None)
check("roster stored", store.set_clans([roster("ALPHA", ["Ana", "Ben", "Cas"])]) is True)
check("same roster again changes nothing", store.set_clans([roster("ALPHA", ["Ana", "Ben", "Cas"])]) is False)
c = store.clan("alpha")
check("tag is case-insensitive", c and c["tag"] == "ALPHA", c)
check("schema", c["schema"] == "tcp-clan/1")
check("matches together: Ana and Ben on one side, Cas on the other does not add", c["together"]["all"] == 4, c["together"])
check("this month leaves out the 40-day-old match", c["together"]["d30"] == 3, c["together"])
check("wins counted from the shared side", c["together"]["wins"] == 4 and c["together"]["wins30"] == 3, c["together"])
check("12 weekly bars, newest last", len(c["weeks"]) == 12 and c["weeks"][11] == 3 and sum(c["weeks"]) == 4, c["weeks"])
check("recent results newest first, up to 10", len(c["recent"]) == 4 and c["recent"][0]["ended"] > c["recent"][-1]["ended"])
r0 = c["recent"][0]
check("recent result lists the two members by name", [m["name"] for m in r0["members"]] == ["Ana", "Ben"] and r0["won"], r0)
check("recent result has a public match id", len(r0["id"] or "") == 16 and r0["map"] == "obj_village")
check("top kills this month", c["top"]["kills"]["name"] == "Ana" and c["top"]["kills"]["value"] == 6, c["top"])
check("K/D needs 5 matches", c["top"]["kd"] is None, c["top"]["kd"])
check("objectives leader", c["top"]["objectives"]["name"] == "Ana" and c["top"]["objectives"]["value"] == 3, c["top"])
check("roster numbers for public members", c["byMember"][P["Cas"]]["matches30"] == 3, c["byMember"])
check("rating needs 10 rated matches", c["rating"]["mean"] is None and c["rating"]["rated"] == 0, c["rating"])
check("member count", c["members"] == 3)

# private members are counted but never named, and left out of the roster numbers
store.set_clans([roster("ALPHA", ["Ana", "Ben", "Cas"], private=("Ben",))])
c = store.clan("ALPHA")
check("new roster drops the cached page", [m["name"] for m in c["recent"][0]["members"]] == ["Ana", None], c["recent"][0])
check("private member has no id either", c["recent"][0]["members"][1] == {"id": None, "name": None})
check("private member not in byMember", P["Ben"] not in c["byMember"] and P["Ana"] in c["byMember"])
check("private member still counts toward together", c["together"]["all"] == 4)

# a match only counts after each member joined
store.set_clans([roster("ALPHA", ["Ana", "Ben"], joined={"Ben": NOW - 3600})])
c = store.clan("ALPHA")
check("matches before Ben joined do not count", c["together"]["all"] == 0 and c["recent"] == [], c["together"])
check("no top kills from before joining for Ben", c["top"]["kills"]["name"] == "Ana")
store.set_clans([roster("ALPHA", ["Ana", "Ben"], joined={"Ben": NOW - 2 * 3600 + 2})])
c = store.clan("ALPHA")
check("joined between matches: only the later ones count", c["together"]["all"] == 2, c["together"])

# opposite sides never make a clan match; a lost shared match counts as played, not won
store.set_clans([roster("ALPHA", ["Ana", "Cas"]), roster("BRAVO", ["Cas", "Dio"])])
check("two members on opposite teams: no clan match", store.clan("ALPHA")["together"]["all"] == 0)
b = store.clan("BRAVO")
check("losing side still counts as together", b["together"]["all"] == 4 and b["together"]["wins"] == 0, b["together"])

# voided players are left out
store.set_clans([roster("ALPHA", ["Ana", "Ben"])])
store.void("player", P["Ben"], "test")
check("voided member's matches do not count", store.clan("ALPHA")["together"]["all"] == 0)
store.unvoid("player", P["Ben"])
check("unvoid brings them back", store.clan("ALPHA")["together"]["all"] == 4)

# input checks
for name, bad in (("bad tag", [{"id": 1, "tag": "a b", "members": []}]),
                  ("bad member id", [{"id": 1, "tag": "OK", "members": [{"id": "x", "joined": 0}]}]),
                  ("not a number", [{"id": "x", "tag": "OK", "members": []}])):
    try:
        store.set_clans(bad)
        check(name + " refused", False)
    except (ValueError, TypeError):
        check(name + " refused", True)
check("refused roster keeps the old one", store.clan("ALPHA")["together"]["all"] == 4)
check("empty list clears every clan", store.set_clans([]) is True and store.clan("ALPHA") is None)

# the account service's push, through the staff route
store.set_clans([roster("ALPHA", ["Ana", "Ben"])])
code, out = tcp_stats.handle_get(store, "/clan.json", urllib.parse.parse_qs("tag=ALPHA"))
check("clan.json route", code == 200 and out["together"]["all"] == 4, (code, out))

check("roster shows each public member's rank", c["byMember"][P["Ana"]]["rank"]["level"] >= 1 and c["byMember"][P["Ana"]]["rank"]["title"] and c["byMember"][P["Ana"]]["rank"]["short"])
act = tcp_stats.handle_get(store, "/clans-activity.json", {})[1]
check("directory activity per clan", act["clans"] == {"ALPHA": {"d30": 3, "all": 4, "names": ["Ana", "Ben"]}}, act)

# combined rating: members with 10+ rated (Ranked) matches, a 30-day line ending at today's figure
r2 = tcp_stats.StatsStore(str(tmp / "r.db"), min_matches=1, require_anticheat=False)
for i in range(12):
    r2.ingest(dict(report(100 + i, age_h=24 * (11 - i) + 1, ranked=True), id="rk-%03d" % i), "official1")
r2.set_clans([roster("ALPHA", ["Ana", "Ben"])])
c = r2.clan("ALPHA")
want = (r2.player(P["Ana"])["rating"] + r2.player(P["Ben"])["rating"]) / 2
check("combined rating is the members' mean", c["rating"]["rated"] == 2 and abs(c["rating"]["mean"] - want) <= 1, (c["rating"], want))
check("top-5 figure with 2 rated members equals the mean", c["rating"]["top5"] == c["rating"]["mean"])
sp = c["rating"]["spark"]
check("30-day rating line ends at today's figure", len(sp) == 30 and sp[-1] == c["rating"]["mean"], sp)
check("rating line starts at the pre-match rating", sp[0] == 1000, sp[:3])
check("rating line moves with the matches", len(set(sp)) > 2, sp)
check("roster rating once rated", c["byMember"][P["Ana"]]["rating"] is not None)
sm = r2.account_summary([{"canonical": P["Ana"]}])
check("account summary carries the rating once rated", sm[P["Ana"]]["rating"] == round(r2.player(P["Ana"])["rating"]))
check("unrated players have no rating in the summary", store.account_summary([{"canonical": P["Ana"]}])[P["Ana"]]["rating"] is None)

# a busy server: 10,000 matches, 50 clans, every page built in well under 2 s
big = tcp_stats.StatsStore(str(tmp / "big.db"), min_matches=1, require_anticheat=False)
rnd = random.Random(7)
pids = ["%016x" % (i + 1) for i in range(500)]
with big.lock:
    big.db.execute("BEGIN")
    for m in range(10000):
        ended = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - rnd.randrange(120 * 86400)))
        big.db.execute("INSERT INTO matches(server, id, ended, map, mode, pub) VALUES('s', ?, ?, 'obj_village', 'Team elimination', ?)",
                       ("m%d" % m, ended, "%016x" % m))
        for k, pid in enumerate(rnd.sample(pids, 10)):
            big.db.execute("INSERT INTO match_players(server, match, pid, ended, team, kills, deaths, objectives, won, rating_before, "
                           "rating_after) VALUES('s', ?, ?, ?, ?, ?, ?, 0, ?, 1000, 1001)",
                           ("m%d" % m, pid, ended, "a" if k < 5 else "b", rnd.randrange(20), rnd.randrange(20), int(k < 5)))
    for pid in pids:
        big.db.execute("INSERT INTO players(pid, name, matches, rating, rated, xp) VALUES(?, ?, 200, 1001, 200, 5000)", (pid, pid))
    big.db.execute("COMMIT")
big.set_clans([{"id": c, "tag": "C%03d" % c, "members": [{"id": p, "joined": NOW - 200 * 86400, "name": "n" + p[-4:]}
                                                        for p in pids[c * 10:c * 10 + 10]]} for c in range(50)])
t0 = time.perf_counter()
act = big.clans_activity()
took = time.perf_counter() - t0
check("50 clans over 10,000 matches in under 2 s (%.2f s)" % took, took < 2 and len(act["clans"]) == 50, took)
t0 = time.perf_counter()
big.clans_activity()
check("cached pages come back at once", time.perf_counter() - t0 < 0.2)

failed = [n for n, ok in checks if not ok]
print("%d checks, %d failed" % (len(checks), len(failed)))
sys.exit(1 if failed else 0)
