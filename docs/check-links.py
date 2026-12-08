"""Keep the pointers honest: every relative markdown link, every `Story: archive#x`,
and every `lab-notes.md#x` must land on a real file and anchor.

Usage: python docs/check-links.py   (exit 1 on any broken pointer)
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKIP = {"projects", ".git", "node_modules", "dist"}
ARCHIVE = REPO / "docs" / "lab-notes-archive.md"


def slug(h):
    return re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")


def anchors(path):
    text = path.read_text(encoding="utf-8")
    return {slug(m) for m in re.findall(r"^#+\s+(.+)$", text, re.M)} | set(re.findall(r'<a id="([^"]+)"', text))


def main():
    docs = [p for p in REPO.rglob("*.md") if not SKIP & set(p.relative_to(REPO).parts)]
    broken, total = [], 0
    for doc in docs:
        text = doc.read_text(encoding="utf-8")
        text_no_code = re.sub(r"```.*?```", "", text, flags=re.S)
        targets = []
        for link in re.findall(r"\]\(([^)\s]+)\)", text_no_code):
            if re.match(r"[a-z]+://|mailto:", link):
                continue
            path, _, anchor = link.partition("#")
            targets.append(((doc.parent / path).resolve() if path else doc, anchor))
        for anchor in re.findall(r"archive#([\w-]+)", text_no_code):
            targets.append((ARCHIVE, anchor))
        for anchor in re.findall(r"lab-notes\.md#([\w-]+)", text_no_code):
            if doc.name == "lab-notes.md":   # a lane's notes linking into themselves; elsewhere the stories live in the archive
                targets.append((doc, anchor))
        for target, anchor in targets:
            total += 1
            if not target.exists():
                broken.append(f"{doc.relative_to(REPO)} -> {target} (missing file)")
            elif anchor and target.suffix == ".md" and anchor not in anchors(target):
                broken.append(f"{doc.relative_to(REPO)} -> {target.name}#{anchor} (missing anchor)")
    # also scan python sources for lab-notes anchors
    for py in REPO.rglob("*.py"):
        if SKIP & set(py.relative_to(REPO).parts) or py == Path(__file__).resolve():
            continue
        for anchor in re.findall(r"lab-notes\.md#([\w-]+)", py.read_text(encoding="utf-8")):
            total += 1
            notes = py.parent / "lab-notes.md"
            if not notes.exists() or anchor not in anchors(notes):
                broken.append(f"{py.relative_to(REPO)} -> lab-notes.md#{anchor}")
    for b in broken:
        print("BROKEN", b)
    print(f"links: {total} checked across {len(docs)} docs, {len(broken)} broken")
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
