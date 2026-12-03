"""Runs inside the accounts service's own sandbox (smoke_sandbox.sh starts it with the unit's settings) next to the real
logo worker service: a logo goes in, comes out of the worker, crosses the mounts into the store, is approved and served.

Exit 0 when every step worked, 1 with the step that failed."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import tcp_accounts as A  # noqa: E402
from test_clans import Player  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
# never import test_logos here: it fakes the sandbox (os.chmod, os.rename) that this run exists to test for real


def logo_png() -> bytes:
    import io
    img = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((40, 40, 360, 360), fill=(200, 60, 60, 255))
    d.rectangle((150, 120, 250, 280), fill=(240, 220, 90, 255))
    d.polygon([(200, 60), (330, 300), (70, 300)], outline=(30, 30, 40, 255), width=12)
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def step(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ((" - " + detail) if detail else ""), flush=True)
    if not ok:
        sys.exit(1)


def main():
    cfg = json.load(open(sys.argv[1], encoding="utf-8"))
    acc = A.Accounts(cfg)
    lg = acc.clans.logos
    step("logos are on", lg.enabled())
    lead = Player(acc, "Smoke%d" % (int(time.time()) % 100000))
    r = lead.do("create", name="Smoke Test %d" % (int(time.time()) % 1000), tag="SM%d" % (int(time.time()) % 100))
    step("a clan is made", bool(r.get("clan")), json.dumps(r)[:200])
    s = lg.submit_upload(lead.id, logo_png(), "127.0.0.1")
    lid = s["history"][0]["id"]
    step("an upload is accepted", s["history"][0]["state"] == "processing")
    state = "processing"
    for _ in range(60):
        lg.collect()
        state = lg.state(lead.id)["history"][0]["state"]
        if state != "processing":
            break
        time.sleep(0.5)
    step("the worker's answer crosses into the store and waits for review", state == "pending", state)
    d = lg.decide({"id": lid, "decision": "approve", "by": "smoke"})
    sha = acc.store.one("SELECT sha FROM cl_logos WHERE id=?", (lid,))["sha"]
    step("approved", d is not None and bool(sha))
    media = lg.path("media", sha + "-128.png")
    step("the approved image is published for the media host", os.path.exists(media), media)
    hb = lg.path("outbox", ".heartbeat")
    step("the worker reports in", os.path.exists(hb))
    acc.health.cfg["media_check"] = False
    res = acc.health.run()
    step("the watchdog sees a healthy worker", res["worker"][0] == "ok", res["worker"][1])
    step("and a healthy queue", res["logo_queue"][0] == "ok", res["logo_queue"][1])
    step("and no hand-over failures", res["collect"][0] == "ok", res["collect"][1])
    print("smoke: every step passed")


if __name__ == "__main__":
    main()
