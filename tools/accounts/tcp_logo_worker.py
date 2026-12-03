#!/usr/bin/env python3
"""TrueCombat: Platinum clan logo image worker (accounts 1.7.0): turns submissions into fresh PNGs.

Runs as its own service (tcp-logo-worker.service): its own user, no network, a read-only system, no new privileges,
a system-call filter and a memory cap. The accounts service puts jobs in spool/inbox; this worker answers in
spool/outbox. Nothing it was given leaves it: an uploaded image is decoded, checked and redrawn as new PNGs from its
pixels alone (no metadata, no other bytes), and an editor logo is checked again and drawn from our own SVG.

  inbox/<id>.job   {"id", "kind": "upload" | "editor", "doc"?}       inbox/<id>.bin   the uploaded bytes
  outbox/<id>/     512.png 256.png 128.png 64.png 32.png result.json {"ok", "sha", "dhash"} or {"ok": false, "why"}

Each job runs in a child process with a CPU-time limit and a wall-clock timeout; a job that crashes or hangs the
child fails on its own, and one that was running when the worker stopped fails when it starts again.

  python3 tcp_logo_worker.py --spool /var/lib/tcp-logos --lib-dir /opt/tcp/accounts [--once]

Needs Pillow (python3-pil) and rsvg-convert (librsvg2-bin)."""
import argparse
import hashlib
import importlib
import io
import json
import logging
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tcp_logo_doc as D  # noqa: E402

log = logging.getLogger("tcp-logo-worker")
SIZES = (512, 256, 128, 64, 32)
UPLOAD_MAX = 2 * 1024 * 1024
JOB_MAX = D.DOC_MAX + 4096
SIDE_MIN, SIDE_MAX, PIXELS_MAX = 128, 4096, 16_000_000
CPU_SECONDS = 10
WALL_SECONDS = 30
ID_RE = re.compile(r"[0-9a-f]{32}")
FORMATS = {"png": "PNG", "jpeg": "JPEG", "webp": "WEBP"}


class Refused(Exception):
    """A submission that cannot become a logo; the message goes to the clan."""


def image_kind(head: bytes) -> str | None:
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


# ---------------------------------------------------------------- turning a submission into a 512 px picture
def decode_upload(data: bytes):
    from PIL import Image, ImageCms, ImageOps
    Image.MAX_IMAGE_PIXELS = PIXELS_MAX
    kind = image_kind(data[:16])
    if not kind:
        raise Refused("Upload a PNG, JPEG or WebP image.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        try:
            img = Image.open(io.BytesIO(data), formats=[FORMATS[kind]])
        except (Image.DecompressionBombError, Image.DecompressionBombWarning) as e:
            raise Refused("The image is too large. Use at most %d x %d pixels." % (SIDE_MAX, SIDE_MAX)) from e
        except Exception as e:  # noqa: BLE001  anything the decoder dislikes
            raise Refused("The image could not be read. Save it again as PNG and retry.") from e
        w, h = img.size
        if w > SIDE_MAX or h > SIDE_MAX or w * h > PIXELS_MAX:
            raise Refused("The image is too large. Use at most %d x %d pixels." % (SIDE_MAX, SIDE_MAX))
        if w < SIDE_MIN or h < SIDE_MIN:
            raise Refused("The image is too small. Use at least %d x %d pixels." % (SIDE_MIN, SIDE_MIN))
        if getattr(img, "is_animated", False) or getattr(img, "n_frames", 1) != 1:
            raise Refused("Animated images cannot be used. Upload a single still image.")
        try:
            img.load()
        except Exception as e:  # noqa: BLE001  truncated or damaged
            raise Refused("The image is damaged or incomplete. Save it again and retry.") from e
    img = ImageOps.exif_transpose(img)
    icc = img.info.get("icc_profile")
    if icc:
        try:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            mode = "RGBA" if "A" in img.getbands() else "RGB"
            img = ImageCms.profileToProfile(img.convert(mode), src, ImageCms.createProfile("sRGB"), outputMode=mode)
        except Exception:  # noqa: BLE001  a broken profile: use the pixels as they are
            pass
    img = img.convert("RGBA")
    alpha = img.getchannel("A")
    visible = sum(alpha.point(lambda v: 255 if v > 16 else 0).histogram()[255:])
    if visible < img.size[0] * img.size[1] * 0.05:
        raise Refused("The image is almost entirely transparent.")
    from PIL import ImageStat
    mask = alpha.point(lambda v: 255 if v > 16 else 0)
    if max(ImageStat.Stat(img.convert("RGB"), mask).stddev) < 2.0:
        raise Refused("The image is a single colour. Upload a logo with some detail.")
    return fit(img)


def fit(img):
    """The picture scaled to fit 512 x 512 and centred on a transparent square: a brand-new image."""
    from PIL import Image
    w, h = img.size
    k = 512.0 / max(w, h)
    nw, nh = max(1, round(w * k)), max(1, round(h * k))
    scaled = img.resize((nw, nh), Image.LANCZOS)
    out = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    out.paste(scaled, ((512 - nw) // 2, (512 - nh) // 2))
    return out


def draw_editor(doc, libs: dict, rsvg: str):
    """An editor logo: checked again here (the worker trusts nothing in the inbox), drawn from our own SVG."""
    from PIL import Image
    try:
        checked = D.check(doc, libs, None, len(json.dumps(doc)))
    except D.LogoError as e:
        raise Refused(str(e)) from e
    with tempfile.TemporaryDirectory(prefix="tcp-logo-") as tmp:
        src, dst = os.path.join(tmp, "logo.svg"), os.path.join(tmp, "logo.png")
        with open(src, "w", encoding="utf-8") as f:
            f.write(D.svg(checked, libs))
        try:
            subprocess.run([rsvg, "-w", "1024", "-h", "1024", "-f", "png", "-o", dst, src], check=True, timeout=20,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as e:
            raise Refused("The logo could not be drawn. Simplify it and try again.") from e
        with Image.open(dst, formats=["PNG"]) as img:
            if img.size != (1024, 1024):
                raise Refused("The logo could not be drawn. Simplify it and try again.")
            big = img.convert("RGBA")
    if not big.getchannel("A").getbbox():
        raise Refused("The logo is empty.")
    return big.resize((512, 512), Image.LANCZOS)


def dhash(img) -> str:
    """A 64-bit difference hash of the picture on grey, to spot a rejected logo sent again with small changes."""
    from PIL import Image
    flat = Image.new("RGBA", img.size, (128, 128, 128, 255))
    flat.alpha_composite(img)
    small = flat.convert("L").resize((9, 8), Image.LANCZOS)
    px = list(small.getdata())
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (1 if px[y * 9 + x] > px[y * 9 + x + 1] else 0)
    return "%016x" % bits


def write_set(img, folder: str) -> dict:
    """512 to 32 px PNGs (no metadata of any kind) and the 512's SHA-256."""
    from PIL import Image
    img = Image.frombytes("RGBA", img.size, img.convert("RGBA").tobytes())    # pixels only: nothing else carried over
    # No chmod of the folder: under the outbox (setgid, group tcplogo) and UMask=0007 it is already 2770, so the
    # accounts service can move and later delete it. The unit's RestrictSUIDSGID refuses any chmod that sets setgid.
    os.makedirs(folder)
    for s in SIZES:
        pic = img if s == 512 else img.resize((s, s), Image.LANCZOS)
        path = os.path.join(folder, "%d.png" % s)
        pic.save(path, "PNG", optimize=True)
        os.chmod(path, 0o640)
    with open(os.path.join(folder, "512.png"), "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return {"ok": True, "sha": sha, "dhash": dhash(img)}


# ---------------------------------------------------------------- jobs
def answer(outbox: str, job_id: str, result: dict, folder: str | None = None) -> None:
    """outbox/<id>.tmp is filled, then renamed: the accounts service only ever sees complete answers."""
    tmp = folder or os.path.join(outbox, job_id + ".tmp")
    if folder is None:
        shutil.rmtree(tmp, ignore_errors=True)
        os.makedirs(tmp)                  # 2770 by inheritance, as in write_set
    with open(os.path.join(tmp, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f)
    os.chmod(os.path.join(tmp, "result.json"), 0o640)
    final = os.path.join(outbox, job_id)
    shutil.rmtree(final, ignore_errors=True)
    os.rename(tmp, final)


def work(job: dict, data: bytes | None, outbox: str, libs: dict, rsvg: str) -> None:
    """In the child: the whole job, ending in an answer either way."""
    job_id = job["id"]
    folder = os.path.join(outbox, job_id + ".tmp")
    shutil.rmtree(folder, ignore_errors=True)
    try:
        if job.get("kind") == "upload":
            if data is None or len(data) > UPLOAD_MAX:
                raise Refused("The image is larger than 2 MB.")
            img = decode_upload(data)
        elif job.get("kind") == "editor":
            img = draw_editor(job.get("doc"), libs, rsvg)
        else:
            raise Refused("Unknown submission.")
        result = write_set(img, folder)
    except Refused as e:
        shutil.rmtree(folder, ignore_errors=True)
        result, folder = {"ok": False, "why": str(e)}, None
    except MemoryError:
        shutil.rmtree(folder, ignore_errors=True)
        result, folder = {"ok": False, "why": "The image needs too much memory. Use a smaller image."}, None
    answer(outbox, job_id, result, folder)


def run_job(path: str, inbox: str, outbox: str, libs: dict, rsvg: str) -> None:
    """Claims inbox/<id>.job (renamed to .work), runs it in a limited child, cleans up the inbox."""
    name = os.path.basename(path)
    job_id = name[:-4]
    work_path = os.path.join(inbox, job_id + ".work")
    bin_path = os.path.join(inbox, job_id + ".bin")
    try:
        os.rename(path, work_path)
    except OSError:
        return                                            # someone else took it
    try:
        if os.path.getsize(work_path) > JOB_MAX:
            raise ValueError("job too large")
        with open(work_path, encoding="utf-8") as f:
            job = json.load(f)
        if not isinstance(job, dict) or job.get("id") != job_id:
            raise ValueError("job id")
        data = None
        if job.get("kind") == "upload":
            if os.path.getsize(bin_path) > UPLOAD_MAX:
                raise ValueError("upload too large")
            with open(bin_path, "rb") as f:
                data = f.read()
    except (OSError, ValueError) as e:
        log.warning("job %s unreadable: %s", job_id, e)
        answer(outbox, job_id, {"ok": False, "why": "The submission could not be read. Try again."})
        cleanup(work_path, bin_path)
        return
    pid = os.fork()
    if pid == 0:                                          # the child: limits, then the work
        code = 1
        try:
            resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS + 1))
            resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024 * 1024, 32 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            work(job, data, outbox, libs, rsvg)
            code = 0
        except BaseException:  # noqa: BLE001  never let the child return into the parent's loop
            log.exception("job %s failed", job_id)
        finally:
            os._exit(code)
    deadline = time.time() + WALL_SECONDS
    status = None
    while time.time() < deadline:
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            break
        time.sleep(0.05)
    else:
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)
        status = -1
    if status != 0 and not os.path.isdir(os.path.join(outbox, job_id)):
        shutil.rmtree(os.path.join(outbox, job_id + ".tmp"), ignore_errors=True)
        answer(outbox, job_id, {"ok": False, "why": "The image could not be processed. Try a smaller or simpler image."})
    cleanup(work_path, bin_path)


def cleanup(*paths: str) -> None:
    for p in paths:
        try:
            os.unlink(p)
        except OSError:
            pass


def recover(inbox: str, outbox: str) -> None:
    """Jobs that were running when the worker stopped (one may have crashed it): they fail now, not again."""
    for name in os.listdir(inbox):
        if name.endswith(".work") and ID_RE.fullmatch(name[:-5]):
            job_id = name[:-5]
            if not os.path.isdir(os.path.join(outbox, job_id)):
                answer(outbox, job_id, {"ok": False, "why": "The image could not be processed. Try a smaller or simpler image."})
            cleanup(os.path.join(inbox, name), os.path.join(inbox, job_id + ".bin"))
    for name in os.listdir(outbox):
        if name.endswith(".tmp"):
            shutil.rmtree(os.path.join(outbox, name), ignore_errors=True)


def pass_once(inbox: str, outbox: str, libs: dict, rsvg: str) -> int:
    jobs = []
    for name in os.listdir(inbox):
        if name.endswith(".job") and ID_RE.fullmatch(name[:-4]):
            try:
                jobs.append((os.path.getmtime(os.path.join(inbox, name)), name))
            except OSError:
                pass
    for _, name in sorted(jobs):
        run_job(os.path.join(inbox, name), inbox, outbox, libs, rsvg)
    return len(jobs)


def load_libs(folder: str) -> dict:
    libs = {}
    for name in sorted(os.listdir(folder)):
        m = re.fullmatch(r"logo-lib-(\d+)\.json", name)
        if m:
            lib = D.Library.load(os.path.join(folder, name))
            libs[lib.v] = lib
    if not libs:
        raise SystemExit("no logo library in " + folder)
    return libs


def heartbeat(outbox: str, started: int, jobs: int) -> None:
    """outbox/.heartbeat for the accounts watchdog (1.8.0): when this worker started and when it last looked for work.
    The accounts service only reads folders named by a job id, so it never takes this file for an answer."""
    part = os.path.join(outbox, ".heartbeat.part")
    try:
        with open(part, "w", encoding="utf-8") as f:
            f.write(json.dumps({"at": int(time.time()), "started": started, "pid": os.getpid(), "jobs": jobs}))
        os.replace(part, os.path.join(outbox, ".heartbeat"))
    except OSError as e:                     # never stop working over a heartbeat
        log.warning("heartbeat: %s", e)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--spool", default="/var/lib/tcp-logos")
    ap.add_argument("--lib-dir", default=HERE)
    ap.add_argument("--rsvg", default=shutil.which("rsvg-convert") or "/usr/bin/rsvg-convert")
    ap.add_argument("--once", action="store_true", help="handle the waiting jobs, then exit")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    importlib.import_module("PIL")                    # fail at start, not on the first job
    inbox, outbox = os.path.join(a.spool, "inbox"), os.path.join(a.spool, "outbox")
    libs = load_libs(a.lib_dir)
    recover(inbox, outbox)
    if a.once:
        pass_once(inbox, outbox, libs, a.rsvg)
        return 0
    log.info("logo worker: %s, libraries %s", a.spool, sorted(libs))
    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    started, jobs, beat = int(time.time()), 0, 0.0
    while not stop:
        if time.monotonic() - beat >= 15:
            beat = time.monotonic()
            heartbeat(outbox, started, jobs)
        done = pass_once(inbox, outbox, libs, a.rsvg)
        jobs += done or 0
        if not done:
            time.sleep(1.0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
