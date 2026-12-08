"""Fill the kit's placeholders for this machine: the studio path and the creator's handle.

Usage: python setup/personalize.py [--handle name]     (run from the studio root; the root is this folder)
Safe to re-run: it only replaces placeholders that are still there.
"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".md", ".py", ".json", ".sh", ".txt", ".cube"}


def bash_path(p: Path) -> str:
    s = p.as_posix()
    if len(s) > 1 and s[1] == ":":                      # G:/x -> /g/x (Git Bash)
        s = "/" + s[0].lower() + s[2:]
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--handle", help="the creator's handle without @")
    a = ap.parse_args()
    subs = {
        "{{STUDIO_ROOT}}": ROOT.as_posix(),
        "{{STUDIO_ROOT_BASH}}": bash_path(ROOT),
        "{{STUDIO_ROOT_WIN}}": str(ROOT),
    }
    if a.handle:
        subs["{{HANDLE}}"] = a.handle.lstrip("@")
    changed = 0
    for f in ROOT.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in TEXT or "setup" in f.relative_to(ROOT).parts[:1]:
            continue
        text = f.read_text(encoding="utf-8", errors="surrogateescape")
        new = text
        for k, v in subs.items():
            new = new.replace(k, v)
        if new != text:
            f.write_text(new, encoding="utf-8", errors="surrogateescape", newline="")
            changed += 1
    left = [str(f.relative_to(ROOT)) for f in ROOT.rglob("*")
            if f.is_file() and f.suffix.lower() in TEXT and "setup" not in f.relative_to(ROOT).parts[:1]
            and any(k in f.read_text(encoding="utf-8", errors="ignore") for k in subs)]
    print(f"root: {ROOT}\nfiles updated: {changed}")
    print("placeholders left in: " + (", ".join(left) if left else "none"))


if __name__ == "__main__":
    main()
