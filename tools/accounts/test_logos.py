#!/usr/bin/env python3
"""Clan logos (accounts 1.7.0): the document check, the SVG, the image worker and the review flow.

    python3 test_logos.py [--lib ../accounts/logo-lib-1.json]

Needs Pillow, rsvg-convert and the 'cryptography' package (the clan test helpers sign as the launcher)."""
import http.client
import io
import json
import os
import pathlib
import shutil
import struct
import sys
import errno
import stat
import tempfile
import zlib
from http.server import ThreadingHTTPServer
import threading

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tcp_accounts as A  # noqa: E402
import tcp_logo_doc as D  # noqa: E402
import tcp_logo_worker as W  # noqa: E402
import tcp_logos as LG  # noqa: E402
from test_clans import Clock, Player, err  # noqa: E402
from PIL import Image  # noqa: E402

checks = []

# The worker's unit runs with RestrictSUIDSGID=yes: any chmod that sets setuid or setgid fails with EPERM there.
# Every test runs under the same rule (forked job children inherit it), so a regression fails here, not in production.
_chmod = os.chmod


def _chmod_like_the_unit(path, mode, *a, **k):
    if mode & (stat.S_ISUID | stat.S_ISGID):
        raise PermissionError(1, "Operation not permitted (RestrictSUIDSGID)", str(path))
    return _chmod(path, mode, *a, **k)


os.chmod = _chmod_like_the_unit

# Under systemd the outbox and the logo store are separate mounts (ReadWritePaths): a folder cannot be renamed
# from one to the other (EXDEV). The tests run the same way.
_rename = os.rename


def _rename_like_the_unit(src, dst, *a, **k):
    if os.path.isdir(src) and "outbox" in str(src) and "outbox" not in str(dst):
        raise OSError(errno.EXDEV, "Invalid cross-device link", str(src))
    return _rename(src, dst, *a, **k)


os.rename = _rename_like_the_unit


def check(name, ok):
    checks.append((name, bool(ok)))
    print(("ok   " if ok else "FAIL ") + name)


def refused(fn, *args, contains=""):
    try:
        fn(*args)
    except D.LogoError as e:
        return contains.lower() in str(e).lower()
    return False


# ---------------------------------------------------------------- images for the worker
def png_bytes(img, **kw) -> bytes:
    b = io.BytesIO()
    img.save(b, "PNG", **kw)
    return b.getvalue()


def logo_image(size=400, mode="RGBA"):
    img = Image.new(mode, (size, size), (0, 0, 0, 0) if mode == "RGBA" else (255, 255, 255))
    for y in range(size):
        for x in range(size):
            if (x - size / 2) ** 2 + (y - size / 2) ** 2 < (size / 2.4) ** 2:
                img.putpixel((x, y), (200, 40 + x % 50, 60, 255) if mode == "RGBA" else (200, 40 + x % 50, 60))
    return img


def chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def bomb_png(w=50000, h=50000) -> bytes:
    """A tiny file that claims to be 50 000 x 50 000 pixels."""
    raw = zlib.compress(b"\x00" * (w // 8 + 1) * 64, 9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 1, 0, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")


def run_worker(spool, libs):
    return W.pass_once(os.path.join(spool, "inbox"), os.path.join(spool, "outbox"), libs, shutil.which("rsvg-convert"))


def worker_result(spool, data=None, doc=None, libs=None):
    """One job straight through the worker: the answer and the 512 PNG bytes (or None)."""
    job_id = os.urandom(16).hex()
    inbox = os.path.join(spool, "inbox")
    job = {"id": job_id, "kind": "upload" if data is not None else "editor"}
    if doc is not None:
        job["doc"] = doc
    if data is not None:
        open(os.path.join(inbox, job_id + ".bin"), "wb").write(data)
    open(os.path.join(inbox, job_id + ".job"), "w").write(json.dumps(job))
    run_worker(spool, libs)
    folder = os.path.join(spool, "outbox", job_id)
    r = json.load(open(os.path.join(folder, "result.json")))
    png = open(os.path.join(folder, "512.png"), "rb").read() if r.get("ok") else None
    shutil.rmtree(folder, ignore_errors=True)
    return r, png


def sample_doc():
    return {"v": 1, "lib": 1, "groups": [{"id": "g1", "name": "Crest", "opacity": 0.9}], "layers": [
        {"id": "bg", "kind": "shape", "ref": "shield-heater",
         "fill": {"type": "linear", "angle": 90, "stops": [[0, "#2b3a55", 1], [1, "#0d1320", 1]]},
         "stroke": {"w": 10, "c": "#c9a76a", "align": "inside"}, "fx": {"shadow": {"dx": 0, "dy": 8, "blur": 16}}},
        {"id": "camo", "kind": "shape", "ref": "shield-heater", "clip": True, "sx": 0.9, "sy": 0.9, "opacity": 0.5,
         "fill": {"type": "pattern", "ref": "camo-woodland", "scale": 0.8, "rot": 20}},
        {"id": "wolf", "kind": "icon", "ref": "wolf-howl", "sx": 0.5, "sy": 0.5, "group": "g1",
         "fill": {"type": "radial", "stops": [[0, "#ffffff", 1], [1, "#9aa3ad", 1]]}, "fx": {"glow": {}, "bevel": {}}},
        {"id": "t1", "kind": "text", "text": "WOLFPACK", "font": "black-ops-one", "size": 64, "arc": 60, "y": 110,
         "stroke": {"w": 3, "c": "#000000", "align": "outside"}},
        {"id": "ln", "kind": "line", "line": {"type": "zigzag"}, "y": 380, "stroke": {"w": 4, "c": "#c9a76a"}},
        {"id": "st", "kind": "icon", "ref": "emblem-1", "sx": 0.15, "sy": 0.15, "y": 160, "repeat": {"mode": "radial", "n": 5}},
        {"id": "ar", "kind": "line", "line": {"type": "arc", "bend": 120}, "y": 440, "stroke": {"w": 3}, "blend": "screen"}]}


def doc_tests(libs, lg):
    tp = lg.text_problem
    c = D.check(sample_doc(), libs, tp)
    check("a full document passes and comes back complete", c["layers"][0]["x"] == 256 and c["layers"][2]["fx"]["glow"]["blur"] == 12)
    check("check is stable (checking the result again changes nothing)", D.check(c, libs, tp) == c)

    def bad(mutate, contains=""):
        d = sample_doc()
        mutate(d)
        return refused(D.check, d, libs, tp, contains=contains)
    check("unknown top-level key refused", bad(lambda d: d.update(script="x"), "unknown"))
    check("unknown layer key refused", bad(lambda d: d["layers"][0].update(href="http://x"), "unknown"))
    check("unknown fill key refused", bad(lambda d: d["layers"][0]["fill"].update(onload="x"), "unknown"))
    check("markup as a colour refused", bad(lambda d: d["layers"][3].update(fill={"type": "solid", "c": "red\"/><script>"}), "colour"))
    check("NaN refused", bad(lambda d: d["layers"][0].update(x=float("nan")), "number"))
    check("true as a number refused", bad(lambda d: d["layers"][0].update(x=True), "number"))
    check("out-of-range number refused", bad(lambda d: d["layers"][0].update(sx=99), "between"))
    check("scaled to nothing refused", bad(lambda d: d["layers"][0].update(sx=0), "nothing"))
    check("unknown icon refused", bad(lambda d: d["layers"][2].update(ref="../../etc/passwd"), "library"))
    check("unknown pattern refused", bad(lambda d: d["layers"][1]["fill"].update(ref="nope"), "pattern"))
    check("unknown font refused", bad(lambda d: d["layers"][3].update(font="comic"), "font"))
    check("character the font lacks refused", bad(lambda d: d["layers"][3].update(text="WOLF‮X"), "no"))
    check("text over 24 characters refused", bad(lambda d: d["layers"][3].update(text="A" * 25), "24"))
    check("abusive text refused", bad(lambda d: d["layers"][3].update(text="HITLER"), "not allowed"))
    check("text naming TrueCombat refused", bad(lambda d: d["layers"][3].update(text="TRUE COMBAT"), "truecombat"))
    check("text naming staff refused", bad(lambda d: d["layers"][3].update(text="STAFF"), "staff"))

    def split(d):
        d["layers"][3]["text"] = "HIT"
        d["layers"].append({"id": "t2", "kind": "text", "text": "LER", "font": "oswald"})
    check("a word split over two text layers refused", bad(split, "not allowed"))
    check("33 layers refused", bad(lambda d: d["layers"].extend({"id": "x%d" % i, "kind": "shape", "ref": "circle"} for i in range(26)), "32"))
    check("7 text layers refused", bad(lambda d: d["layers"].extend({"id": "q%d" % i, "kind": "text", "text": "A", "font": "oswald"}
                                                                  for i in range(6)), "text layers"))
    check("duplicate layer id refused", bad(lambda d: d["layers"][1].update(id="bg"), "id"))
    check("clip on the bottom layer refused", bad(lambda d: d["layers"][0].update(clip=True), "bottom"))
    check("clip to a line refused", bad(lambda d: d["layers"].append({"id": "z", "kind": "shape", "ref": "circle", "clip": True}), "line"))
    check("a group that is not a name is refused, not a crash",
          bad(lambda d: d["layers"][0].update(group=[]), "does not exist") and bad(lambda d: d["layers"][0].update(group={}), "does not exist"))
    check("a group's layers must sit together", bad(lambda d: d["layers"][4].update(group="g1") or d["layers"][0].update(group="g1"), "together"))
    check("fill on a line refused", bad(lambda d: d["layers"][4].update(fill={"type": "none"}), "does not apply"))
    check("newer document version refused", bad(lambda d: d.update(v=2), "newer"))
    check("unknown library version refused", bad(lambda d: d.update(lib=9), "library"))
    check("oversized document refused", refused(D.check, sample_doc(), libs, tp, D.DOC_MAX + 1, contains="too large"))
    check("gradient stops out of order refused", bad(lambda d: d["layers"][0]["fill"].update(stops=[[1, "#000000", 1], [0, "#ffffff", 1]]), "order"))
    s = D.svg(c, libs)
    check("the SVG holds no script, links or foreign markup",
          not any(x in s.lower() for x in ("<script", "href", "<foreignobject", "<image", "@import", "javascript:", "<style")))
    check("the SVG names only known elements", set(__import__("re").findall(r"<([a-zA-Z]+)", s)) <= {
        "svg", "defs", "g", "path", "rect", "pattern", "linearGradient", "radialGradient", "stop", "filter", "clipPath",
        "feGaussianBlur", "feOffset", "feFlood", "feComposite", "feComponentTransfer", "feFuncA", "feMerge", "feMergeNode"})
    st = D.starter({"shape": 2, "icon": 5, "c1": 3, "c2": 0}, ["#e8ecf1", "#f05f5f", "#7bd680", "#f4d05c"])
    check("a preset emblem opens as an editor document", D.check(st, libs, tp)["layers"][1]["ref"] == "emblem-5")


def worker_tests(spool, libs):
    good = logo_image()
    r, png = worker_result(spool, data=png_bytes(good), libs=libs)
    check("a PNG logo is redrawn", r["ok"] and png and Image.open(io.BytesIO(png)).size == (512, 512))
    out = Image.open(io.BytesIO(png))
    check("the redrawn PNG carries no text chunks", not out.text if hasattr(out, "text") else True)
    from PIL import PngImagePlugin
    meta = PngImagePlugin.PngInfo()
    meta.add_text("Comment", "<script>alert(1)</script>")
    r, png = worker_result(spool, data=png_bytes(good, pnginfo=meta), libs=libs)
    check("text chunks of the upload are gone", r["ok"] and b"script" not in png and b"tEXt" not in png)
    jpg = io.BytesIO()
    exif = Image.Exif()
    exif[0x010e] = "secret description"
    exif[0x8825] = {1: "N", 2: (50.0, 50.0, 0.0)}
    logo_image(mode="RGB").save(jpg, "JPEG", exif=exif.tobytes())
    r, png = worker_result(spool, data=jpg.getvalue(), libs=libs)
    check("a JPEG with EXIF and GPS comes out without them", r["ok"] and b"secret" not in png and b"Exif" not in png and b"eXIf" not in png)
    webp = io.BytesIO()
    good.save(webp, "WEBP")
    check("a WebP logo is redrawn", worker_result(spool, data=webp.getvalue(), libs=libs)[0]["ok"])
    poly = png_bytes(good) + b"PK\x03\x04" + b"\x00" * 26 + b"payload.js" + b"alert(1)" * 20
    r, png = worker_result(spool, data=poly, libs=libs)
    check("a PNG+ZIP polyglot comes out clean", r["ok"] and b"PK\x03\x04" not in png and b"alert" not in png)
    html = b"\x89PNG\r\n\x1a\n<html><script>alert(1)</script></html>" + b" " * 200
    check("HTML behind a PNG signature is refused", not worker_result(spool, data=html, libs=libs)[0]["ok"])
    check("a decompression bomb is refused", "too large" in worker_result(spool, data=bomb_png(), libs=libs)[0].get("why", ""))
    frames = [logo_image(200), logo_image(200).rotate(90)]
    apng = io.BytesIO()
    frames[0].save(apng, "PNG", save_all=True, append_images=frames[1:])
    check("an animated PNG is refused", "animated" in worker_result(spool, data=apng.getvalue(), libs=libs)[0].get("why", "").lower())
    awebp = io.BytesIO()
    frames[0].save(awebp, "WEBP", save_all=True, append_images=frames[1:])
    check("an animated WebP is refused", "animated" in worker_result(spool, data=awebp.getvalue(), libs=libs)[0].get("why", "").lower())
    whole = png_bytes(logo_image())
    check("a truncated image is refused", not worker_result(spool, data=whole[:len(whole) // 2], libs=libs)[0]["ok"])
    check("an empty (transparent) image is refused",
          "transparent" in worker_result(spool, data=png_bytes(Image.new("RGBA", (300, 300), (0, 0, 0, 0))), libs=libs)[0].get("why", ""))
    check("a single-colour image is refused",
          "single colour" in worker_result(spool, data=png_bytes(Image.new("RGBA", (300, 300), (9, 9, 9, 255))), libs=libs)[0].get("why", ""))
    check("a tiny image is refused", "too small" in worker_result(spool, data=png_bytes(logo_image(64)), libs=libs)[0].get("why", ""))
    cmyk = io.BytesIO()
    logo_image(mode="RGB").convert("CMYK").save(cmyk, "JPEG")
    check("a CMYK JPEG is redrawn", worker_result(spool, data=cmyk.getvalue(), libs=libs)[0]["ok"])
    r, png = worker_result(spool, doc=sample_doc(), libs=libs)
    check("an editor logo is drawn", r["ok"] and Image.open(io.BytesIO(png)).getchannel("A").getbbox())
    tampered = sample_doc()
    tampered["layers"][0]["fill"] = {"type": "solid", "c": "#fff\"/><script>"}
    check("the worker checks editor logos again", not worker_result(spool, doc=tampered, libs=libs)[0]["ok"])
    inbox, outbox = os.path.join(spool, "inbox"), os.path.join(spool, "outbox")
    jid = "ab" * 16
    open(os.path.join(inbox, jid + ".work"), "w").write("{}")
    W.recover(inbox, outbox)
    check("a job that was running when the worker stopped fails, not again",
          json.load(open(os.path.join(outbox, jid, "result.json")))["ok"] is False and not os.listdir(inbox))
    shutil.rmtree(os.path.join(outbox, jid))
    check("an unknown file in the inbox is left alone", (open(os.path.join(inbox, "notes.txt"), "w").write("x") or True)
          and run_worker(spool, libs) == 0)
    os.unlink(os.path.join(inbox, "notes.txt"))


def flow_tests(tmp, libs_path):
    spool = os.path.join(tmp, "flow-spool")
    cfg = {"data_dir": tmp, "clans": {"enabled": True},
           "logos": {"enabled": True, "spool": spool, "store": os.path.join(tmp, "store"), "media": os.path.join(tmp, "media"),
                     "lib_dir": os.path.dirname(libs_path)}}
    cfg.update({"internal_token": "tok-internal", "comments_token": "tok-portal"})
    acc = A.Accounts(cfg)
    for d in ("inbox", "outbox"):            # setgid folders, as install.sh makes them on the server
        _chmod(os.path.join(spool, d), 0o2770)
    clock = Clock()
    acc.clans.now = clock
    acc.clans.logos.now = clock
    lg = acc.clans.logos
    libs = lg.libs
    leader, officer, member, other = Player(acc, "Lead"), Player(acc, "Offi"), Player(acc, "Memb"), Player(acc, "Othr")
    leader.do("create", name="Iron Wolves", tag="IRW")
    for p in (officer, member):
        leader.do("invite", who=p.name)
        p.do("accept_invite", clan="IRW")
    clan = acc.store.one("SELECT * FROM cl_clans WHERE tag='IRW'")
    clock.t += 8 * 86400
    leader.do("promote", member=officer.pid)
    leader.do("promote", member=officer.pid)

    def submit(p, doc=None, data=None):
        try:
            if data is not None:
                return lg.submit_upload(p.id, data, "9.9.9.9")
            return lg.submit_doc(p.id, doc or sample_doc(), 1000)
        except A.ApiError as e:
            return {"error": e.message, "status": e.status}

    def work():
        run_worker(spool, libs)
        lg.collect()

    check("a member cannot send a logo", err(submit(member), 403))
    check("a bad document is refused with its reason", "unknown" in submit(officer, {"v": 1, "lib": 1, "layers": [], "x": 1}).get("error", ""))
    check("a non-image upload is refused before the worker", err(submit(officer, data=b"<svg onload=alert(1)>" + b" " * 100), 415))
    check("an upload over 2 MB is refused", err(submit(officer, data=b"\x89PNG\r\n\x1a\n" + b"\0" * (LG.UPLOAD_MAX + 1)), 413))
    s = submit(officer)
    check("an officer sends an editor logo: processing", s["history"][0]["state"] == "processing")
    check("one logo waits at a time", err(submit(leader, data=png_bytes(logo_image())), 409))
    work()
    s = lg.state(officer.id)
    check("the worker's answer makes it pending", s["history"][0]["state"] == "pending" and s["history"][0]["preview"])
    pid = s["history"][0]["id"]
    check("the clan can see its pending logo", lg.own_png(member.id, pid, 64)[:8] == b"\x89PNG\r\n\x1a\n")
    check("another clan's member cannot", err_of(lambda: lg.own_png(other.id, pid, 64), 404))
    check("the clan card has no logo yet", acc.clans.public("IRW")["logo"] is None)
    q = lg.queue()
    check("staff see it in the queue with its words", q["logos"][0]["id"] == pid and q["logos"][0]["texts"] == ["WOLFPACK"])
    check("staff see the clan's leader", q["logos"][0]["clan"]["leader"] == "Lead")
    check("staff cannot review their own clan's logo", err_of(lambda: lg.decide({"id": pid, "decision": "approve", "account": member.id}), 403))
    acc.store.x("UPDATE accounts SET discord_id=? WHERE id=?", ("123456789012345678", member.id))
    check("... nor when the portal names them by Discord id", err_of(lambda: lg.decide({"id": pid, "decision": "approve", "discord": "123456789012345678"}), 403))
    check("a rejection needs a reason", err_of(lambda: lg.decide({"id": pid, "decision": "reject"}), 400))
    # the team's own official clan (started by staff): staff in it may review its logo, its players still may not
    boss, fan = Player(acc, "Boss", matches=0), Player(acc, "Fann")
    acc.cfg["team"] = {acc.account(boss.id)["discord_id"]: "Founder"}
    boss.do("create", name="Team Terminus", tag="TT")
    tt = acc.clans.clan_by_tag("TT")["id"]
    acc.store.x("UPDATE cl_clans SET recruit='open' WHERE id=?", (tt,))
    fan.do("join", clan="TT")
    check("an official clan is one staff started", lg.official(tt) and not lg.official(acc.clans.clan_by_tag("IRW")["id"]))
    check("staff may review their official clan's logo", lg._staff_guard(tt, {"account": boss.id}) is None)
    check("a player in that clan still may not", err_of(lambda: lg._staff_guard(tt, {"account": fan.id}), 403))
    acc.cfg["team"] = {}
    check("nor staff who have left the team", err_of(lambda: lg._staff_guard(tt, {"account": boss.id}), 403))
    check("nor staff in a player clan (unchanged)", err_of(lambda: lg._staff_guard(acc.clans.clan_by_tag("IRW")["id"], {"account": member.id}), 403))
    lg.decide({"id": pid, "decision": "approve", "by": "mod1"})
    card = acc.clans.public("IRW")
    sha = card["logo"]
    check("approved: the card names the logo's hash", sha and len(sha) == 64)
    check("approved: the media folder holds every size by hash",
          all(os.path.isfile(os.path.join(tmp, "media", "%s-%d.png" % (sha, s))) for s in LG.SIZES))
    check("approved: the hash is the 512 PNG's SHA-256", LG.sha256_file(os.path.join(tmp, "media", sha + "-512.png")) == sha)
    check("the launcher view carries the logo", leader.signed("view")["clan"]["logo"] == sha)
    irw = acc.clans.clan_by_tag("IRW")["id"]
    check("clanlogos.txt names the approved logo (1.10.0)",
          any(x.split(" ")[0] == str(irw) and x.split(" ")[-1] == sha for x in acc.clans.clanlogos_txt().split("\n")[1:]))
    fe = acc.clans.events.feed(leader.id)["events"]
    check("approved: the leader is told (1.8.0 notifications)", fe and fe[0]["kind"] == "logo" and fe[0]["data"]["decision"] == "approved"
          and fe[0]["data"]["reason"] is None)
    check("a decided logo cannot be decided again", err_of(lambda: lg.decide({"id": pid, "decision": "reject", "reason": "other"}), 409))
    # rejections, the lock and the similar-logo flag
    up = png_bytes(logo_image())
    for i in range(3):
        clock.t += 86400
        r = submit(officer, data=up)
        if "error" in r:
            print("   submit:", r)
        work()
        last = lg.state(officer.id)["history"][0]
        if i == 2:
            check("a resent rejected image is flagged as similar", lg.queue()["logos"][0]["flag"] == "similar")
        lg.decide({"id": last["id"], "decision": "reject", "reason": "copyright", "note": "That is a sports team's logo."})
    s = lg.state(officer.id)
    check("the clan sees the reason and note", s["history"][0]["reason"].startswith("It uses artwork") and "sports" in s["history"][0]["note"])
    fe = acc.clans.events.feed(leader.id)["events"][0]
    check("rejected: told with the reason, never the reviewer", fe["data"]["decision"] == "rejected" and fe["data"]["reasonId"] == "copyright"
          and fe["data"]["reason"].startswith("It uses artwork") and "mod" not in json.dumps(fe))
    check("3 rejections in a week pause submissions", s["lockedUntil"] and not s["canSubmit"])
    check("the paused clan cannot send", err(submit(officer), 409))
    check("the approved logo stays while others are rejected", acc.clans.public("IRW")["logo"] == sha)
    lg.unlock({"clan": clan["id"]})
    check("staff can lift the pause", lg.state(officer.id)["canSubmit"])
    # withdrawing, and the daily cap
    clock.t += 86400
    submit(leader)
    work()
    check("withdraw: an officer cannot withdraw the leader's logo", err_of(lambda: lg.withdraw(officer.id), 403))
    lg.withdraw(leader.id)
    submit(officer)
    work()
    check("withdraw: the officer who sent it can", lg.withdraw(officer.id)["history"][0]["state"] == "withdrawn")
    submit(officer)
    lg.withdraw(leader.id)
    check("3 logos a day per clan", "a day" in submit(leader).get("error", ""))
    # reports take the logo down until staff look again
    reporters = [Player(acc, "Rep%d" % i) for i in range(3)]
    for p in reporters:
        p.do("report", clan="IRW", field="logo", reason="offensive")
    check("3 reports hide the logo", acc.clans.public("IRW")["logo"] is None)
    check("a hidden logo is \"-\" in clanlogos.txt", any(x.startswith(str(irw) + " ") and x.endswith(" -")
                                                       for x in acc.clans.clanlogos_txt().split("\n")[1:]))
    q = [x for x in lg.queue()["logos"] if x["recheck"]]
    check("the reported logo is back in the queue", q and q[0]["id"] == pid and len(q[0]["reports"]) == 3)
    lg.decide({"id": pid, "decision": "approve", "by": "mod2"})
    check("approving it again shows it again", acc.clans.public("IRW")["logo"] == sha)
    lg.revoke({"clan": clan["id"], "reason": "impersonation", "by": "mod3"})
    check("revoked: the card has no logo", acc.clans.public("IRW")["logo"] is None)
    check("revoked: the clan sees why", any(h["state"] == "revoked" and h["reason"].startswith("It looks like") for h in lg.state(leader.id)["history"]))
    fe = acc.clans.events.feed(leader.id)["events"][0]
    check("revoked: told it was taken down, with the reason", fe["kind"] == "logo" and fe["data"]["decision"] == "removed"
          and fe["data"]["reasonId"] == "impersonation")
    # housekeeping
    clock.t += 40 * 86400
    acc.clans.tidy()
    check("tidy deletes old files of decided logos", not os.path.isdir(os.path.join(tmp, "store", pid)))
    check("tidy deletes media no longer in use", not any(n.startswith(sha) for n in os.listdir(os.path.join(tmp, "media"))))
    check("export lists the logos a player sent", len(acc.clans.export(officer.id)["logos"]) >= 4)
    acc.clans.forget(officer.id)
    check("forget removes the sender from logo records",
          not acc.store.one("SELECT 1 FROM cl_logos WHERE by_whom=?", (officer.id,)))
    # the worker never answers
    clock.t += 2 * 86400
    leader2 = Player(acc, "Lead2")
    leader2.do("create", name="Night Raid", tag="NRD")
    lg.submit_doc(leader2.id, sample_doc(), 1000)
    clock.t += LG.PROCESS_TIMEOUT + 1
    lg.collect()
    check("a submission the worker never answers fails", lg.state(leader2.id)["history"][0]["state"] == "failed")
    shutil.rmtree(os.path.join(spool, "inbox"))
    os.makedirs(os.path.join(spool, "inbox"))
    return acc, leader2


def err_of(fn, status):
    try:
        fn()
    except A.ApiError as e:
        return status is None or e.status == status
    return False


def http_tests(acc, p):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), A.make_handler(acc))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    sid = acc.new_session("d%d" % int(p.id[4:]), "x", "", "1.1.1.1")
    csrf = acc.session(sid)["csrf"]
    ck = {"Cookie": "tcpacct=" + sid}

    def req(method, path, body=b"", headers=None):
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=10)
        c.request(method, path, body, dict(ck, **(headers or {})))
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, data, r

    st, data, _ = req("GET", "/api/account/clan/logo")
    check("GET clan/logo", st == 200 and "history" in json.loads(data))
    st, data, _ = req("POST", "/api/account/clan/logo/upload", png_bytes(logo_image()), {"Content-Type": "image/png"})
    check("upload without the CSRF token refused", st == 403)
    st, data, _ = req("POST", "/api/account/clan/logo/upload", b"x" * 100, {"X-CSRF": csrf, "Content-Length": str(3 * 1024 * 1024)})
    check("upload over 2 MB refused before reading", st == 413)
    st, data, _ = req("POST", "/api/account/clan/logo/upload", png_bytes(logo_image()), {"X-CSRF": csrf, "Origin": "https://evil.example"})
    check("upload from another site refused", st == 403)
    st, data, _ = req("POST", "/api/account/clan/logo/upload", png_bytes(logo_image()), {"X-CSRF": csrf})
    check("upload accepted", st == 200 and json.loads(data)["history"][0]["kind"] == "upload")
    run_worker(acc.clans.logos.cfg("spool"), acc.clans.logos.libs)
    lid = acc.clans.logos.state(p.id)["history"][0]["id"]
    st, data, r = req("GET", "/api/account/clan/logo/png?id=%s&size=64" % lid)
    check("a pending logo is served as a PNG only",
          st == 200 and data[:8] == b"\x89PNG\r\n\x1a\n" and r.getheader("Content-Type") == "image/png"
          and r.getheader("X-Content-Type-Options") == "nosniff" and r.getheader("Content-Security-Policy") == "default-src 'none'")
    st, data, _ = req("POST", "/api/account/clan/logo", json.dumps({"doc": sample_doc()}).encode(), {"X-CSRF": csrf})
    check("a second logo while one waits is refused over HTTP", st == 409)
    # the staff portal links with the comments token: it reaches the logo and clan staff routes, never the bot's
    st, data, _ = req("GET", "/internal/clans/logos/queue", headers={"X-Accounts-Token": "tok-portal"})
    check("the portal token reaches the logo queue", st == 200 and "logos" in json.loads(data))
    st, data, r = req("GET", "/internal/clans/logos/png?id=%s&size=64" % lid, headers={"X-Accounts-Token": "tok-portal"})
    check("the portal token fetches a logo PNG", st == 200 and data[:8] == b"\x89PNG\r\n\x1a\n")
    st, data, _ = req("GET", "/internal/clans/list", headers={"X-Accounts-Token": "tok-portal"})
    check("the portal token reaches the staff clan list", st == 200)
    st, _, _ = req("POST", "/internal/clans/discord", b'{"discord":"1","action":"me"}', {"X-Accounts-Token": "tok-portal"})
    check("the portal token cannot act for a Discord user", st == 404)
    st, _, _ = req("POST", "/internal/clans/import", b'{"teams":[]}', {"X-Accounts-Token": "tok-portal"})
    check("the portal token cannot run the bot's team import", st == 404)
    st, data, _ = req("POST", "/internal/clans/import", b'{"teams":[]}', {"X-Accounts-Token": "tok-internal"})
    check("the bot's token runs the team import (a dry run by default)", st == 200 and json.loads(data)["dryRun"] is True)
    st, _, _ = req("GET", "/internal/lookup?name=Lead", headers={"X-Accounts-Token": "tok-portal"})
    check("the portal token cannot look up accounts", st == 404)
    st, _, _ = req("GET", "/internal/clans/logos/queue", headers={"X-Accounts-Token": "wrong"})
    check("a wrong token gets nothing", st == 404)
    st, data, _ = req("POST", "/internal/clans/discord", b'{"discord":"1","action":"me"}', {"X-Accounts-Token": "tok-internal"})
    check("the bot's token still reaches the Discord route", b"Not found." not in data)
    srv.shutdown()


def main():
    lib_path = str(HERE / "logo-lib-1.json")
    if "--lib" in sys.argv:
        lib_path = sys.argv[sys.argv.index("--lib") + 1]
    tmp = tempfile.mkdtemp(prefix="tcp-logos-test-")
    try:
        libs = {1: D.Library.load(lib_path)}
        lib_dir = os.path.join(tmp, "lib")
        os.makedirs(lib_dir)
        shutil.copy(lib_path, os.path.join(lib_dir, "logo-lib-1.json"))
        acc, leader2 = flow_tests(tmp, os.path.join(lib_dir, "logo-lib-1.json"))
        doc_tests(libs, acc.clans.logos)
        spool = os.path.join(tmp, "spool")
        for d in ("inbox", "outbox"):
            os.makedirs(os.path.join(spool, d))
            _chmod(os.path.join(spool, d), 0o2770)
        worker_tests(spool, libs)
        http_tests(acc, leader2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [n for n, ok in checks if not ok]
    print("%d checks, %d failed" % (len(checks), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
