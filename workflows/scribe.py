"""ElevenLabs Scribe v2 transcription -> a WhisperX-shaped transcript, so rough-cut and captions run unchanged.

Tested 2026-10-30 against WhisperX on short-018, short-017 and long-03: Scribe writes
Egyptian dialect as spoken (ظبط not زبط, هديلهم not هدلهم), keeps restarts and fillers (آآآ) so cuts can find them, and
its word starts sit within ~10 ms of WhisperX's aligned ones. It writes English terms in Latin script; on-screen text is
Arabic script only, so every Latin word goes through transcript-corrections.json (plus an Arabic prefix like ال / بال).

Writes, in projects/<job>/transcript/:
  <stem>.json            every word, fillers included (the cut source: rough-cut reads this)
  captions/<stem>.json   the same words without filler sounds (the caption source: text_from)
  scribe.raw.json        the untouched API reply
The key is read from C:/Users/<you>/.claude/secrets/elevenlabs.env (ELEVENLABS_API_KEY=sk_...). It is never printed.

Usage: python workflows/scribe.py projects/<job> [raw/<file>] [--from S --to S]
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
KEY_FILE = Path.home() / ".claude" / "secrets" / "elevenlabs.env"
API = "https://api.elevenlabs.io/v1/speech-to-text"
QUOTES = "\"'«»“”"
FILLER = re.compile(r"^[آاءإأمهـ]+[؟?!.,،]*$")          # آآآ / ممم / إإإ: sounds, not words
PREFIX = re.compile(r"^(وبال|فبال|بال|وال|فال|لل|ال|و|ب|ل|ف)?ـ?\s*([A-Za-z][A-Za-z'.-]*)([؟?!.,،]*)$")
EXTRA = {   # Latin words Scribe wrote that the shared corrections file did not have yet (2026-10-30)
    "claude": "كلود", "cloude": "كلود", "cloud": "كلود", "clode": "كلود", "claud": "كلود", "content": "كونتنت", "comment": "كومنت", "comments": "كومنتس",
    "graphic": "جرافيك", "graphics": "جرافيكس", "motion": "موشن", "designs": "ديزاينز", "theme": "ثيم", "themes": "ثيمز",
    "channel": "تشانل", "still": "ستيل", "video": "فيديو", "app": "أبلكيشن", "ai": "إيه آي",
}


def key():
    if not KEY_FILE.exists():
        sys.exit(f"no ElevenLabs key at {KEY_FILE}: use the WhisperX fallback (rough-cut step 1)")
    m = re.search(r"^ELEVENLABS_API_KEY=(\S+)", KEY_FILE.read_text(encoding="utf-8"), re.M)
    if not m or not m.group(1).startswith("sk_"):
        sys.exit(f"no valid key in {KEY_FILE} (it must start with sk_)")
    return m.group(1)


def corrections():
    c = json.loads((REPO / "transcript-corrections.json").read_text(encoding="utf-8-sig"))["corrections"]
    table = {k.lower(): v for k, v in c.items() if " " not in k}
    for k, v in EXTRA.items():
        table.setdefault(k, v)
    return table


def arabize(word, table, unknown):
    m = PREFIX.match(word)
    if not m:
        return word
    pre, latin, punct = m.group(1) or "", m.group(2), m.group(3)
    ar = table.get(latin.lower())
    if ar is None:
        unknown.add(latin)
        return word
    if pre.endswith("ال") and ar.startswith("ال"):
        pre = pre[:-2]
    return pre + ar + punct


def transcribe(wav):
    out = subprocess.run(["curl", "-s", "-X", "POST", API, "-H", f"xi-api-key: {key()}",
                          "-F", "model_id=scribe_v2", "-F", "timestamps_granularity=word", "-F", "tag_audio_events=false",
                          "-F", f"file=@{wav}"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    reply = json.loads(out)
    if "words" not in reply:
        sys.exit(f"Scribe error: {str(reply)[:300]}")
    return reply


JOIN = {("هن", "تجرب"): "هتجرب", ("هن", "جرب"): "هنجرب"}   # Scribe splits the future prefix off a verb


def to_words(reply, ss, table, unknown):
    """API reply -> [{word, start, end}] in raw time, Arabic script, "الـ X" merged."""
    words = []
    for w in reply["words"]:
        t = re.sub(r"[%s]" % QUOTES, "", w["text"]).replace("--", "").strip()
        if w.get("type") != "word" or not t:
            continue
        t = arabize(t, table, unknown)
        if words and re.fullmatch(r"(و|ف|ب)?الـ?", words[-1]["word"]):   # Scribe writes "الـ content" as two words
            prev = words.pop()
            t = arabize(prev["word"].rstrip("ـ") + t, table, unknown) if not t.startswith("ال") else prev["word"].rstrip("ـال") + t
            words.append({"word": t, "start": prev["start"], "end": round(w["end"] + ss, 3)})
            continue
        words.append({"word": t, "start": round(w["start"] + ss, 3), "end": round(w["end"] + ss, 3)})
    joined = []
    for w in words:
        if joined and (joined[-1]["word"], w["word"].rstrip("،.؟")) in JOIN:
            prev = joined.pop()
            joined.append({"word": JOIN[(prev["word"], w["word"].rstrip("،.؟"))] + w["word"][len(w["word"].rstrip("،.؟")):],
                           "start": prev["start"], "end": w["end"]})
        else:
            joined.append(w)
    return joined


def segments(words, gap=0.6):
    segs, cur = [], []
    for w in words:
        if cur and (w["start"] - cur[-1]["end"] > gap):
            segs.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.!?؟]$", w["word"]):
            segs.append(cur); cur = []
    if cur:
        segs.append(cur)
    return [{"start": s[0]["start"], "end": s[-1]["end"], "text": " ".join(x["word"] for x in s), "words": s} for s in segs]


def main(argv):
    job = (REPO / argv[0]).resolve() if not Path(argv[0]).is_absolute() else Path(argv[0])
    rest = [a for a in argv[1:]]
    ss = float(rest[rest.index("--from") + 1]) if "--from" in rest else 0.0
    to = float(rest[rest.index("--to") + 1]) if "--to" in rest else None
    raw = next((job / a for a in rest if a.startswith("raw/")), None) or sorted((job / "raw").glob("Raw.*"))[0]
    out_dir = job / "transcript"
    out_dir.mkdir(exist_ok=True); (out_dir / "captions").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", str(raw)] + (["-t", str(to - ss)] if to else []) + \
              ["-vn", "-ac", "1", "-ar", "16000", str(wav)]
        subprocess.run(cmd, check=True)
        reply = transcribe(wav)
    (out_dir / "scribe.raw.json").write_text(json.dumps(reply, ensure_ascii=False, indent=1), encoding="utf-8")
    table, unknown = corrections(), set()
    words = to_words(reply, ss, table, unknown)
    stem = raw.stem
    (out_dir / f"{stem}.json").write_text(json.dumps({"language": "ar", "engine": "scribe_v2", "segments": segments(words)},
                                                     ensure_ascii=False, indent=1), encoding="utf-8")
    clean = [w for w in words if not FILLER.match(w["word"])]
    (out_dir / "captions" / f"{stem}.json").write_text(json.dumps({"language": "ar", "engine": "scribe_v2", "segments": segments(clean)},
                                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(words)} words ({len(words) - len(clean)} fillers kept out of captions) -> {out_dir}")
    if unknown:
        print("Latin words with no Arabic spelling yet (add them to transcript-corrections.json):", ", ".join(sorted(unknown)))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
