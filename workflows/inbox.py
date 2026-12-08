"""The autopilot's ledger: new raws in the inbox -> job folders -> stage tracking -> the next publish slot.

The creator only films and drops the raw in projects/Shot/ (the inbox). Every job moves through 4 stages,
and each one ends at the creator's approval (see .claude/skills/autopilot/SKILL.md):
  1-edit      the full edit (rough cut, audio, graphics, SFX)            -> gate A: approve the review preview
  2-review    fixes from the creator's notes, then the export             -> (gate A passed, export done)
  3-package   thumbnail/cover options + titles, captions, hashtags        -> gate B: pick and approve
  4-publish   the slot and scheduling on Metricool                        -> gate C: approve the slot, then schedule
  done        scheduled (publish.json written)

Usage:
  python workflows/inbox.py scan                  # new raws in the inbox, with format and length
  python workflows/inbox.py intake <file> [name]  # copy the raw (never move it) into projects/<job>/, write RUN.md
  python workflows/inbox.py status                # every job, its stage, who it waits on, and decisions made in the Content program
  python workflows/inbox.py stage <job> <stage> [note]   # move a job to a stage and log it (gates log the approval)
  python workflows/inbox.py slot <job>            # next free slot for this job's format (presets/brand/default/copy.md)
  python workflows/inbox.py handoff <job>         # projects/<job>/upload/: the final, the covers and copy.txt, ready to post
  python workflows/inbox.py archive <job>... [--kind K] [--apply]   # a finished job -> projects/_archive/<kind>/<job>
  python workflows/inbox.py index                 # rewrite projects/_archive/README.md (every finished video)

Active jobs live at projects/<job>. A finished one moves to projects/_archive/<kind>/<job> (kinds: shorts,
long (long videos and the reels cut from them, side by side so their ../<long>/ paths hold), carousels, other).
Archiving rewrites every path that pointed at the old folder, so job_dir() finds a job wherever it is.
"""
import datetime as dt
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import mp4probe  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
PROJECTS = REPO / "projects"
INBOX = PROJECTS / "Shot"
LEDGER = PROJECTS / "_inbox.json"
ARCHIVE = PROJECTS / "_archive"
KINDS = ("shorts", "long", "carousels", "other")
VIDEO = {".mp4", ".mov", ".m4v"}
STAGES = ["1-edit", "2-review", "3-package", "4-publish", "done"]
WAITS = {"1-edit": "Claude (editing)", "2-review": "creator: approve the preview (gate A)",
         "3-package": "creator: pick thumbnail + approve copy (gate B)", "4-publish": "creator: approve the slot (gate C)",
         "done": "-"}
SLOT_HOUR = 22                    # presets/brand/default/copy.md -> Posting: shorts at 22:00 Cairo
LONG_WEEKDAY = 3                  # Thursday (Mon=0)


def ledger():
    return json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {"files": {}}


def job_dir(job):
    """projects/<job> while it is active, projects/_archive/<kind>/<job> once it is archived."""
    for d in [PROJECTS / job] + [ARCHIVE / k / job for k in KINDS]:
        if d.exists():
            return d
    return PROJECTS / job


def key(p):
    return f"{p.name}|{p.stat().st_size}"


def probe(p):
    info = mp4probe.probe(p)
    info["format"] = "long-form" if info["width"] > info["height"] else "short-form"
    return info


def scan():
    led = ledger()
    new = [p for p in sorted(INBOX.iterdir()) if p.suffix.lower() in VIDEO and key(p) not in led["files"]] if INBOX.exists() else []
    for p in new:
        i = probe(p)
        print(f"NEW  {p.name}  {i['format']}  {i['width']}x{i['height']}  {i['duration']:.0f}s")
    if not new:
        print("no new raws in", INBOX)
    return new


def job_name(fmt, when):
    base = f"{'short' if fmt == 'short-form' else 'long'}-{when:%Y-%m-%d}"
    name, n = base, 2
    while job_dir(name).exists():
        name, n = f"{base}-{n}", n + 1
    return name


def intake(src, name=None):
    src = (INBOX / src) if not Path(src).is_absolute() else Path(src)
    i = probe(src)
    name = name or job_name(i["format"], dt.date.today())
    job = PROJECTS / name
    (job / "raw").mkdir(parents=True, exist_ok=False)
    (job / "transcript").mkdir()
    raw = job / "raw" / f"Raw{src.suffix.lower()}"
    shutil.copy2(src, raw)                       # copy, never move (lock: raw-copy)
    if not filecmp.cmp(src, raw, shallow=False):
        sys.exit(f"copy of {src.name} does not match the original")
    short = i["format"] == "short-form"
    run = (PROJECTS / "_template" / "RUN.md").read_text(encoding="utf-8")
    run = (run.replace("# RUN: <job>", f"# RUN: {name}")
              .replace("<YYYY>-W<ww>", f"{dt.date.today():%G-W%V}")
              .replace("youtube | shorts | tiktok | instagram | facebook", "tiktok, shorts, instagram" if short else "youtube")
              .replace("raw/<file> (copied from <original path>)", f"{raw.relative_to(job).as_posix()} (copied from {src}, byte-verified)")
              .replace("long-form | short-form (aspect <w>x<h>)", f"{i['format']} ({i['width']}x{i['height']} as displayed, {i['fps']} fps, {i['duration']:.1f} s)")
              .replace("presets/<platform>/<name>/", "presets/tiktok/raw/" if short else "presets/youtube/default/")
              .replace("resolve | premiere | capcut | chat-only", "resolve (free: ffmpeg render, fcpxml for hand tweaks)")
              .replace("YYYY-MM-DD", f"{dt.date.today():%Y-%m-%d}")
              .replace("- [ ] 01 intake", "- [x] 01 intake"))
    (job / "RUN.md").write_text(run, encoding="utf-8")
    (job / "transcript" / "cuts.json").write_text(json.dumps(
        {"source": raw.relative_to(job).as_posix(), "fps": 30, "segments": [{"in": 0.0, "out": round(i["duration"], 2), "text": "placeholder"}]},
        indent=1), encoding="utf-8")
    if short:  # presets/tiktok/raw: tight cut
        (job / "transcript" / "drops.json").write_text(json.dumps({"drops": [], "keep": [], "max_pause": 0.30}, indent=1), encoding="utf-8")
    led = ledger()
    led["files"][key(src)] = {"job": name, "added": f"{dt.datetime.now():%Y-%m-%d %H:%M}"}
    LEDGER.write_text(json.dumps(led, ensure_ascii=False, indent=1), encoding="utf-8")
    set_stage(name, "1-edit", f"raw arrived: {src.name}")
    print(f"{name}  {i['format']}  {i['duration']:.0f}s  <- {src.name}")
    return name


def stage_of(job):
    m = re.search(r"\*\*stage:\*\*\s*(\S+)", (job_dir(job) / "RUN.md").read_text(encoding="utf-8-sig"))
    return m.group(1) if m else "?"


def set_stage(job, stage, note=""):
    if stage not in STAGES:
        sys.exit(f"stage must be one of {STAGES}")
    run = job_dir(job) / "RUN.md"
    t = run.read_text(encoding="utf-8-sig")
    t = re.sub(r"(\*\*stage:\*\*\s*)\S+", rf"\g<1>{stage}", t) if "**stage:**" in t else \
        t.replace("- **created:**", f"- **stage:** {stage}\n- **created:**", 1)
    t += f"- {dt.datetime.now():%Y-%m-%d %H:%M} · stage -> {stage}{' · ' + note if note else ''}\n"
    run.write_text(t, encoding="utf-8")
    print(f"{job}: {stage}")


# ---------- approvals from the Content program (gates A and B; the creator's choice, 2026-11-29)
# projects/<job>/approvals.json is written ONLY by the suite's Content program (port 8765). A round is the set of
# files the creator judged: gate A = outputs/<job>.preview.mp4, gate B = the cover options in visuals/ + copy.json.
# A new preview (or new covers / copy) is a new round, so an old decision never counts twice.
APPROVED_BY = "creator (Content program)"
GATE_OF = {"2-review": "A", "3-package": "B"}


def preview_of(job):
    p = job_dir(job) / "outputs" / f"{Path(job).name}.preview.mp4"
    return p if p.exists() else None


def cover_options(job):
    """The cover / thumbnail options of gate B: visuals/thumb-A.png, thumb-S1.png, cover-S2.png ... (not the chosen thumb.png, not sheets)."""
    v = job_dir(job) / "visuals"
    out = {}
    for f in sorted(v.glob("*.png")) if v.exists() else []:
        m = re.fullmatch(r"(?:cover|thumb)[-_]([A-Z]|S\d+)", f.stem)
        if m:
            out.setdefault(m.group(1), f)
    return out


def gate_round(job, gate):
    """The round id: the newest modified time of what the creator is judging, '' if there is nothing to judge."""
    d = job_dir(job)
    fs = [preview_of(job)] if gate == "A" else list(cover_options(job).values()) + [d / "copy.json"]
    ts = [f.stat().st_mtime for f in fs if f and f.exists()]
    return dt.datetime.fromtimestamp(max(ts)).strftime("%Y-%m-%dT%H:%M:%S") if ts else ""


def approvals(job):
    f = job_dir(job) / "approvals.json"
    return json.loads(f.read_text(encoding="utf-8-sig")).get("entries", []) if f.exists() else []


def pending_approval(job, stage=None):
    """The creator's decision from the app for this job's current gate and round, if Claude has not acted on it yet."""
    stage = stage or stage_of(job)
    gate = GATE_OF.get(stage)
    rnd = gate_round(job, gate) if gate else ""
    if not rnd:
        return None
    for e in reversed(approvals(job)):
        if e.get("gate") == gate and e.get("round") == rnd and e.get("by") == APPROVED_BY:
            return e
    return None


def pending_text(e):
    if e["gate"] == "A":
        return "Claude: A approved in the app, Claude to export" if e["decision"] == "approved" else \
            "Claude: A changes requested in the app, Claude to fix and re-render"
    return f"Claude: B approved in the app (cover {e.get('pick', '?')}), Claude to hand off" if e["decision"] == "approved" else \
        "Claude: B changes requested in the app, Claude to redo cover / copy"


def status():
    led = ledger()
    jobs = {v["job"] for v in led["files"].values()}
    jobs |= {f.parent.name for f in PROJECTS.glob("*/approvals.json")}   # jobs started by hand, but approved in the app
    if not jobs:
        print("no autopilot jobs yet")
    for j in sorted(jobs):
        if job_dir(j).parent.parent == ARCHIVE:
            continue                                   # finished and archived: projects/_archive/README.md lists them
        s = stage_of(j) if (job_dir(j) / "RUN.md").exists() else "missing"
        p = pending_approval(j, s) if s in GATE_OF else None
        print(f"{j:28} {s:10} waits on: {pending_text(p) if p else WAITS.get(s, '?')}")
        if p and p.get("notes"):
            print(f"{'':28} notes: {p['notes']}")


def taken_slots():
    out = []
    for pub in list(PROJECTS.glob("*/publish.json")) + list(ARCHIVE.glob("*/*/publish.json")):
        for p in json.loads(pub.read_text(encoding="utf-8-sig")).get("posts", []):
            if p.get("date"):                   # older publish.json files log posts without a date
                out.append((p["date"], pub.parent.name))
    return out


def fmt_of(job):
    run = job_dir(job) / "RUN.md"
    return "short-form" if run.exists() and re.search(r"\*\*format:\*\*\s*short-form", run.read_text(encoding="utf-8-sig")) else "long-form"


def slot(job):
    fmt = fmt_of(job)
    busy = {d[:10] for d, j in taken_slots() if j != job and fmt_of(j) == fmt}
    day = dt.date.today() + dt.timedelta(days=1)
    while True:
        ok = day.weekday() == LONG_WEEKDAY if fmt == "long-form" else True
        if ok and day.isoformat() not in busy:
            break
        day += dt.timedelta(days=1)
    print(f"{job}: {fmt} -> {day.isoformat()}T{SLOT_HOUR:02d}:00:00 Africa/Cairo ({day:%A})")
    return day


COPY_ORDER = [("tiktok", "TikTok"), ("shorts", "YouTube Shorts"), ("youtube", "YouTube"), ("instagram", "Instagram"), ("facebook", "Facebook")]


def copy_txt(c):
    """copy.json -> the text the creator pastes, one block per platform (the format of the hand-written copy.txt files)."""
    out = []
    for key, name in COPY_ORDER:
        p = c.get(key)
        if not isinstance(p, dict):
            continue
        tags = " ".join(p.get("hashtags", []))
        if p.get("title"):
            out += [f"=== {name}: title ===", p["title"], ""]
        body = p.get("caption") or p.get("description")
        if body:
            label = f"=== {name} ===" if p.get("caption") else f"=== {name}: description ==="
            out += [label, body + (f"\n\n{tags}" if tags and tags not in body else ""), ""]
        if p.get("tags"):
            out += [f"=== {name}: tags ===", ", ".join(p["tags"]), ""]
        if p.get("publish_at_cairo"):
            out += [f"=== {name}: publish ===", f"{p['publish_at_cairo']} (Cairo)", ""]
    return "\n".join(out).strip() + "\n"


def link(src, dst):
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)                       # a hard link: the same file twice, no extra space (NTFS)
    except OSError:
        shutil.copy2(src, dst)


def cover_first(up):
    """<job>.cover-first.mp4: cover-S1 as the first 2 frames (0.07 s) of the final, so TikTok, Instagram and Facebook
    show the cover with no cover picking by hand (the creator, 2026-11-06). Audio is padded by the same 2 frames."""
    cover = up / "cover-S1.png"
    if not cover.exists():
        cover = up / "cover.png"
    made = []
    for f in sorted(up.glob("*.final.mp4")):
        out = up / f.name.replace(".final.mp4", ".cover-first.mp4")
        if not cover.exists() or (out.exists() and out.stat().st_mtime > max(f.stat().st_mtime, cover.stat().st_mtime)):
            continue
        w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                               "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip().split(",")[:2]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", "0.0667", "-i", str(cover),
                        "-i", str(f), "-f", "lavfi", "-t", "0.0667", "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex",
                        f"[0:v]scale={w}:{h},format=yuv420p,setsar=1,fps=30[c];[1:v]setsar=1[v];"
                        "[c][2:a][v][1:a]concat=n=2:v=1:a=1[ov][oa]", "-map", "[ov]", "-map", "[oa]",
                        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
        made.append(out.name)
    return made


def handoff(job):
    """projects/<job>/upload/ = what gets posted: the final, the covers, copy.txt. Nothing goes to Downloads: it keeps the system drive clean."""
    d = job_dir(job)
    up = d / "upload"
    up.mkdir(exist_ok=True)
    got = []
    for f in sorted((d / "outputs").glob("*.final.mp4")):
        link(f, up / f.name)
        got.append(f.name)
    short = fmt_of(job) == "short-form"
    for f in sorted((d / "visuals").glob("*.png")):
        if re.fullmatch(r"(cover|thumb)([-_].*)?", f.stem):   # cover.png, cover-1, thumb, thumb-A, thumb-S1 (not thumbs-sheet)
            name = re.sub(r"^thumb-(S\d)", r"cover-\1", f.name) if short else f.name
            link(f, up / name)
            got.append(name)
    if short:
        got += cover_first(up)
    txt, hand, cj = up / "copy.txt", next(iter(d.glob("*.copy.txt")), None), d / "copy.json"
    if hand and not txt.exists():
        shutil.move(str(hand), txt)             # the hand-written copy is what was posted
        got.append("copy.txt")
    elif cj.exists() and (not txt.exists() or cj.stat().st_mtime > txt.stat().st_mtime):
        body = copy_txt(json.loads(cj.read_text(encoding="utf-8-sig")))
        if not body.strip():   # long-05 reels: platforms written as plain strings were skipped, copy.txt came out empty
            sys.exit(f"{job}: copy.json has no platform blocks: each platform must be an object, "
                     '{"tiktok": {"caption": "..."}, "shorts": {"title": "...", "caption": "..."}, ...}')
        txt.write_text(body, encoding="utf-8-sig")
        got.append("copy.txt")
    print(f"{job}: upload/ <- {', '.join(got) or 'nothing yet'}")


def kind_of(job):
    n = job.lower()
    if n.startswith("carousel"):
        return "carousels"
    if n.startswith(("long", "_reels-")) or "-reel-" in n:
        return "long"
    if n.startswith("short"):
        return "shorts"
    return "long" if (PROJECTS / job / "RUN.md").exists() and fmt_of(job) == "long-form" else "other"


def spellings(p):
    """How a path can be written in a file: JSON-escaped backslashes, forward slashes, Git Bash."""
    fw = str(p).replace("\\", "/")
    return [str(p).replace("\\", "\\\\"), str(p), fw, "/" + fw[0].lower() + fw[2:]]


def job_texts():
    """The files that can hold a path to another job: job JSON (2 levels deep) and the week plans."""
    bases = [PROJECTS] + [ARCHIVE / k for k in KINDS]
    fs = [f for b in bases for pat in ("*/*.json", "*/*/*.json") for f in b.glob(pat) if "Shot" not in f.parts]
    fs += [f for f in (PROJECTS / "_weeks").rglob("*") if f.suffix in {".json", ".md"}]
    return fs


def rewrite_refs(old, new):
    """After old/ moved to new/: fix ../ paths written from or into it, and absolute paths to it."""
    oldl, n = str(old).lower(), 0
    rel_re = re.compile(r'"((?:\.\./)+[^"\n]+)"')
    abs_res = [(re.compile(re.escape(a) + r'(?=[\\/"])', re.I), b) for a, b in zip(spellings(old), spellings(new))]
    for f in job_texts():
        inside = str(f).lower().startswith(str(new).lower() + os.sep)
        raw = f.read_bytes()
        t = raw.decode("utf-8-sig", errors="surrogateescape")
        if not inside and old.name.lower() not in t.lower():
            continue
        r = f.relative_to(PROJECTS).parts            # ../ paths are relative to the job folder, not to the file
        root = ARCHIVE / r[1] / r[2] if r[0] == "_archive" and len(r) > 3 else PROJECTS / r[0]
        base_old = old if inside else root

        def fix(m):
            tgt = os.path.normpath(base_old / m.group(1))
            if tgt.lower().startswith(oldl + os.sep):
                tgt = str(new) + tgt[len(oldl):]
            return '"' + os.path.relpath(tgt, root).replace("\\", "/") + '"'

        u = rel_re.sub(fix, t)
        for r, b in abs_res:
            u = r.sub(lambda m, b=b: b, u)
        if u != t:
            f.write_bytes(raw[:3] * raw.startswith(b"\xef\xbb\xbf") + u.encode("utf-8", errors="surrogateescape"))
            n += 1
            print(f"  fixed paths in {f.relative_to(PROJECTS)}")
    return n


def archive(jobs, kind=None, apply=False):
    for job in jobs:
        old = PROJECTS / job
        if not old.is_dir() or old.parent != PROJECTS:
            print(f"{job}: not an active job folder, skipped")
            continue
        new = ARCHIVE / (kind or kind_of(job)) / job.lower()
        if new.exists():
            print(f"{job}: {new.relative_to(PROJECTS)} already exists, skipped")
            continue
        print(f"{job} -> {new.relative_to(PROJECTS).as_posix()}")
        if not apply:
            continue
        new.parent.mkdir(parents=True, exist_ok=True)
        if old.is_junction():                   # a cold job left on the HDD: move its real folder, drop the link
            shutil.move(str(old.resolve()), str(new))
            old.rmdir()
        else:
            shutil.move(str(old), str(new))     # a rename on one drive; active jobs (C:) -> archive (G:) is a copy
        rewrite_refs(old, new)
        if (new / "outputs").exists():
            handoff(new.name)
    if apply:
        index()
    else:
        print("dry run. re-run with --apply")


def title_of(d):
    if (d / "copy.json").exists():
        c = json.loads((d / "copy.json").read_text(encoding="utf-8-sig"))
        part = lambda k: c.get(k) if isinstance(c.get(k), dict) else {}
        for t in (c.get("title"), part("shorts").get("title"), part("youtube").get("title"), part("tiktok").get("caption")):
            if isinstance(t, str) and t.strip():
                return t.strip().splitlines()[0]
    for f in [d / "upload" / "copy.txt", d / "caption.txt", *d.glob("*.copy.txt")]:
        if f.exists():
            lines = [x for x in f.read_text(encoding="utf-8-sig").splitlines() if x.strip() and not x.startswith("===")]
            if lines:
                return lines[0]
    return ""


def index():
    """projects/_archive/README.md: every finished job by kind, with its title, date and where its upload files are."""
    led = {v["job"].lower(): v["added"][:10] for v in ledger()["files"].values()}
    names = {"shorts": "شورتس", "long": "فيديوهات طويلة والريلز اللي اتقصت منها", "carousels": "كاروسيل", "other": "تجارب وحاجات تانية"}
    out = ["# الأرشيف: كل اللي خلص", "",
           "كل فولدر فيه الشغل كله. الفيديو النهائي والأغلفة والكابشن في `upload/` جوه كل فولدر. "
           "الملف ده بيتكتب لوحده من `python workflows/inbox.py index`.", ""]
    for k in KINDS:
        ds = sorted((ARCHIVE / k).glob("*/"), key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p.name)]) if (ARCHIVE / k).exists() else []
        ds = [d for d in ds if d.is_dir()]
        if not ds:
            continue
        out += [f"## {names[k]} ({len(ds)})", "", "| الفولدر | اتعمل | العنوان | النشر |", "|---|---|---|---|"]
        for d in ds:
            pub = d / "publish.json"
            posted = ""
            if pub.exists():
                ps = json.loads(pub.read_text(encoding="utf-8-sig")).get("posts", [])
                posted = ps[0].get("date", "")[:10] if ps else ""
            when = led.get(d.name, "") or dt.date.fromtimestamp(d.stat().st_mtime).isoformat()
            title = title_of(d).replace("|", "/")[:80]
            out.append(f"| `{d.name}` | {when} | {title} | {posted or 'مش متسجل'} |")
        out.append("")
    ARCHIVE.mkdir(exist_ok=True)
    (ARCHIVE / "README.md").write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {(ARCHIVE / 'README.md').relative_to(REPO).as_posix()}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # the creator's notes are Arabic; the Windows console is cp1252
    except AttributeError:
        pass
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "scan":
        scan()
    elif cmd == "intake":
        intake(args[0], args[1] if len(args) > 1 else None)
    elif cmd == "status":
        status()
    elif cmd == "stage":
        set_stage(args[0], args[1], " ".join(args[2:]))
    elif cmd == "slot":
        slot(args[0])
    elif cmd == "handoff":
        handoff(args[0])
    elif cmd == "archive":
        kind = args[args.index("--kind") + 1] if "--kind" in args else None
        if kind and kind not in KINDS:
            sys.exit(f"--kind must be one of {KINDS}")
        archive([a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--kind")], kind, "--apply" in args)
    elif cmd == "index":
        index()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
