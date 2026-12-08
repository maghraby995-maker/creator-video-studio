# Onboarding: set up the studio on a new machine

You are Claude Code, setting this studio up for a new creator. `setup/PROMPT.md` is what they pasted; this file is the detail behind it. Work through the phases in order. **Never mark a step done without running its check.** Talk to the creator in their language (Egyptian Arabic by default): one short update per step, with ✅ done, ⚠️ works with a limit, ❌ failed (plus the exact fix).

## Ground rules

- **They install system software; you install pip packages.** System installs (Python, Git, FFmpeg, Edge, a GPU driver) change their machine: give the exact command or link and wait. If they say "اعملها انت", run `winget` with their yes, one package at a time.
- **Never delete or overwrite their files.** Append to `~/.claude/CLAUDE.md`, never replace it. If a skill with the same name already exists in `~/.claude/skills/`, ask before replacing it.
- **Two failures on one step: stop.** Show the last 10 lines of the error, say what you think it is, and give the fix from the table at the end of this file.
- **Paths:** prefer a folder with no spaces and no Arabic letters, on the drive with the most free space (30 GB+).
- **Shell:** on Windows, run the studio's `.sh` scripts and the runbook in Git Bash (`"C:\Program Files\Git\bin\bash.exe"`). Set `PYTHONIOENCODING=utf-8` in every shell that runs WhisperX or prints Arabic.

## Phase 1 · The folder

1. First look for an already-extracted kit: the session folder, or a folder inside it, holding `CLAUDE.md`, `setup/` and `.claude/skills/` (the zip's top level is `START-HERE.html`, `INSTALL-VIDEO.mp4` and `studio/`; the buyer opens the top folder, so the studio is usually its `studio/` subfolder, and that subfolder is the studio folder). If its path has no spaces or Arabic letters and its drive has 30 GB free, that is the studio folder; otherwise propose `D:\Studio` and move it there with their yes, then skip Phase 2 steps 1 and 2.
2. No extracted kit: ask the creator to make a folder for the studio (for example `D:\Studio`) and send you its full path. Wait.
3. Check that the folder exists, is writable (write and remove a test file), and has free space. Report the free GB.

## Phase 2 · The kit

1. Ask for the kit: the `creator-video-studio.zip` path on their machine, or a download link. Wait.
2. Extract it so the studio root is the folder itself: `<folder>/CLAUDE.md`, `<folder>/setup/`, `<folder>/.claude/skills/` (if the zip made a `creator-video-studio/` subfolder, move its contents up one level).
3. Check: `CLAUDE.md`, `LANES.md`, `setup/verify.py` and 17 folders in `.claude/skills/` exist. Read `setup/VERSION`.
4. If the session tools allow, switch the session to the studio folder; the studio's own skills auto-load only there.

## Phase 3 · Scan the machine

Report one table before installing anything: OS and version, CPU, RAM, GPU (`nvidia-smi` on Windows/Linux; on a Mac, Apple Silicon or Intel), free disk, and what is already there (`python --version`, `ffmpeg -version`, Git Bash, Edge). Then say what you will install, in what order, and roughly how long it takes (the WhisperX model alone is about 3 GB).

## Phase 4 · Install, one by one (check each before the next)

| # | Piece | Windows | Mac | Check |
|---|-------|---------|-----|-------|
| 1 | Python 3.13 (3.12 is fine; not 3.14) | `winget install Python.Python.3.13`, or python.org with "Add python.exe to PATH" ticked | `brew install python@3.13` | new terminal: `python --version` |
| 2 | Git (Git Bash) | `winget install Git.Git` | preinstalled (`xcode-select --install`) | `"C:\Program Files\Git\bin\bash.exe" --version` |
| 3 | FFmpeg (full build) | `winget install Gyan.FFmpeg`; it lands in `%LOCALAPPDATA%\Microsoft\WinGet\Links` | `brew install ffmpeg` | `ffmpeg -version`, `ffprobe -version` |
| 4 | Python packages | `python -m pip install --upgrade pip` then `python -m pip install -r setup/requirements.txt` | same | `python setup/verify.py` → the `pip …` lines OK |
| 5 | CUDA torch (NVIDIA only) | `python -m pip install --force-reinstall torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu126` | skip (CPU/MPS) | `python -c "import torch;print(torch.cuda.is_available())"` → True |
| 6 | Edge (graphics renderer) | preinstalled | install from microsoft.com/edge | verify.py `edge for graphics` OK |
| 7 | Studio assets | `python workflows/synth-sfx.py` and `python workflows/make-lut.py` | same | verify.py `sfx pack` and `house LUT` OK |
| 8 | WhisperX warm-up | see below | same | a JSON lands in the scratch folder |
| 9 | ElevenLabs Scribe v2 (optional, recommended for Arabic dialects) | the creator makes an ElevenLabs account and API key (speech-to-text permission) and pastes it into `~/.claude/secrets/elevenlabs.env` as `ELEVENLABS_API_KEY=sk_...` **themselves**; never ask them to paste the key in chat | same | verify.py `scribe key` OK |
| 10 | HyperFrames (the graphics engine) | `winget install OpenJS.NodeJS.LTS`, new terminal, then `cd tools/hf-test && npm install` | `brew install node`, same `npm install` | `ls tools/hf-test/node_modules/hyperframes` |

After step 3 on Windows, the current shell may not see the new PATH: open a new one, or prefix `export PATH="$PATH:$LOCALAPPDATA/Microsoft/WinGet/Links"` in Git Bash.

**Step 5 detail.** After the swap, run `python -m whisperx --help`. If pip complained about whisperx wanting another torch, run `python -m pip install whisperx==3.8.6 --no-deps` and check again. 4 GB of VRAM or less: plan `--model medium`. 6 GB: `large-v3` with `--compute_type int8 --batch_size 8`.

**Step 8, the WhisperX warm-up** (it downloads the model once; say so before it starts):
```bash
export PYTHONIOENCODING=utf-8
ffmpeg -v error -y -f lavfi -i "sine=f=300:d=4" -ar 16000 setup/_warmup.wav
python -m whisperx setup/_warmup.wav --model large-v3 --device cuda --compute_type int8 --language ar --output_format json --output_dir setup/_warmup
```
No NVIDIA GPU: `--device cpu --model medium --compute_type int8`, and change the WhisperX line in `.claude/skills/autopilot/runbook.md` and `.claude/skills/rough-cut/SKILL.md` to match. Then delete `setup/_warmup*` (they're yours, made in this step).

**Step 9, why Scribe.** Rough-cut transcribes with `workflows/scribe.py` first and falls back to WhisperX with no key or no credit. On Egyptian speech Scribe writes the dialect as spoken and keeps false starts the cut needs, where WhisperX drifts into formal Arabic (tested on three Egyptian raws: dialect spelling, false starts and English terms all came out better). It costs ElevenLabs credit per minute of audio; skipping it is fine, the studio works on WhisperX alone.

## Phase 5 · Make it theirs: paths, skills, memory

1. `python setup/personalize.py` (the handle comes later, in question 1; re-run it with `--handle` then).
2. **Skills.**
   - The 17 studio skills already sit in `<studio>/.claude/skills/`; they load when a session runs in the studio folder.
   - Copy `setup/router-skill/` to `~/.claude/skills/<handle>-video-edit/` (use `my-video-edit` until you know the handle) and fill every `{{…}}` you already know (`STUDIO_ROOT_WIN`, `MACHINE`, `LANGUAGE`). The rest is filled after the interview. This is the skill that lets "فيديو جديد" work from any chat.
   - Copy `setup/extra-skills/egyptian-content-agent/` to `~/.claude/skills/egyptian-content-agent/` (stations 1 and 6 use it). After the interview, rewrite its niche, pillars and audience to theirs.
   - Check: list `~/.claude/skills/` and show it. Tell them a **new** chat is needed for new skills to load.
3. **Memory.** Append a section to `~/.claude/CLAUDE.md` (create it if missing): the studio path, the raw inbox `<studio>/projects/Shot/`, the OS and GPU, the WhisperX device/model line, and "Facebook/Metricool/Canva: not connected yet". Only machine and account facts go there; rules stay in the studio.
4. **Reset the status board.** In `LANES.md` → "Loop stations × app", set every station that depends on an account (vidIQ, Canva, Metricool) to ⚠️ with the blocker "not connected on this machine yet". Those rows described the original creator's accounts.

## Phase 6 · The install report

Run `python setup/verify.py` and send one table: each piece, ✅/⚠️/❌, and for each ⚠️/❌ the exact thing **they** must do (a link, a command, a click). Optional pieces (GPU, router skill until the interview) are ⚠️, never ❌. Only continue to the interview when nothing is MISS, or when they say to go on anyway.

## Phase 7 · The interview (one question at a time)

Ask each question alone, wait, act on the answer, show what you understood in 3–5 lines, save it, then ask the next. Accept files dropped into `projects/_brand/` (make `references/`, `fonts/`, `thumbnails/` subfolders there and tell them where to drop what).

### Q1 · Your platform links
- Ask for every profile link (YouTube, TikTok, Instagram, Facebook, others).
- Study them: with vidIQ connected, `vidiq_channel_stats`, `vidiq_channel_videos`, `vidiq_video_transcript` for YouTube and `vidiq_ig_profile` / `vidiq_ig_profile_reels` for Instagram; otherwise the browser (read pages as text). Look at their 10 newest and 5 best posts: topics, hook style, length, pace, on-screen text, captions, posting rhythm, language, how they talk.
- Save: `projects/_brand/profile.md` (the findings, dated), `presets/brand/default/strategy.md` (fill §1 positioning and audience, §3 pillars, §4 named series, §6 keyword bank (`vidiq_keyword_research` on their niche); keep §2 formats, §5 structures and §8 rules, which are the method, and tune them only where their data disagrees), `presets/brand/default/voice.md` (fill "To fill from the creator's samples"; replace the original creator's series and details with theirs), the niche and pillars in `~/.claude/skills/egyptian-content-agent/SKILL.md`, and the handle (`python setup/personalize.py --handle <handle>`). Replace the original creator's words in `transcript-corrections.json` only where they clash with this niche. Remove the "Kit note" line at the top of `strategy.md`, `voice.md` and `copy.md` once each is filled.
- Series and topic: if they run a series, record its tag in `copy.md` → "Series tag" and its shape in `voice.md`. Put their dialect and niche in the WhisperX `--initial_prompt` in `.claude/skills/autopilot/runbook.md` (it reads «عن موضوع القناة» until then): it is what keeps Whisper from translating into formal Arabic.

### Q2 · Your font
- Ask for the font name or file. Offer 3 good free options for their language if they have none (Arabic: Cairo, Tajawal, Almarai, Readex Pro from Google Fonts).
- Put it at `assets/fonts/HouseFont.otf` (a .ttf can keep the name `.otf`; Chrome/Edge read it by content).
- The code sends Arabic letters and digits to the house font, and Latin to Segoe UI Bold (`@font-face … unicode-range` in `kinetic.py`, `render.py`, `thumbnail.py`, `intro3d.py`). If the creator writes in English, or their font has good Latin, drop the `unicode-range` and the Segoe fallback in those 4 files.
- Update the Type table in `presets/youtube/default/default-overlay-style.md`, `kinetic-style.md` and `presets/tiktok/raw/README.md` (the sizes there were tuned for a font that draws small; re-check them on a test render).
- Check: render one test frame (Phase 8) and look at it before saying ✅.

### Q3 · Your colours
- Ask for 2–4 colours (hex, a screenshot, or "زي القناة"). From Q1 you can propose a palette taken from their thumbnails.
- Map them to tokens: `accent` (replaces violet: borders, labels, highlights), `highlight`, `lavender` (soft secondary text), `money` (numbers and money), `ink` (dark base).
- `python setup/recolor.py --accent … --money … [--highlight … --lavender … --ink …]`, read the dry run, then add `--apply`.
- Update the house-look sentence at the top of `default-overlay-style.md` ("violet, green and white, and nothing else") to their palette, and in `presets/youtube/default/README.md#grade` tune the LUT tints (`make-lut.py`: `SHADOW_TINT`, `HIGHLIGHT_TINT`) toward their accent, then `python workflows/make-lut.py`.

### Q4 · Your editing style
- Ask for 2–5 reference videos (theirs or others') and/or files dropped into `projects/_brand/references/`.
- Watch them: frames every 2 s (`ffmpeg -vf fps=0.5,scale=320:-1,tile=6x4`), and the transcript or audio. Note the cut pace (cuts per minute, pauses kept), captions (words per line, position, highlight style), graphics per minute, zooms and punch-ins, SFX density, music, intro style, the face vs screen split.
- Save: `presets/youtube/default/kinetic-style.md` and `creative-moves.md` (which moves to keep, drop or add), `presets/tiktok/raw/README.md` (captions), `max_pause` in the drops defaults, graphic density in `.claude/skills/autopilot/SKILL.md` → Stage 1 if theirs differs. Each change gets a dated note "(creator, YYYY-MM-DD)".

### Q5 · Your thumbnail style
- Ask for 3–5 thumbnails they like (theirs or others'), or a description. Ask if they want a character or a cut-out of themselves (then poses go into `assets/character/`, see its README).
- Save: `presets/brand/default/thumbnail.md` and `social-design.md`. Replace the original creator's character rules with theirs, or with "no character" (then the specs simply omit the `character` key).
- Icons: `assets/3dicons/` holds 119 free 3D icons (CC0). After Q3, set `STOPS` in `tint.py` to a dark-to-light ramp of their accent and run `python assets/3dicons/tint.py` so the `violet/` set matches their colours.
- Check: make one sample cover with `workflows/thumbnail.py` and show it. Then set their name and handle as `badge` in a copy of `workflows/carousel-example.json`, render it with `python workflows/carousel.py <copy>`, and show the sheet: that is how every carousel will look.

### Q6 · How you write captions, and where you post
- Ask which platforms they post on, how they write captions (send 3 past captions), hashtag habits, CTA, emoji use, and how they publish (by hand, or Metricool later).
- Ask their week: which day they plan (ideas and scripts) and which day or days they film, then how often and when they post.
- Save: `presets/brand/default/copy.md` (per platform, and Posting: cadence, times, carousels), `strategy.md` §7 (their ideas day and shoot days), the platforms line in `CLAUDE.md` → Platforms, and the delivery line in the router skill.

If Metricool is connected, pull the best posting hours once into `lanes/metricool/best-times.md` (the stub there says how).

Then write `presets/brand/default/DESIGN.md`: a one-page digest of their look (identity, colours, fonts, thumbnail and carousel rules, each with a pointer to the file that owns it) that design tools like Canva or Claude Design read first. It points, it never becomes the home of a number.

After Q6, fill the remaining `{{…}}` in `~/.claude/skills/<handle>-video-edit/SKILL.md` (rename its folder and `name:` to the real handle) and show them the finished file.

## Phase 8 · Test drive

1. Render a test graphic in their font and colours (any short `kinetic.py` move, or `workflows/thumbnail.py` with a sample spec) and show the frame.
2. Explain the daily use in 5 lines: drop the raw in `projects/Shot/` (or `projects/Short-01/`), open a new chat, say "فيديو جديد"; Claude edits and sends a preview; "تمام" exports; then covers and captions; nothing goes out without their yes.
3. Offer to run the first real video now.

## Troubleshooting (the fix for each known failure)

| Symptom | Cause | Fix |
|---------|-------|-----|
| `python` opens the Microsoft Store or "not found" | the Store alias, or PATH not ticked | Settings → Apps → Advanced app settings → App execution aliases → turn off python.exe; reinstall with "Add to PATH" |
| `ffmpeg` not found right after winget | the shell started before the install | new terminal, or add `%LOCALAPPDATA%\Microsoft\WinGet\Links` to PATH |
| WhisperX crashes with `UnicodeEncodeError` | Windows console encoding | `export PYTHONIOENCODING=utf-8` (`$env:PYTHONIOENCODING="utf-8"` in PowerShell) |
| `torch.cuda.is_available()` is False on an NVIDIA PC | the CPU build of torch came with whisperx | Phase 4 step 5; update the NVIDIA driver if it's still False |
| `CUDA out of memory` | 4–6 GB card | `--compute_type int8 --batch_size 4`, or `--model medium` |
| Transcription takes ages | CPU only | `--model medium --compute_type int8`; leave the PC on; it's a one-time pass per video |
| Formal Arabic in the transcript (ستختار، ليس) | Whisper translated a stretch | the dialect re-run in `rough-cut` |
| Graphics step fails: "Executable doesn't exist … msedge" | Edge missing (Mac/Linux) | install Edge; or change `channel="msedge"` to Chrome (`channel="chrome"`) in `kinetic.py` and `thumbnail.py` |
| Arabic shows as boxes or blank | the font has no Arabic, or it's not at `assets/fonts/HouseFont.otf` | re-do Q2; check the file name |
| `bash: finalize.sh: not found` / `\r` errors | ran in PowerShell, or the file got CRLF endings | run in Git Bash; `sed -i 's/\r$//' *.sh` |
| Picture and voice drift apart | phone variable frame rate | the sync check in `edit-video` step 3 |
| Disk full mid-render | 4K raws plus renders | `./prune.sh` on finished jobs; keep 30 GB+ free |
| New skills don't trigger | skills load at chat start | open a new chat (in the studio folder) |
| Claude asks "how?" at each step | the session isn't in the studio folder | start the chat there, or say "استخدم سكيل <handle>-video-edit" |
