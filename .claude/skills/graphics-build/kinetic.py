"""Kinetic moves: frame-accurate HTML animation (HyperFrames; KINETIC_ENGINE=edge for the old Playwright loop)
-> hf-graphics/<id>.mov (ProRes 4444, alpha).

Every element animates on its own (word pops with overshoot, icons that draw themselves, ticking
checklists), timed to the spoken words. The style was learned from a reference and is drawn in the
house look: presets/youtube/default/kinetic-style.md (look, layout) and animations.md -> Kinetic (timing).
The constants below mirror them.

Moves:
  kinetic-title  lead (small line, optional) + text built word by word on the spoken words (words_at)
  side-note      icon that draws itself + text; [y]/[g] words get a drawn underline (mark, default on)
  checklist      label + items revealed on the word (items_at); done items tick, the current one glows
  sticker        tilted prism card with a pin, elastic pop
  chapter        numbered diamond + drawn rule + title words
  glass-card     floating glass badge (violet orb icon + text + sub) that slides up, drifts, and leaves small
  cascade        a stack of glass pills cascading in on the spoken words (items_at); the newest one glows
  scene          full-frame violet cutaway (kind: counter | chat | week | title | chapter). It whips in from the right and
                 out to the left, motion-blurred (supersampled), while camera.py / pip.py whip the footage the same way.
                 kind chapter is the topic divider (long-02): a numbered diamond ("number"), a label ("label", default
                 "الجزء <number>") and the topic as "text". List scenes first in the plan, so captions ride on top of them.
                 kind comments is the hook (short-08): viewers' comments ("comments") flooding a glass comment sheet on the
                 spoken words (items_at), names blurred; "whip_in": false opens the video on it.
                 kind site is B-roll of a web page (short-012): a phone in the scene playing "video" (job-relative, a 9:16
                 screen recording, e.g. a scroll of the creator's store; one frame per graphic frame from "video_from" s)
                 under a "label" pill. Record the clip at the scene's length (see presets/tiktok/raw/README.md -> Site B-roll).
  subscribe      the channel's subscribe call (long-02): the 3D character ("pose", assets/character/) pops up beside a
                 glass channel card ("name", "line"); a cursor clicks «اشترك» at clicks_s[0] (it turns to «مشترك» with a
                 tick) and the bell at clicks_s[1] (it rings and sparks). "side": left | right. Times in clicks_s are
                 seconds from the graphic's start; sfx-plan.py puts a click on each.
  flow           a diagram that draws itself (long-02, "more motion and drawings"): "nodes" [{"icon", "text", "sub"}] in a
                 glass panel, right to left, each popping on its spoken word (items_at) as a drawn arrow reaches it; "label".
  versus         two glass columns ("cols": [{"title", "icon"}, ...]) and "rows" [{"col", "text", "ok"}] revealed on the
                 spoken words (items_at), each with a drawn tick (green) or cross (white).
  callout        a hand-drawn marker loop around a frame box ("box": [x, y, w, h], 1920x1080 pixels; pip.py's layout tells
                 where the screen shows a thing) that draws itself, with an optional "label" tag; "color": violet | green.
                 On a phone filming a monitor (short-010) give "raw_t" + "raw_box" instead: workflows/callouts.py finds the
                 box in camera/base.mp4 and writes "box" and "kf", so the loop tracks the screen as it moves.
  stat           a glass card whose number counts up ("value": {"from", "to"}, reaching it at reach_at's word) beside a
                 label ("text") and "sub".
  captions       short-form: the whole cut's speech, 3 words a page, the spoken word in violet
                 (presets/tiktok/raw). Text comes from transcript/words.json minus drops; "text_from"
                 windows swap in a better transcript for a raw-time range (e.g. a dialect re-run);
                 "break_before" adds words that start a new caption page for this job. "y_spans": [{"from", "to", "y"}]
                 (cut seconds, y as a fraction of the height) moves the pages for a stretch, e.g. a reel whose layout
                 changes between a full face and a face-over-screen split (long-02 reels).
Markup in any text: [y]..[/y] highlight (violet), [g]..[/g] money green. The house colours are violet, green and white only.
Anchors: left, right (upper third), low-left, low-right (lower third), low (centred).
Short-form (1080x1920 canvas, from the plan's format): top, top-left, top-right, above the head; bottom (y 1500,
below the captions) when the top of the frame is the subject, e.g. a phone filming a monitor (short-03).

Called by render.py for these moves. Alone: python .claude/skills/graphics-build/kinetic.py <job> [id ...]
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
FONT = (REPO / "assets/fonts/HouseFont.otf").as_uri()
BG = REPO / "assets/backgrounds/prism-leak.mp4"
BG_EQ = "eq=brightness=0.04:saturation=1.35"            # same lift as render.py
PRISM_TINT = "colorize=hue=258:saturation=0.85:lightness=0"   # the prism clip in violet only (house colours)
FPS, POP_S, OUT_S, DRAW_S, STAGGER_S = 30, 0.34, 0.22, 0.45, 0.07   # animations.md -> Kinetic
LEAD_GAP_S, NOTE_TEXT_S, CHAPTER_TEXT_S = 0.18, 0.22, 0.30
WASH = 0.15                                             # default-overlay-style.md (card ink wash)
BACK = "cubic-bezier(.34,1.56,.64,1)"                   # overshoot ease
MOVES = {"kinetic-title", "side-note", "checklist", "sticker", "chapter", "captions", "glass-card", "cascade", "scene",
         "subscribe", "flow", "versus", "callout", "stat"}
SUB_CLICKS = (1.55, 2.55)                                # subscribe: default click times (button, bell), from the start
CHAR = REPO / "assets" / "character"
EXPO = "cubic-bezier(.16,1,.3,1)"                       # animations.md -> Motion layer: glass and cascade entries
WHIP_FRAMES, SHUTTER, WHIP_SAMPLES = 8, 0.5, 16          # presets/tiktok/raw/camera.json -> whip (camera.py whips the footage)
WHIP_S = WHIP_FRAMES / FPS
INOUT = "cubic-bezier(.65,0,.35,1)"                     # in-out cubic: the same pan curve as camera.py's ease()
CAP_WORDS, CAP_PX, CAP_Y, CAP_GAP_S = 3, 84, 0.62, 0.35  # presets/tiktok/raw: 3 words a line, 84 px, 62% of the height
CAP_BAND = 340                                           # captions render in a band around CAP_Y, then pad to full frame
CANVAS_W, CANVAS_H = 1920, 1080                          # set per render: y_spans fractions and callout boxes -> pixels
CAP_STARTERS = {"ولكن", "لكن", "بحيث", "وكمان", "ودي", "الحاجة", "القاعدة", "وهتعرف", "وهتشوف", "شكرا"}
# Engine: hf (HyperFrames, docs/runbook.md -> HyperFrames) or edge (the old Playwright frame loop). KINETIC_ENGINE=edge falls back.
ENGINE = os.environ.get("KINETIC_ENGINE", "hf")
HF = REPO / "tools" / "hf-test"                          # npm install hyperframes lives here
HF_BIN = HF / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"
GSAP = HF / "node_modules" / "hyperframes" / "dist" / "vendor" / "npm" / "gsap@3.15.0" / "dist" / "gsap.min.js"
NODE_DIR = Path(r"C:\Program Files\nodejs")
ASSET_DIR = None                                         # set while building a HyperFrames page: assets are copied in
# animations.md -> Motion timing (2026-11-02): structure items lead their word by 6 frames (numbers stay on it), divider
# titles rise through a line mask, and a glass card's icon and sub-line settle just after the card (follow-through).
LEAD_S = 6 / FPS

# 24x24 line icons. Each entry: (svg shapes, accent). Accent strokes draw in the highlight violet, just after the rest.
ICONS = {
    "camera": [('<rect x="2.5" y="6" width="13" height="12" rx="2.5" pathLength="1"/>', 0),
               ('<path d="M15.5 10.5 21.5 7v10l-6-3.5" pathLength="1"/>', 1)],
    "list": [('<rect x="3.5" y="3.5" width="17" height="17" rx="3" pathLength="1"/>', 0),
             ('<path d="M7.5 8.5h9M7.5 12h9M7.5 15.5h5" pathLength="1"/>', 1)],
    "reels": [('<rect x="3" y="3" width="18" height="18" rx="5" pathLength="1"/>', 0),
              ('<path d="M3 8.5h18M8.5 3l3 5.5M14 3l3 5.5" pathLength="1"/>', 0),
              ('<path d="M10 11.5v6l5-3z" pathLength="1"/>', 1)],
    "money": [('<rect x="2" y="6" width="20" height="12" rx="2.5" pathLength="1"/>', 0),
              ('<path d="M5.5 9.5v5M18.5 9.5v5" pathLength="1"/>', 0),
              ('<circle cx="12" cy="12" r="3" pathLength="1"/>', 1)],
    "clock": [('<circle cx="12" cy="12" r="9" pathLength="1"/>', 0), ('<path d="M12 7v5l3.5 2" pathLength="1"/>', 1)],
    "chart": [('<path d="M3.5 20.5h17" pathLength="1"/>', 0), ('<path d="M7 17v-3M12 17v-6M17 17V8" pathLength="1"/>', 0),
              ('<path d="M5 11l5-4 4 2.5L19.5 4M16 4h3.5v3.5" pathLength="1"/>', 1)],
    "check": [('<circle cx="12" cy="12" r="9" pathLength="1"/>', 0), ('<path d="M7.8 12.3l2.8 2.8 5.6-5.8" pathLength="1"/>', 1)],
    "spark": [('<path d="M12 3.5c.6 4.2 2.3 6 6.5 6.5-4.2.6-5.9 2.3-6.5 6.5-.6-4.2-2.3-5.9-6.5-6.5 4.2-.5 5.9-2.3 6.5-6.5z" '
               'pathLength="1"/>', 0), ('<path d="M19 15.5v4M17 17.5h4" pathLength="1"/>', 1)],
    "laptop": [('<rect x="4.5" y="5" width="15" height="10.5" rx="1.5" pathLength="1"/>', 0), ('<path d="M2.5 19h19" pathLength="1"/>', 1)],
    "phone": [('<rect x="7" y="2.5" width="10" height="19" rx="2.5" pathLength="1"/>', 0), ('<path d="M11 18h2" pathLength="1"/>', 1)],
    "target": [('<circle cx="12" cy="12" r="9" pathLength="1"/>', 0), ('<circle cx="12" cy="12" r="5" pathLength="1"/>', 0),
               ('<circle cx="12" cy="12" r="1.5" pathLength="1"/>', 1)],
    "users": [('<circle cx="9" cy="8" r="3.2" pathLength="1"/><path d="M3 19.5c.4-3.2 2.9-5.2 6-5.2s5.6 2 6 5.2" pathLength="1"/>', 0),
              ('<circle cx="17" cy="9" r="2.4" pathLength="1"/><path d="M16 14.2c2.6-.2 4.6 1.4 5 4.3" pathLength="1"/>', 1)],
    "search": [('<circle cx="10.5" cy="10.5" r="6.5" pathLength="1"/>', 0), ('<path d="M15.5 15.5 21 21" pathLength="1"/>', 1)],
    "folder": [('<path d="M3 7v11a1.5 1.5 0 0 0 1.5 1.5h15A1.5 1.5 0 0 0 21 18V9.5A1.5 1.5 0 0 0 19.5 8H12l-2-2.5H4.5A1.5 1.5 0 0 0 3 7z" '
                'pathLength="1"/>', 0), ('<path d="M7 13.5h10" pathLength="1"/>', 1)],
    "cart": [('<path d="M3 4h2.5l2.2 10.5h10.6L20.5 7H6.6" pathLength="1"/>', 0),
             ('<circle cx="9.5" cy="19" r="1.5" pathLength="1"/><circle cx="17" cy="19" r="1.5" pathLength="1"/>', 1)],
    "megaphone": [('<path d="M4 10v4h3l7 4.5v-13L7 10H4z" pathLength="1"/>', 0),
                  ('<path d="M17.5 9.5a3.5 3.5 0 0 1 0 5M7.5 14l1 4.5" pathLength="1"/>', 1)],
    "chat": [('<path d="M4 5.5h16v10H10l-4.5 3.5v-3.5H4z" pathLength="1"/>', 0), ('<path d="M8 10.5h8" pathLength="1"/>', 1)],
    "userplus": [('<circle cx="9.5" cy="8" r="3.5" pathLength="1"/><path d="M3 19.5c.5-3.5 3.2-5.5 6.5-5.5s6 2 6.5 5.5" '
                  'pathLength="1"/>', 0), ('<path d="M19 8v6M16 11h6" pathLength="1"/>', 1)],
    "wand": [('<path d="M4 20 15 9" pathLength="1"/>', 0), ('<path d="M17 3v4M15 5h4M19.5 10.5v3M18 12h3" pathLength="1"/>', 1)],
    "book": [('<path d="M4 5.5c2.5-1 5.5-1 8 .8v13c-2.5-1.8-5.5-1.8-8-.8z" pathLength="1"/>', 0),
             ('<path d="M20 5.5c-2.5-1-5.5-1-8 .8v13c2.5-1.8 5.5-1.8 8-.8z" pathLength="1"/>', 1)],
    "printer": [('<path d="M6.5 9V3.5h11V9M6.5 17H4.5a1.5 1.5 0 0 1-1.5-1.5v-5A1.5 1.5 0 0 1 4.5 9h15a1.5 1.5 0 0 1 1.5 1.5v5a1.5 1.5 0 0 1-1.5 1.5h-2" '
                 'pathLength="1"/>', 0), ('<rect x="6.5" y="14" width="11" height="7" rx="1" pathLength="1"/>', 1)],
    "shirt": [('<path d="M8.5 3.5 3 6.5l2 4 2.5-1.2V20.5h9V9.3L19 10.5l2-4-5.5-3c-.5 1.6-1.8 2.5-3.5 2.5S9 5.1 8.5 3.5z" pathLength="1"/>', 0),
              ('<path d="M10 13h4" pathLength="1"/>', 1)],
    "scissors": [('<circle cx="6" cy="6.5" r="2.8" pathLength="1"/><circle cx="6" cy="17.5" r="2.8" pathLength="1"/>', 0),
                 ('<path d="M8.4 8 20 18.5M8.4 16 20 5.5" pathLength="1"/>', 1)],
    "upload": [('<path d="M4 15.5v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3" pathLength="1"/>', 0),
               ('<path d="M12 15V3.5M7.5 8 12 3.5 16.5 8" pathLength="1"/>', 1)],
    "globe": [('<circle cx="12" cy="12" r="9" pathLength="1"/>', 0),
              ('<path d="M3 12h18M12 3c2.5 2.6 3.7 5.6 3.7 9s-1.2 6.4-3.7 9c-2.5-2.6-3.7-5.6-3.7-9S9.5 5.6 12 3z" pathLength="1"/>', 1)],
    "store": [('<path d="M4 9.5V20h16V9.5M3 9.5 5 4h14l2 5.5c0 1.4-1.1 2.5-2.5 2.5S16 10.9 16 9.5c0 1.4-1.8 2.5-4 2.5s-4-1.1-4-2.5c0 1.4-1.1 2.5-2.5 2.5S3 10.9 3 9.5z" '
               'pathLength="1"/>', 0), ('<path d="M10 20v-5h4v5" pathLength="1"/>', 1)],
    "card": [('<rect x="2.5" y="5.5" width="19" height="13" rx="2.5" pathLength="1"/>', 0),
             ('<path d="M2.5 10h19M6 15h4" pathLength="1"/>', 1)],
    "puzzle": [('<path d="M5 8h3a2 2 0 1 1 4 0h3v3a2 2 0 1 1 0 4v4H5v-4a2 2 0 1 0 0-4z" pathLength="1"/>', 0),
               ('<path d="M15 11h0" pathLength="1"/>', 1)],
    "tablet": [('<rect x="4.5" y="2.5" width="15" height="19" rx="2.5" pathLength="1"/>', 0), ('<path d="M10.5 18.5h3" pathLength="1"/>', 1)],
    "heart": [('<path d="M12 20s-7.5-4.6-7.5-10A4.3 4.3 0 0 1 12 7.3 4.3 4.3 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10z" pathLength="1"/>', 1)],
    "calendar": [('<rect x="3.5" y="5" width="17" height="15.5" rx="2.5" pathLength="1"/>', 0),
                 ('<path d="M3.5 10h17M8 3v4M16 3v4" pathLength="1"/>', 0), ('<path d="M8 14h3" pathLength="1"/>', 1)],
}

CSS = """
@font-face{font-family:House;src:url('%FONT%');unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,U+0030-0039;}
@font-face{font-family:House;src:local('Segoe UI Bold'),local('SegoeUI-Bold');unicode-range:U+0000-002F,U+003A-05FF,U+2000-206F,U+20A0-20CF;}
:root{--violet:#3B82F6;--lav:#BFDBFE;--hl:#60A5FA;--money:#22C55E;--ink:#0B0F19;
  --back:%BACK%;--inout:cubic-bezier(.65,0,.35,1);--pop:%POP%s;--draw:%DRAW%s;--out:%OUT%s}
html,body{margin:0;width:%W%px;height:%H%px;background:transparent;overflow:hidden}
body{font-family:House;color:#fff;direction:rtl;line-height:1.3}
.y{color:var(--hl)} .g{color:var(--money)}
.pos{position:absolute;width:max-content;max-width:1200px}
body.v .pos{max-width:960px}
.top{left:50%;top:330px;transform:translate(-50%,-50%)}
.top-left{left:64px;top:330px;transform:translateY(-50%)}
.bottom{left:50%;top:1500px;transform:translate(-50%,-50%)}
.bottom .col{align-items:center;text-align:center}
.top-right{right:64px;top:330px;transform:translateY(-50%)}
.top .col{align-items:center;text-align:center}
.top-left .col,.top-right .col{align-items:flex-start;text-align:right}
body.v .main{font-size:100px} body.v .lead{font-size:46px} body.v .text{font-size:64px} body.v .item{font-size:48px}
body.v .stxt{font-size:56px} body.v .ctitle{font-size:70px} body.v .icon{width:110px;height:110px}
body.v .scrim{display:none}
body.v .ex{text-shadow:0 2px 4px rgba(11,15,25,.95),0 4px 16px rgba(11,15,25,.85),0 0 40px rgba(11,15,25,.7),0 0 90px rgba(11,15,25,.4)}
body.v .ex .y,body.v .icon .acc{color:var(--violet);stroke:var(--violet)}
body.v .lab{color:#fff} body.v .item{font-size:54px} body.v .lead{font-size:52px}
.cap{position:absolute;left:50%;top:%CAPY%px;width:max-content;max-width:960px;text-align:center;font-size:%CAPPX%px;line-height:1.25;
  text-shadow:0 3px 10px rgba(0,0,0,.85),0 0 24px rgba(0,0,0,.7),0 0 56px rgba(0,0,0,.5);transform:translate(-50%,-50%);
  animation:capin .18s var(--back) var(--d) both,capout .01s linear var(--e) forwards}
@keyframes capin{0%{opacity:0;transform:translate(-50%,-50%) scale(.8)}100%{opacity:1;transform:translate(-50%,-50%) scale(1)}}
@keyframes capout{to{opacity:0}}
.cw{display:inline-block;
  animation:hot .06s linear var(--ws) both,cold .06s linear var(--we) forwards}
@keyframes hot{to{color:var(--hl);transform:scale(1.08)}}
@keyframes cold{to{color:#fff;transform:none}}
.text,.stk{max-width:900px}
.left{left:96px;top:380px;transform:translateY(-50%)}
.right{right:96px;top:380px;transform:translateY(-50%)}
.low-left{left:96px;top:760px;transform:translateY(-50%)}
.low-right{right:96px;top:760px;transform:translateY(-50%)}
.low{left:50%;top:800px;transform:translate(-50%,-50%)}
.ex{position:relative;isolation:isolate;text-shadow:0 4px 24px rgba(11,15,25,.75),0 2px 6px rgba(11,15,25,.55);
  animation:out var(--out) cubic-bezier(.55,0,1,.45) var(--xd) both}
@keyframes out{to{opacity:0;transform:translateY(-10px) scale(.94)}}
.col{display:flex;flex-direction:column;gap:12px}
.left .col,.low-left .col,.right .col,.low-right .col{align-items:flex-start;text-align:right}
.low .col{align-items:center;text-align:center}
.scrim{position:absolute;inset:-70px -110px;z-index:-1;background:radial-gradient(closest-side,rgba(11,15,25,.5),rgba(11,15,25,0));
  animation:fade .3s ease-out 0s both}
@keyframes fade{from{opacity:0}}
.w{display:inline-block;position:relative;isolation:isolate;animation:pop var(--pop) var(--back) var(--d) both}
@keyframes pop{0%{opacity:0;transform:translateY(18px) scale(.6)}40%{opacity:1}100%{opacity:1;transform:none}}
.ul{position:absolute;left:-6px;right:-6px;bottom:-2px;height:9px;border-radius:5px;background:var(--violet);z-index:-1;
  transform-origin:right;animation:ul .4s var(--inout) var(--d) both}
.ul.g{background:var(--money)}
@keyframes ul{from{transform:rotate(-1.5deg) scaleX(0)}to{transform:rotate(-1.5deg) scaleX(1)}}
.dr{stroke-dasharray:1;stroke-dashoffset:1;animation:draw var(--draw) var(--inout) var(--d) both}
@keyframes draw{to{stroke-dashoffset:0}}
.lead{font-size:52px;opacity:.92}
.main{font-size:124px;line-height:1.2;white-space:nowrap}
.text{font-size:76px}
.icon{width:124px;height:124px;fill:none;stroke:#fff;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round;overflow:visible;
  filter:drop-shadow(0 4px 14px rgba(11,15,25,.6))}
.icon .acc{stroke:var(--hl)}
.lab{display:flex;align-items:center;gap:16px;font-size:36px;color:var(--lav);margin-bottom:6px}
.rule,.rule2{height:4px;overflow:visible;stroke:var(--violet);stroke-width:4;stroke-linecap:round}
.rule{width:110px} .rule2{width:150px}
.item{position:relative;isolation:isolate;display:flex;align-items:center;gap:20px;font-size:56px;padding:6px 22px 6px 18px;
  animation:slide var(--pop) var(--back) var(--d) both}
@keyframes slide{0%{opacity:0;transform:translateX(44px) scale(.9)}40%{opacity:1}100%{opacity:1;transform:none}}
.hl{position:absolute;inset:0;border-radius:14px;z-index:-1;background:linear-gradient(to left,rgba(59,130,246,.6),rgba(59,130,246,0));
  transform-origin:right;animation:grow .35s var(--inout) var(--d) both,fadeout .25s ease-in var(--n) both}
@keyframes grow{from{transform:scaleX(0)}}
@keyframes fadeout{to{opacity:0}}
.badge{position:relative;width:54px;height:54px;flex:none}
.dia{position:absolute;inset:7px;border-radius:9px;background:var(--violet);transform:rotate(45deg);display:grid;place-items:center;
  animation:fadeout .2s ease-in var(--n) both}
.dia b,.dia2 b{transform:rotate(-45deg);color:#fff;font-weight:normal;text-shadow:none}
.dia b{font-size:30px}
.ok{position:absolute;inset:0;border-radius:50%;background:#fff;box-shadow:0 0 16px rgba(59,130,246,.7);display:grid;
  place-items:center;animation:popin .3s var(--back) var(--n) both}
.ok svg{width:34px;height:34px;fill:none;stroke:var(--violet);stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
.tick{animation-delay:var(--tn)}
@keyframes popin{0%{opacity:0;transform:scale(.4)}100%{opacity:1;transform:none}}
.stk{position:relative;padding:26px 40px;border-radius:22px;border:2px solid rgba(59,130,246,.6);background-color:rgba(11,15,25,.85);
  background-size:cover;background-position:center;box-shadow:0 0 40px rgba(59,130,246,.35),0 20px 50px rgba(0,0,0,.4);
  transform:rotate(var(--tilt));animation:stick .45s var(--back) var(--d) both}
@keyframes stick{0%{opacity:0;transform:rotate(calc(var(--tilt) - 10deg)) scale(.5)}45%{opacity:1}
  100%{opacity:1;transform:rotate(var(--tilt)) scale(1)}}
.stxt{font-size:62px} .ssub{font-size:38px;color:var(--lav);margin-top:4px}
.pin{position:absolute;top:-20px;width:46px;height:46px;border-radius:50%;background:var(--violet);color:#fff;font-size:40px;
  line-height:44px;text-align:center;text-shadow:none;box-shadow:0 4px 12px rgba(0,0,0,.35);animation:popin .3s var(--back) .16s both}
.pin.r{right:-20px} .pin.l{left:-20px}
.dia2{width:62px;height:62px;margin:12px;border-radius:12px;background:var(--violet);display:grid;place-items:center;
  box-shadow:0 0 30px rgba(59,130,246,.5);transform:rotate(45deg);animation:spin .42s var(--back) 0s both}
@keyframes spin{0%{opacity:0;transform:rotate(-45deg) scale(.3)}50%{opacity:1}100%{opacity:1;transform:rotate(45deg) scale(1)}}
.dia2 b{font-size:36px}
.ctitle{font-size:78px}
/* motion layer (reference: Kallaway, 2026-10-03): glass cards, cascades, full-frame scenes */
.glass{position:relative;display:flex;align-items:center;gap:26px;padding:26px 36px 26px 30px;border-radius:30px;text-align:right;
  background:linear-gradient(140deg,rgba(32,53,83,.9),rgba(10,15,22,.92) 62%);border:2px solid rgba(96,165,250,.55);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.16),0 0 46px rgba(59,130,246,.42),0 26px 60px rgba(0,0,0,.45);
  animation:glin .5s %EXPO% var(--d) both}
@keyframes glin{0%{opacity:0;transform:translateY(70px) scale(.86)}35%{opacity:1}100%{opacity:1;transform:none}}
.drift{animation:drift var(--dur) linear 0s both}
@keyframes drift{from{transform:translateY(0) scale(1)}to{transform:translateY(-14px) scale(1.025)}}
.orb{width:124px;height:124px;border-radius:50%;flex:none;display:grid;place-items:center;
  background:radial-gradient(circle at 35% 30%,#60A5FA,#2152C7 72%);box-shadow:0 0 30px rgba(59,130,246,.7),inset 0 2px 0 rgba(255,255,255,.25)}
.orb .icon,body.v .orb .icon{width:70px;height:70px;stroke:#fff;filter:none}
.orb .icon .acc,body.v .orb .icon .acc{stroke:#fff}
.gtxt{font-size:78px;line-height:1.2;white-space:nowrap} .gsub{font-size:44px;color:var(--lav);margin-top:2px}
.ex .glass,.ex .pill,.scene{text-shadow:none}
.cas{display:flex;flex-wrap:wrap;gap:22px;justify-content:center;direction:rtl;max-width:1500px}
body.v .cas{max-width:960px;gap:16px}  /* short-03: two wide pills ran off a 1080 frame; now they wrap */
.pill{position:relative;display:flex;align-items:center;gap:18px;padding:16px 30px 16px 20px;border-radius:28px;font-size:62px;
  background:linear-gradient(140deg,rgba(32,53,83,.9),rgba(10,15,22,.92) 65%);border:2px solid rgba(96,165,250,.75);
  box-shadow:0 0 34px rgba(59,130,246,.5),0 18px 40px rgba(0,0,0,.42);white-space:nowrap;
  animation:pillin .44s %EXPO% var(--d) both,pilldim .3s ease-out var(--n) forwards}
.pill.r{--fx:70px} .pill.l{--fx:-70px}
@keyframes pillin{0%{opacity:0;transform:translateX(var(--fx)) scale(.82)}40%{opacity:1}100%{opacity:1;transform:none}}
@keyframes pilldim{to{border-color:rgba(96,165,250,.3);box-shadow:0 0 0 rgba(59,130,246,0),0 18px 40px rgba(0,0,0,.42)}}
.pill .orb{width:88px;height:88px} .pill .orb .icon,body.v .pill .orb .icon{width:50px;height:50px}
body.v .pill{font-size:52px;padding:14px 24px 14px 18px;gap:14px} body.v .pill .orb{width:74px;height:74px}
body.v .pill .orb .icon{width:42px;height:42px}
body:not(.v) .caslab{align-self:center;padding:8px 30px;border-radius:26px;background:rgba(11,15,25,.82);
  border:2px solid rgba(96,165,250,.45);box-shadow:0 0 30px rgba(59,130,246,.35)}
body.v .bottom .caslab{align-self:center;padding:8px 30px;border-radius:26px;background:rgba(11,15,25,.82);
  border:2px solid rgba(96,165,250,.45);box-shadow:0 0 30px rgba(59,130,246,.35)}  /* short-09: a white shirt behind the bottom label */
.caslab{display:flex;align-items:center;justify-content:center;gap:16px;font-size:52px;color:#fff;margin-bottom:22px;
  text-shadow:0 2px 4px rgba(11,15,25,.9),0 4px 16px rgba(11,15,25,.8)}
.scene{position:absolute;inset:0;overflow:hidden;background:radial-gradient(120% 80% at 50% 30%,#101D33,#0B0F19 70%);
  animation:wipin %WHIP%s %INOUT% 0s both,wipout %WHIP%s %INOUT% var(--wo) forwards}
@keyframes wipin{from{transform:translateX(100%)}to{transform:none}}
@keyframes wipout{from{transform:none}to{transform:translateX(-100%)}}
.sbg{position:absolute;inset:-4%;background-size:cover;background-position:center;opacity:.32;mix-blend-mode:screen}
.sglow{position:absolute;inset:0;background:radial-gradient(75% 40% at 50% 32%,rgba(59,130,246,.62),rgba(59,130,246,0) 72%),
  radial-gradient(60% 30% at 50% 100%,rgba(33,82,199,.35),rgba(0,0,0,0) 70%)}
.sgrid{position:absolute;inset:0;background-image:linear-gradient(rgba(96,165,250,.08) 2px,transparent 2px),
  linear-gradient(90deg,rgba(96,165,250,.08) 2px,transparent 2px);background-size:90px 90px;
  -webkit-mask-image:radial-gradient(70% 55% at 50% 40%,#000,transparent);mask-image:radial-gradient(70% 55% at 50% 40%,#000,transparent)}
.sstage{position:absolute;inset:0;animation:push var(--dur) linear 0s both}
@keyframes push{from{transform:scale(1)}to{transform:scale(1.05)}}
.scol{position:absolute;left:0;right:0;top:300px;display:flex;flex-direction:column;align-items:center;gap:40px;text-align:center}
.stitle{font-size:132px;line-height:1.15;white-space:nowrap;max-width:1700px;text-shadow:0 0 40px rgba(59,130,246,.75),0 0 90px rgba(59,130,246,.4)}
.stitle .y{color:#BFDBFE}
body.v .stitle{white-space:normal;max-width:960px;font-size:118px;text-wrap:balance}  /* short-05: long titles ran off a 1080 frame */
.slab{font-size:64px;color:var(--lav)}
.snum{font-size:250px;line-height:1;color:var(--money);direction:ltr;text-shadow:0 0 50px rgba(34,197,94,.45);font-variant-numeric:tabular-nums}
.sunit{font-size:76px;margin-top:-10px}
.bar{width:760px;height:26px;border-radius:13px;background:rgba(255,255,255,.1);overflow:hidden;direction:ltr;
  box-shadow:inset 0 0 0 2px rgba(96,165,250,.35)}
.bar i{display:block;height:100%;width:100%;border-radius:13px;background:linear-gradient(90deg,#2152C7,#60A5FA);
  animation:barw var(--bd) %INOUT% var(--d) both}
@keyframes barw{from{width:var(--fr)}to{width:var(--to)}}
.chip{display:inline-block;padding:14px 38px;border-radius:40px;background:var(--violet);font-size:70px;direction:ltr;
  box-shadow:0 0 40px rgba(59,130,246,.8);animation:popin .4s var(--back) var(--d) both}
.win{width:880px;border-radius:34px;overflow:hidden;text-align:right;
  background:linear-gradient(160deg,rgba(25,40,64,.95),rgba(10,15,22,.97));border:2px solid rgba(96,165,250,.55);
  box-shadow:0 0 60px rgba(59,130,246,.45),0 40px 80px rgba(0,0,0,.5);animation:glin .55s %EXPO% var(--d) both}
.whead{display:flex;align-items:center;gap:20px;padding:22px 30px;border-bottom:2px solid rgba(96,165,250,.25);font-size:48px}
.whead .orb{width:70px;height:70px} .whead .orb .icon,body.v .whead .orb .icon{width:40px;height:40px}
.dots{display:flex;gap:12px;margin-inline-start:auto;direction:ltr}.dots i{width:18px;height:18px;border-radius:50%;background:rgba(191,219,254,.45)}
.wbody{display:flex;flex-direction:column;gap:26px;padding:34px 30px 40px}
.bub{max-width:700px;padding:22px 30px;border-radius:28px;font-size:46px;line-height:1.35;animation:glin .4s %EXPO% var(--d) both}
.bub.me{align-self:flex-start;background:var(--violet);border-bottom-right-radius:8px;min-height:62px}
.bub.ai{align-self:flex-end;display:flex;gap:20px;align-items:flex-start;background:rgba(255,255,255,.07);border-bottom-left-radius:8px;width:620px}
.bub.ai .orb{width:62px;height:62px} .bub.ai .orb .icon,body.v .bub.ai .orb .icon{width:36px;height:36px}
.lines{flex:1;display:flex;flex-direction:column;gap:18px;padding-top:6px}
.lines i{display:block;height:20px;border-radius:10px;background:linear-gradient(to left,rgba(191,219,254,.85),rgba(59,130,246,.5));
  width:var(--w);transform-origin:right;animation:grow .5s %INOUT% var(--d) both}
.caret{display:inline-block;width:4px;height:48px;background:#fff;margin-inline-start:6px;vertical-align:middle;animation:blink .8s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.days{display:flex;gap:18px;direction:rtl;margin-top:40px}
.day{position:relative;width:104px;height:120px;border-radius:24px;display:grid;place-items:center;font-size:54px;
  border:2px solid rgba(96,165,250,.5);background:rgba(255,255,255,.04);animation:popin .36s var(--back) var(--d) both}
.day.done{background:linear-gradient(160deg,#3B82F6,#2152C7);border-color:#BFDBFE;box-shadow:0 0 30px rgba(59,130,246,.7)}
.day.now{box-shadow:0 0 0 4px #fff,0 0 40px rgba(59,130,246,.9)}
.spills{display:flex;gap:22px;flex-wrap:wrap;justify-content:center}
body.v .spills{max-width:960px}  /* short-012: three pills ran to 20 px of a 1080 frame's edges; now they wrap */
.cnum{display:flex;flex-direction:column;align-items:center;gap:18px;margin-bottom:-6px}
.dia3{width:104px;height:104px;border-radius:22px;background:linear-gradient(160deg,#60A5FA,#2152C7);display:grid;place-items:center;
  box-shadow:0 0 50px rgba(59,130,246,.75);transform:rotate(45deg);animation:spin .5s var(--back) var(--d) both}
.dia3 b{transform:rotate(-45deg);font-size:64px;font-weight:normal;color:#fff;text-shadow:none}
.crule{width:260px;height:6px;overflow:visible;stroke:var(--violet);stroke-width:6;stroke-linecap:round}
/* scene kind site (short-012): a web page's screen recording playing in a phone */
.phone{position:absolute;left:50%;top:190px;width:518px;height:896px;margin-left:-259px;border-radius:66px;padding:16px;
  background:linear-gradient(160deg,#1C293F,#0B0F19 60%);border:3px solid rgba(96,165,250,.75);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.18),0 0 90px rgba(59,130,246,.6),0 50px 90px rgba(0,0,0,.6);animation:phin .6s %EXPO% .12s both}
@keyframes phin{0%{opacity:0;transform:translateY(140px) rotate(-5deg) scale(.88)}40%{opacity:1}100%{opacity:1;transform:none}}
.phone .scr{position:relative;width:100%;height:100%;border-radius:52px;overflow:hidden;background:#0B0F19}
.phone .scr img{width:100%;height:100%;object-fit:cover;display:block}
.phone .scr::after{content:"";position:absolute;inset:0;background:linear-gradient(155deg,rgba(255,255,255,.10),rgba(255,255,255,0) 38%)}
.sitelab{position:absolute;left:0;right:0;top:118px;display:flex;justify-content:center;z-index:2}
.sitelab>span{padding:10px 40px;border-radius:40px;font-size:64px;background:rgba(11,15,25,.88);border:2px solid rgba(96,165,250,.7);
  box-shadow:0 0 40px rgba(59,130,246,.55);animation:popin .4s var(--back) var(--d) both}
/* scene kind comments (short-08): the viewers' comments flooding a glass comment sheet, the hook */
.scene.nowin{animation:wipout %WHIP%s %INOUT% var(--wo) forwards}
.cpan{position:absolute;left:60px;right:60px;top:170px;height:930px;border-radius:44px;overflow:hidden;direction:rtl;text-align:right;
  background:linear-gradient(160deg,rgba(25,40,64,.94),rgba(10,15,22,.97));border:2px solid rgba(96,165,250,.55);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.14),0 0 70px rgba(59,130,246,.45),0 40px 80px rgba(0,0,0,.5);
  animation:cpin .3s %EXPO% 0s both}
@keyframes cpin{from{transform:scale(.96)}to{transform:none}}
.chd{display:flex;align-items:center;gap:20px;padding:24px 34px;font-size:50px;border-bottom:2px solid rgba(96,165,250,.25)}
.chd .orb{width:72px;height:72px} .chd .orb .icon,body.v .chd .orb .icon{width:42px;height:42px}
.clist{position:absolute;left:0;right:0;top:122px;bottom:0;display:flex;flex-direction:column;justify-content:flex-end;
  padding:0 30px 6px;overflow:hidden;-webkit-mask-image:linear-gradient(transparent,#000 110px);mask-image:linear-gradient(transparent,#000 110px)}
.cmw{display:grid;grid-template-rows:0fr;animation:cmgrow .42s %EXPO% var(--d) forwards}
@keyframes cmgrow{to{grid-template-rows:1fr}}
.cmi{min-height:0}
.cm{display:flex;align-items:flex-start;gap:18px;padding:26px 0 4px;animation:cmpop .42s var(--back) var(--d) both}
@keyframes cmpop{0%{opacity:0;transform:translateY(60px) scale(.82)}40%{opacity:1}100%{opacity:1;transform:none}}
.cav{width:90px;height:90px;flex:none;border-radius:50%;display:grid;place-items:center;background:var(--av);
  box-shadow:0 0 22px rgba(59,130,246,.55),inset 0 2px 0 rgba(255,255,255,.25)}
.cav svg{width:46px;height:46px;fill:#fff}
.cbody{display:flex;flex-direction:column;gap:8px;max-width:760px}
.cbub{position:relative;padding:16px 28px 18px;border-radius:30px;background:rgba(255,255,255,.08);border:2px solid rgba(96,165,250,0);
  animation:cmhot .25s ease-out var(--d) both,cmcold .4s ease-out var(--n) forwards}
@keyframes cmhot{to{border-color:rgba(96,165,250,.9);background:rgba(59,130,246,.24);box-shadow:0 0 34px rgba(59,130,246,.55)}}
@keyframes cmcold{to{border-color:rgba(96,165,250,0);background:rgba(255,255,255,.08);box-shadow:none}}
.cname{display:block;height:24px;width:var(--nw);border-radius:12px;background:rgba(191,219,254,.6);filter:blur(6px);margin:6px 0 10px}
.ctxt{font-size:54px;line-height:1.3}
.cment{display:inline-block;vertical-align:middle;width:230px;height:40px;border-radius:12px;background:rgba(96,165,250,.95);filter:blur(7px)}
.cact{display:flex;gap:34px;padding-inline-start:26px;font-size:28px;color:var(--lav)}
.creact{position:absolute;left:-14px;bottom:-18px;width:48px;height:48px;border-radius:50%;display:grid;place-items:center;
  background:linear-gradient(160deg,#60A5FA,#2152C7);box-shadow:0 0 0 4px #101C2C,0 0 20px rgba(59,130,246,.8);
  animation:popin .34s var(--back) var(--r) both}
.creact svg{width:28px;height:28px;fill:#fff}
.fheart{position:absolute;right:var(--x);bottom:170px;width:var(--s);height:var(--s);opacity:0;
  animation:fh 1.9s cubic-bezier(.3,.6,.4,1) var(--d) both}
.fheart svg{width:100%;height:100%;fill:var(--c);filter:drop-shadow(0 0 12px rgba(59,130,246,.9))}
@keyframes fh{0%{opacity:0;transform:translate(0,0) scale(.4)}12%{opacity:1;transform:translate(0,-50px) scale(1)}
  55%{opacity:1;transform:translate(calc(var(--sw) * -1),-300px) scale(1)}100%{opacity:0;transform:translate(var(--sw),-540px) scale(.85)}}
/* long-02 round 2: drawn diagrams, versus, hand-drawn callouts, count-up stats */
.flowp,.vsp{position:relative;padding:26px 40px 30px;border-radius:34px;text-align:center;
  background:linear-gradient(150deg,rgba(25,42,65,.95),rgba(9,15,20,.96) 60%);border:2px solid rgba(96,165,250,.55);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.14),0 0 50px rgba(59,130,246,.4),0 26px 60px rgba(0,0,0,.5);
  animation:glin .5s %EXPO% 0s both;text-shadow:none}
.flab{display:flex;align-items:center;justify-content:center;gap:16px;font-size:44px;margin-bottom:18px}
.frow{display:flex;align-items:flex-start;gap:6px;direction:rtl}
.pos:has(.flowp),.pos:has(.vsp){max-width:none}  /* a 4-node diagram is wider than the 1200 px text block (long-02) */
.fnode{display:flex;flex-direction:column;align-items:center;gap:12px;width:210px;animation:popin .42s var(--back) var(--d) both}
.fnode .orb{width:118px;height:118px} .fnode .orb .icon{width:66px;height:66px}
.fnode.hot .orb{box-shadow:0 0 0 5px rgba(191,219,254,.55),0 0 46px rgba(59,130,246,.95)}
.ftxt{font-size:40px;line-height:1.2} .fsub{font-size:30px;color:var(--lav);margin-top:-6px}
.farr{width:96px;height:30px;margin-top:44px;overflow:visible;fill:none;stroke:#BFDBFE;stroke-width:4;stroke-linecap:round;
  stroke-linejoin:round;filter:drop-shadow(0 0 8px rgba(59,130,246,.9))}
.vsp{display:flex;gap:30px;direction:rtl;padding:26px 34px 30px}
.vcol{width:470px;display:flex;flex-direction:column;gap:16px;text-align:right}
.vhead{display:flex;align-items:center;gap:18px;font-size:50px;padding-bottom:12px;border-bottom:2px solid rgba(96,165,250,.35);
  animation:popin .4s var(--back) var(--d) both}
.vhead .orb{width:78px;height:78px} .vhead .orb .icon{width:44px;height:44px}
.vrow{display:flex;align-items:center;gap:16px;font-size:38px;line-height:1.25;animation:slide .34s var(--back) var(--d) both}
.vmk{width:50px;height:50px;flex:none;border-radius:50%;display:grid;place-items:center}
.vmk.vyes{background:rgba(34,197,94,.16);box-shadow:inset 0 0 0 3px #22C55E} .vmk.vnon{background:rgba(255,255,255,.08);box-shadow:inset 0 0 0 3px #fff}  /* not .ok: the checklist badge owns it */
.vmk svg{width:30px;height:30px;fill:none;stroke-width:3.4;stroke-linecap:round;stroke-linejoin:round}
.vmk.vyes svg{stroke:#22C55E} .vmk.vnon svg{stroke:#fff}
.vmid{width:4px;align-self:stretch;border-radius:2px;background:linear-gradient(rgba(96,165,250,0),#3B82F6,rgba(96,165,250,0));
  position:relative;animation:fade .4s ease-out .2s both}
.vmid i{position:absolute;left:50%;top:50%;width:26px;height:26px;margin:-13px;background:#3B82F6;transform:rotate(45deg);border-radius:5px;
  box-shadow:0 0 22px rgba(59,130,246,.9)}
.callw{position:absolute;inset:0;pointer-events:none}
.callw svg{position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible}
.loop{fill:none;stroke-width:8;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;
  animation:draw .55s var(--inout) var(--d) both}
.loop.v{stroke:#60A5FA;filter:drop-shadow(0 0 10px rgba(59,130,246,.95)) drop-shadow(0 2px 3px rgba(0,0,0,.6))}
.loop.g{stroke:#22C55E;filter:drop-shadow(0 0 10px rgba(34,197,94,.8)) drop-shadow(0 2px 3px rgba(0,0,0,.6))}
.ctag{position:absolute;padding:8px 26px;border-radius:24px;font-size:40px;white-space:nowrap;background:#3B82F6;color:#fff;
  box-shadow:0 0 30px rgba(59,130,246,.8),0 10px 24px rgba(0,0,0,.45);text-shadow:none;animation:popin .32s var(--back) var(--d) both}
.ctag.g{background:#1A894B;box-shadow:0 0 30px rgba(34,197,94,.6),0 10px 24px rgba(0,0,0,.45)}
.stnum{font-size:120px;line-height:1;color:var(--money);direction:ltr;font-variant-numeric:tabular-nums;
  text-shadow:0 0 40px rgba(34,197,94,.45)}
.stnum.v{color:#BFDBFE;text-shadow:0 0 40px rgba(59,130,246,.6)}
/* subscribe (long-02): character + channel card + cursor click + bell */
.subw{position:absolute;bottom:0;width:1300px;height:560px;direction:ltr}
.subw.sl{left:40px} .subw.sr{right:40px}  /* not .left/.right: those are anchors */
.char{position:absolute;bottom:-14px;height:500px;transform-origin:50% 100%;animation:charup .62s var(--back) .12s both;
  filter:drop-shadow(0 18px 30px rgba(0,0,0,.5)) drop-shadow(0 0 40px rgba(59,130,246,.35))}
.subw.sl .char{left:0} .subw.sr .char{right:0}
@keyframes charup{0%{opacity:0;transform:translateY(70%) scaleX(var(--fx)) scaleY(.9)}35%{opacity:1}
  100%{opacity:1;transform:translateY(0) scaleX(var(--fx))}}
.scard{position:absolute;bottom:80px;width:940px;height:156px;border-radius:40px;direction:rtl;
  background:linear-gradient(140deg,#203553,#0A0F16 62%);border:2px solid rgba(96,165,250,.6);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.16),0 0 50px rgba(59,130,246,.45),0 26px 60px rgba(0,0,0,.5);
  animation:glin .5s %EXPO% 0s both}
.subw.sl .scard{left:330px} .subw.sr .scard{right:330px}
.avatar{position:absolute;right:22px;top:22px;width:112px;height:112px;border-radius:50%;background-color:#132549;
  background-repeat:no-repeat;box-shadow:0 0 0 4px #3B82F6,0 0 24px rgba(59,130,246,.8)}
.stext{position:absolute;right:156px;top:24px;width:440px;text-align:right}
.sname{font-size:46px;line-height:1.2;white-space:nowrap} .sline{font-size:30px;color:var(--lav);line-height:1.3;white-space:nowrap}
.sbtn{position:absolute;left:116px;top:36px;width:210px;height:84px;border-radius:42px;background:var(--violet);
  box-shadow:0 0 30px rgba(59,130,246,.8);display:grid;place-items:center;font-size:44px;
  animation:press .22s ease-out var(--cp) both,btnoff .25s ease-out var(--c) forwards}
@keyframes press{0%{transform:scale(1)}45%{transform:scale(.88)}100%{transform:scale(1)}}
@keyframes btnoff{to{background:rgba(255,255,255,.12);box-shadow:inset 0 0 0 2px #BFDBFE,0 0 0 rgba(0,0,0,0)}}
.sbtn span{grid-area:1/1;display:flex;align-items:center;gap:10px}
.b1{animation:bout .14s ease-in var(--c) forwards} @keyframes bout{to{opacity:0;transform:scale(.7)}}
.b2{opacity:0;animation:popin .32s var(--back) var(--c) forwards}
.b2 svg{width:38px;height:38px;fill:none;stroke:#BFDBFE;stroke-width:3.2;stroke-linecap:round;stroke-linejoin:round}
.bell{position:absolute;left:24px;top:42px;width:72px;height:72px;overflow:visible;transform-origin:50% 8%;
  animation:ring .95s ease-out var(--c2) forwards}
.bell path{fill:rgba(255,255,255,0);stroke:#fff;stroke-width:1.7;stroke-linejoin:round;stroke-linecap:round;
  animation:bfill .2s ease-out var(--c2) forwards}
@keyframes bfill{to{fill:#fff}}
@keyframes ring{0%{transform:rotate(0)}12%{transform:rotate(20deg)}26%{transform:rotate(-17deg)}40%{transform:rotate(12deg)}
  55%{transform:rotate(-8deg)}70%{transform:rotate(4deg)}100%{transform:rotate(0)}}
.rip{position:absolute;width:90px;height:90px;border-radius:50%;border:4px solid #BFDBFE;opacity:0;
  animation:rip .55s ease-out var(--rt) forwards}
@keyframes rip{0%{opacity:.9;transform:translate(-50%,-50%) scale(.2)}100%{opacity:0;transform:translate(-50%,-50%) scale(2.4)}}
.spk{position:absolute;left:60px;top:78px;width:12px;height:12px;margin:-6px;border-radius:50%;opacity:0;
  animation:spk .6s ease-out var(--c2) forwards}
@keyframes spk{0%{opacity:1;transform:rotate(var(--a)) translateX(12px) scale(1)}100%{opacity:0;transform:rotate(var(--a)) translateX(66px) scale(.3)}}
.curs{position:absolute;left:0;top:0;width:52px;height:52px;opacity:0;transform-origin:0 0;
  filter:drop-shadow(0 4px 8px rgba(0,0,0,.6))}
/* motion timing: line mask, follow-through */
.lm{display:inline-block;overflow:hidden;vertical-align:bottom;padding:.12em .3em .2em;margin:-.12em -.3em -.2em}
.lmi{display:inline-block;animation:lmask .62s %EXPO% var(--d) both}
@keyframes lmask{from{transform:translateY(110%)}}
.glass .orb{animation:ftorb .62s %EXPO% .06s both}
@keyframes ftorb{from{transform:translateY(30px) scale(.86)}}
.glass .gsub{animation:ftsub .55s %EXPO% .14s both}
@keyframes ftsub{from{opacity:0;transform:translateY(20px)}}
"""

SEEK_JS = "t => { for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000; } if (window.tick) window.tick(t); }"
# Text that CSS can't animate: counters (.cnt) and typing (.type), set on every seek
TICK_JS = """<script>window.tick = t => {
 for (const e of document.querySelectorAll('.cnt')) { const a = +e.dataset.t0, b = +e.dataset.t1;
   const u = Math.min(1, Math.max(0, (t - a) / Math.max(1e-3, b - a))), k = 1 - Math.pow(1 - u, 3);
   e.textContent = Math.round(+e.dataset.from + (+e.dataset.to - +e.dataset.from) * k).toLocaleString('en-US'); }
 for (const e of document.querySelectorAll('.type')) {
   const n = Math.max(0, Math.floor((t - +e.dataset.t0) * +e.dataset.cps));
   e.textContent = [...e.dataset.text].slice(0, n).join(''); }
 for (const e of document.querySelectorAll('[data-kf]')) { const k = JSON.parse(e.dataset.kf); let i = 0;
   while (i < k.length - 1 && t >= k[i + 1][0]) i++;
   const a = k[i], b = k[Math.min(i + 1, k.length - 1)];
   let u = t <= a[0] ? 0 : (b[0] > a[0] ? Math.min(1, (t - a[0]) / (b[0] - a[0])) : 1);
   u = u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
   const v = j => a[j] + (b[j] - a[j]) * u;
   e.style.transform = `translate(${v(1)}px,${v(2)}px) scale(${v(3)})`; e.style.opacity = v(4); } };</script>"""
SITE_JS = """u => new Promise(done => { const e = document.querySelector('.siteimg'); e.onload = () => e.decode().then(() =>
  requestAnimationFrame(() => requestAnimationFrame(done))); e.src = u; })"""
PRISM_JS = """u => new Promise(done => { const im = new Image(); im.onload = () => im.decode().then(() => {
  for (const e of document.querySelectorAll('.prism'))
    e.style.backgroundImage = `linear-gradient(rgba(11,15,25,%WASH%),rgba(11,15,25,%WASH%)), url(${u})`;
  requestAnimationFrame(() => requestAnimationFrame(done)); }); im.src = u; })""".replace("%WASH%", str(WASH))


def asset(p):
    """A file the page loads: a file:// URL for Edge, a copy beside the page for HyperFrames (it serves the page over http)."""
    if ASSET_DIR is None:
        return p.as_uri()
    shutil.copy2(p, ASSET_DIR / p.name)
    return p.name


def markup(s):
    s = html.escape(s)
    return re.sub(r"\[(y|g)\](.*?)\[/\1\]", r'<span class="\1">\2</span>', s)


def words(s):
    """'x [y]a b[/y]' -> words, each a list of (text, cls) runs. Markup may split a word (و[y]60[/y])."""
    out, cur, cls, i = [], [], "", 0
    while i < len(s):
        m = re.match(r"\[(/?)(y|g)\]", s[i:])
        if m:
            cls = "" if m.group(1) else m.group(2)
            i += m.end()
            continue
        ch = s[i]
        i += 1
        if ch.isspace():
            if cur:
                out.append(cur)
                cur = []
        elif cur and cur[-1][1] == cls:
            cur[-1] = (cur[-1][0] + ch, cls)
        else:
            cur.append((ch, cls))
    if cur:
        out.append(cur)
    return out


def word_spans(s, t0, times=None, mark=False):
    """One popping span per word. Word i pops at times[i] if given, else t0 + i * STAGGER_S."""
    spans, last = [], t0
    for i, w in enumerate(words(s)):
        t = max(t0, times[i]) if times and i < len(times) else (last + STAGGER_S if i else t0)
        last = t
        inner = "".join(f'<span class="{c}">{html.escape(x)}</span>' if c else html.escape(x) for x, c in w)
        hot = next((c for _, c in w if c), "")
        ul = f'<i class="ul {hot}" style="--d:{t + POP_S * 0.6:.3f}s"></i>' if mark and hot else ""
        spans.append(f'<span class="w" style="--d:{t:.3f}s">{inner}{ul}</span>')
    return " ".join(spans)


def rel(g, key):
    return [round(max(0.0, t - g["start"]), 3) for t in g[key]] if g.get(key) else None


def led(times, texts):
    """Structure lands LEAD_S before its word; an item whose text holds a number lands on it."""
    if not times:
        return times
    return [t if re.search(r"[0-9٠-٩]", str(x)) else round(max(0.0, t - LEAD_S), 3) for t, x in zip(times, texts)]


def mask_line(s, t):
    """A calm title register: the line rises through a mask (expo out), instead of word pops."""
    return f'<span class="lm"><span class="lmi" style="--d:{t:.3f}s">{markup(s)}</span></span>'


def frame(g, dur, inner, scrim=False):
    s = '<i class="scrim"></i>' if scrim else ""
    return (f'<div class="pos {g.get("anchor", "low-left")}"><div class="ex" style="--xd:{max(0.0, dur - OUT_S):.3f}s">'
            f'{s}<div class="col">{inner}</div></div></div>')


def icon_svg(name, d):
    shapes = "".join(f'<g class="dr{" acc" if acc else ""}" style="--d:{d + (0.18 if acc else 0):.2f}s">{e}</g>'
                     for e, acc in ICONS[name])
    return f'<svg class="icon" viewBox="0 0 24 24">{shapes}</svg>'


def spoken_words(g, job):
    """Kept words as (text, start, end) on the graphic's clock. text_from windows swap in another transcript."""
    words = json.loads((job / "transcript" / "words.json").read_text(encoding="utf-8-sig"))["words"]
    segs = json.loads((job / "transcript" / "cuts.json").read_text(encoding="utf-8-sig"))["segments"]
    windows = g.get("text_from", [])
    inside = lambda t: any(w["raw_from"] <= t < w["raw_to"] for w in windows)  # noqa: E731
    raw = [(w["word"], w["start"], w["end"]) for w in words if not inside(w["start"])]
    for w in windows:
        alt = [x for s in json.loads((job / w["file"]).read_text(encoding="utf-8-sig"))["segments"] for x in s.get("words", [])]
        last = 0.0
        for x in alt:  # digits come back without times: borrow the previous word's end
            x.setdefault("start", last)
            x.setdefault("end", x["start"] + 0.3)
            last = x["end"]
        raw += [(x["word"].strip(), x["start"], x["end"]) for x in alt if w["raw_from"] <= x["start"] < w["raw_to"]]

    def cut_time(t):
        acc = 0.0
        for k, s in enumerate(segs):
            if s["in"] <= t < s["out"]:
                return acc + t - s["in"], k
            acc += s["out"] - s["in"]
        return None, None

    out = []  # (text, start, end, segment, ends a sentence)
    for text, s, e in sorted(raw, key=lambda x: x[1]):
        if not text.strip(" .،"):  # a word blanked for the captions (a reel's spelling fixes, long-03): heard, not shown
            continue
        cs, seg = cut_time(s)
        if cs is not None and cut_time(s + min(0.1, (e - s) / 2))[1] == seg:  # a sliver at a cut edge isn't heard
            stop = text.endswith((".", "؟", "?", "!", "،"))
            out.append((text.strip(" .،"), round(cs - g["start"], 3), round(cs + max(0.1, e - s) - g["start"], 3), seg, stop))
    return out


def captions_body(g, job, dur):
    """Pages of up to CAP_WORDS words; a new page after a pause, a jump cut or a sentence end, or before a word
    that starts a sentence. A spoken "ال"/"وال" joins the next word, and "join_after" words (e.g. "ديجيتال") join the next one,
    so a term stays one caption word. The spoken word turns violet."""
    join = set(g.get("join_after", []))
    merged = []
    for w in spoken_words(g, job):
        prev = merged[-1] if merged else None
        if prev and w[3] == prev[3] and prev[0] in ("ال", "وال"):
            merged[-1] = (prev[0] + w[0], prev[1], w[2], w[3], w[4])
        elif prev and w[3] == prev[3] and prev[0].split()[-1] in join:
            merged[-1] = (f"{prev[0]} {w[0]}", prev[1], w[2], w[3], w[4])
        else:
            merged.append(w)
    pages, cur = [], []
    for w in merged:
        if cur and (len(cur) == CAP_WORDS or w[1] - cur[-1][2] > CAP_GAP_S or w[3] != cur[-1][3] or cur[-1][4]
                    or w[0] in CAP_STARTERS | set(g.get("break_before", []))):
            pages.append(cur)
            cur = []
        cur.append(w)
    if cur:
        pages.append(cur)
    html_pages = []
    for k, p in enumerate(pages):
        d = max(0.0, p[0][1] - 0.06)
        nxt = pages[k + 1][0][1] - 0.06 if k + 1 < len(pages) else dur
        e = min(nxt, p[-1][2] + 0.6, dur)
        spans = []
        for i, (text, s, *_) in enumerate(p):
            we = p[i + 1][1] - 0.03 if i + 1 < len(p) else e
            spans.append(f'<span class="cw" style="--ws:{max(d, s - 0.03):.3f}s;--we:{we:.3f}s">{html.escape(text)}</span>')
        y = next((w["y"] for w in g.get("y_spans", []) if w["from"] - g["start"] <= d < w["to"] - g["start"]), None)
        top = f";top:{round(y * CANVAS_H)}px" if y is not None else ""
        html_pages.append(f'<div class="cap" style="--d:{d:.3f}s;--e:{e:.3f}s{top}">{" ".join(spans)}</div>')
    return "".join(html_pages), len(pages)


def body(g, dur):
    m = g["move"]
    if m == "kinetic-title":
        lead = f'<div class="lead">{word_spans(g["lead"], 0.0)}</div>' if g.get("lead") else ""
        t0 = LEAD_GAP_S if lead else 0.0
        return frame(g, dur, f'{lead}<div class="main">{word_spans(g["text"], t0, rel(g, "words"), g.get("mark"))}</div>', True)
    if m == "side-note":
        text = word_spans(g["text"], NOTE_TEXT_S, rel(g, "words"), g.get("mark", True))
        return frame(g, dur, f'{icon_svg(g.get("icon", "spark"), 0.0)}<div class="text">{text}</div>', True)
    if m == "checklist":
        times = led(rel(g, "items"), g["items_text"]) or [round(i * 0.5, 3) for i in range(len(g["items_text"]))]
        parts = []
        if g.get("label"):
            parts.append(f'<div class="lab"><svg class="rule" viewBox="0 0 110 4"><line class="dr" style="--d:.1s" x1="110" y1="2" '
                         f'x2="0" y2="2" pathLength="1"/></svg><span class="w" style="--d:0s">{html.escape(g["label"])}</span></div>')
        for i, (txt, t) in enumerate(zip(g["items_text"], times)):
            n = times[i + 1] if i + 1 < len(times) else 999
            parts.append(f'<div class="item" style="--d:{t:.3f}s;--n:{n:.3f}s;--tn:{n + 0.08:.3f}s"><i class="hl"></i>'
                         f'<span class="badge"><span class="dia"><b>{i + 1}</b></span><span class="ok"><svg viewBox="0 0 24 24">'
                         f'<path class="dr tick" d="M6 12.5l4 4L18 8" pathLength="1"/></svg></span></span>'
                         f'<span class="itxt">{markup(txt)}</span></div>')
        return frame(g, dur, "".join(parts), True)
    if m == "sticker":
        left = g.get("anchor", "left").endswith("left")
        tilt = g.get("tilt", -4 if left else 4)
        sub = f'<div class="ssub">{markup(g["sub"])}</div>' if g.get("sub") else ""
        return frame(g, dur, f'<div class="stk prism" style="--tilt:{tilt}deg;--d:0s"><div class="stxt">{markup(g["text"])}</div>'
                             f'{sub}<span class="pin {"r" if left else "l"}">+</span></div>')
    if m == "chapter":
        return frame(g, dur, f'<div class="dia2"><b>{html.escape(str(g.get("number", 1)))}</b></div>'
                             f'<svg class="rule2" viewBox="0 0 150 4"><line class="dr" style="--d:.18s" x1="150" y1="2" x2="0" y2="2" '
                             f'pathLength="1"/></svg><div class="ctitle">{word_spans(g["text"], CHAPTER_TEXT_S, rel(g, "words"))}</div>', True)
    if m == "glass-card":
        sub = ('<div class="gsub">' + "<br>".join(markup(x) for x in g["sub"].split(chr(10))) + '</div>') if g.get("sub") else ""  # a newline in sub = a second line (a client's workplace video, 2026-12-05)
        txt = word_spans(g["text"], 0.16, rel(g, "words"))
        card = (f'<div class="drift" style="--dur:{dur:.3f}s"><div class="glass" style="--d:0s"><span class="orb">'
                f'{icon_svg(g.get("icon", "spark"), 0.12)}</span><div><div class="gtxt">{txt}</div>{sub}</div></div></div>')
        return frame(g, dur, card)
    if m == "cascade":
        times = led(rel(g, "items"), g["items_text"]) or [round(i * 0.4, 3) for i in range(len(g["items_text"]))]
        icons = g.get("icons", ["check"] * len(times))
        lab = ""
        if g.get("label"):
            lab = (f'<div class="caslab"><svg class="rule" viewBox="0 0 110 4"><line class="dr" style="--d:.1s" x1="110" y1="2" x2="0" '
                   f'y2="2" pathLength="1"/></svg><span class="w" style="--d:0s">{markup(g["label"])}</span></div>')
        pills = []
        for i, (txt, t) in enumerate(zip(g["items_text"], times)):
            n = times[i + 1] if i + 1 < len(times) else 999
            side = "r" if i % 2 == 0 else "l"  # RTL grid: even items sit on the right column
            pills.append(f'<div class="pill {side}" style="--d:{t:.3f}s;--n:{n:.3f}s"><span class="orb">'
                         f'{icon_svg(icons[i], t + 0.1)}</span><span>{markup(txt)}</span></div>')
        return frame(g, dur, f'{lab}<div class="drift" style="--dur:{dur:.3f}s"><div class="cas">{"".join(pills)}</div></div>')
    if m == "scene":
        return scene_body(g, dur)
    if m == "subscribe":
        return subscribe_body(g, dur)
    if m == "flow":
        return flow_body(g, dur)
    if m == "versus":
        return versus_body(g, dur)
    if m == "callout":
        return callout_body(g, dur)
    if m == "stat":
        return stat_body(g, dur)
    sys.exit(f"kinetic.py can't draw move '{m}'")


def flow_body(g, dur):
    """Nodes right to left; the arrow into node i draws in the 0.35 s before it pops; the newest node glows."""
    nodes = g["nodes"]
    times = led(rel(g, "items"), [n["text"] for n in nodes]) or [0.3 + 0.7 * i for i in range(len(nodes))]
    parts = []
    for i, (n, t) in enumerate(zip(nodes, times)):
        if i:
            parts.append(f'<svg class="farr" viewBox="0 0 96 30"><g class="dr" style="--d:{max(0.0, t - 0.35):.3f}s">'
                         f'<path d="M92 15H8M22 4 8 15l14 11" pathLength="1"/></g></svg>')
        sub = f'<div class="fsub">{markup(n["sub"])}</div>' if n.get("sub") else ""
        parts.append(f'<div class="fnode" style="--d:{t:.3f}s"><span class="orb">{icon_svg(n.get("icon", "spark"), t + 0.1)}</span>'
                     f'<div class="ftxt">{markup(n["text"])}</div>{sub}</div>')
    lab = (f'<div class="flab"><svg class="rule" viewBox="0 0 110 4"><line class="dr" style="--d:.15s" x1="110" y1="2" x2="0" y2="2" '
           f'pathLength="1"/></svg><span class="w" style="--d:.05s">{markup(g["label"])}</span></div>') if g.get("label") else ""
    return frame(g, dur, f'<div class="drift" style="--dur:{dur:.3f}s"><div class="flowp">{lab}<div class="frow">{"".join(parts)}'
                         f'</div></div></div>')


TICK = '<svg viewBox="0 0 24 24"><path class="dr" style="--d:{d}s" d="M5.5 12.5l4 4L18.5 7.5" pathLength="1"/></svg>'
CROSS = '<svg viewBox="0 0 24 24"><path class="dr" style="--d:{d}s" d="M7 7l10 10M17 7 7 17" pathLength="1"/></svg>'


def versus_body(g, dur):
    times = led(rel(g, "items"), [r["text"] for r in g["rows"]]) or [0.6 + 0.6 * i for i in range(len(g["rows"]))]
    cols = []
    for c, col in enumerate(g["cols"]):
        rows = "".join(
            f'<div class="vrow" style="--d:{t:.3f}s"><span class="vmk {"vyes" if r.get("ok") else "vnon"}">'
            f'{(TICK if r.get("ok") else CROSS).format(d=f"{t + 0.12:.3f}")}</span><span>{markup(r["text"])}</span></div>'
            for r, t in zip(g["rows"], times) if r["col"] == c)
        cols.append(f'<div class="vcol"><div class="vhead" style="--d:{0.1 + 0.15 * c:.2f}s"><span class="orb">'
                    f'{icon_svg(col.get("icon", "spark"), 0.2 + 0.15 * c)}</span><span>{markup(col["title"])}</span></div>{rows}</div>')
    return frame(g, dur, f'<div class="drift" style="--dur:{dur:.3f}s"><div class="vsp">{cols[0]}<div class="vmid"><i></i></div>'
                         f'{cols[1]}</div></div>')


def callout_body(g, dur):
    """A marker loop that overshoots its start a little, like a hand, around box; the tag sits above it (or below if no room)."""
    import math
    x, y, w, h = g["box"]
    pad = g.get("pad", 22)
    cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2 + pad, h / 2 + pad
    pts = []
    for k in range(0, 61):
        a = math.radians(-160 + k * 6.6)               # ~396 degrees: the end runs past the start
        wob = 1 + 0.035 * math.sin(k * 0.9) + (0.05 * k / 60)
        pts.append(f"{cx + rx * wob * math.cos(a):.1f},{cy + ry * wob * math.sin(a):.1f}")
    path = "M" + " L".join(pts)
    col = "g" if g.get("color") == "green" else "v"
    tag = ""
    if g.get("label"):
        ty = y - pad - 74 if y - pad - 74 > 20 else y + h + pad + 18
        tag = (f'<div class="ctag {col}" style="--d:0.45s;left:{cx:.0f}px;top:{ty:.0f}px;transform:translateX(-50%)">'
               f'{markup(g["label"])}</div>')
    loop = (f'<svg viewBox="0 0 {CANVAS_W} {CANVAS_H}"><path class="loop {col}" style="--d:0.05s" d="{path}" pathLength="1"/>'
            f'</svg>{tag}')
    if g.get("kf"):  # workflows/callouts.py: the loop follows its target as the phone and the camera layer move it
        loop = (f"<div class=\"callw\" data-kf='{json.dumps(g['kf'])}' style=\"transform-origin:{cx:.0f}px {cy:.0f}px\">"
                f"{loop}</div>")
    return f'<div class="ex callw" style="--xd:{max(0.0, dur - OUT_S):.3f}s;position:absolute">{loop}</div>'


def stat_body(g, dur):
    c = g["value"]
    t1 = (rel(g, "reach") or [0.9])[0]
    num = (f'<div class="stnum {"v" if g.get("violet") else ""}"><span class="cnt" data-from="{c.get("from", 0)}" data-to="{c["to"]}" '
           f'data-t0="0.15" data-t1="{max(0.35, t1):.3f}">{c.get("from", 0)}</span></div>')
    sub = f'<div class="gsub">{markup(g["sub"])}</div>' if g.get("sub") else ""
    card = (f'<div class="drift" style="--dur:{dur:.3f}s"><div class="glass" style="--d:0s"><span class="orb">'
            f'{icon_svg(g.get("icon", "chart"), 0.12)}</span>{num}<div><div class="gtxt">{word_spans(g["text"], 0.2, rel(g, "words"))}</div>'
            f'{sub}</div></div></div>')
    return frame(g, dur, card)


BELL = ('<svg class="bell" viewBox="0 0 24 24"><path d="M12 3.2c-3.3 0-5.6 2.5-5.6 5.8v3.6L4.6 15.6c-.3.5 0 1.1.6 1.1h13.6'
        'c.6 0 .9-.6.6-1.1l-1.8-3V9c0-3.3-2.3-5.8-5.6-5.8z"/><path d="M9.8 18.6a2.3 2.3 0 0 0 4.4 0"/></svg>')
CURSOR = ('<svg viewBox="0 0 24 24" width="52" height="52"><path d="M3 2.5 3 19.5 7.6 15.3 10.4 21.6 13.3 20.3 10.6 14.2 '
          '16.8 14.2Z" fill="#fff" stroke="#0B0F19" stroke-width="1.4" stroke-linejoin="round"/></svg>')


def subscribe_body(g, dur):
    """The subscribe call: character + channel card, a cursor clicks the button, then the bell (card pixels)."""
    side = g.get("side", "left")
    pose = g.get("pose", "pointing")
    flip = g.get("flip", side == "left" and pose == "pointing")  # the pointing pose points left; turn it inward
    c1, c2 = g.get("clicks_s", SUB_CLICKS)
    bx, by, lx = 221, 78, 60   # button centre and bell centre in card pixels (left/top), see .sbtn and .bell
    kf = [[max(0.0, c1 - 1.0), 560, 300, 1, 0], [c1 - 0.9, 560, 300, 1, 1], [c1 - 0.1, bx, by, 1, 1], [c1, bx, by, .82, 1],
          [c1 + 0.14, bx, by, 1, 1], [c2 - 0.1, lx, by, 1, 1], [c2, lx, by, .82, 1], [c2 + 0.14, lx, by, 1, 1],
          [c2 + 0.65, lx, by, 1, 1], [c2 + 0.95, lx + 40, by + 70, 1, 0]]
    avatar = (f"background-image:url('{asset(CHAR / 'master.png')}');background-size:148px 183px;"
              "background-position:-12px -17px")
    sparks = "".join(f'<i class="spk" style="--a:{a}deg;background:{"#BFDBFE" if j % 2 else "#22C55E"}"></i>'
                     for j, a in enumerate(range(0, 360, 45)))
    tick = '<svg viewBox="0 0 24 24"><path d="M5.5 12.5l4 4L18.5 7.5"/></svg>'
    card = (f'<div class="scard" style="--c:{c1:.3f}s;--cp:{c1 - 0.05:.3f}s;--c2:{c2:.3f}s">'
            f'<div class="avatar" style="{avatar}"></div>'
            f'<div class="stext"><div class="sname">{markup(g.get("name", "اسم القناة"))}</div>'
            f'<div class="sline">{markup(g.get("line", ""))}</div></div>'
            f'<div class="sbtn"><span class="b1">{markup(g.get("button", "اشترك"))}</span>'
            f'<span class="b2">{tick}{markup(g.get("done", "مشترك"))}</span></div>'
            f'{BELL}{sparks}'
            f'<i class="rip" style="left:{bx}px;top:{by}px;--rt:{c1:.3f}s"></i>'
            f'<i class="rip" style="left:{lx}px;top:{by}px;--rt:{c2:.3f}s"></i>'
            f"<div class=\"curs\" data-kf='{json.dumps(kf)}'>{CURSOR}</div></div>")
    char = f'<img class="char" src="{asset(CHAR / (pose + ".png"))}" style="--fx:{-1 if flip else 1}">'
    return (f'<div class="ex subw {"sl" if side == "left" else "sr"}" style="--xd:{max(0.0, dur - OUT_S):.3f}s;position:absolute">'
            f'<div class="drift" style="--dur:{dur:.3f}s;position:absolute;inset:0">{char}{card}</div></div>')


def scene_body(g, dur):
    """A full-frame cutaway: ink, violet glow, grid and the prism clip behind a slow push-in. Content sits in
    y 250-1000, so the captions band (62% of the height) stays free. Whips in from the right, out to the left."""
    k = g.get("kind", "title")
    if k == "comments":
        return comments_scene(g, dur)
    if k == "site":
        lab = (f'<div class="sitelab"><span style="--d:{WHIP_S * 0.6 + 0.3:.3f}s">{markup(g["label"])}</span></div>'
               if g.get("label") else "")
        return (f'<div class="scene" style="--wo:{max(0.0, dur - WHIP_S):.3f}s"><div class="sstage" style="--dur:{dur:.3f}s">'
                f'<div class="sbg prism"></div><div class="sglow"></div><div class="sgrid"></div>'
                f'<div class="phone"><div class="scr"><img class="siteimg" alt=""></div></div>{lab}</div></div>')
    t_in = WHIP_S * 0.6  # content starts as the whip settles
    parts = []
    if k == "chapter":
        n = g.get("number", 1)
        lab = g.get("label", f"الجزء {n}")
        parts.append(f'<div class="cnum"><div class="dia3" style="--d:{t_in:.3f}s"><b>{html.escape(str(n))}</b></div></div>')
        parts.append(f'<div class="slab">{mask_line(lab, t_in + 0.2)}</div>')
    if g.get("text") and k == "chapter":
        parts.append(f'<div class="stitle">{mask_line(g["text"], max(t_in, (rel(g, "words") or [0])[0]))}</div>')
    elif g.get("text"):
        parts.append(f'<div class="stitle">{word_spans(g["text"], t_in, rel(g, "words"))}</div>')
    if k == "counter":
        t1 = (rel(g, "count") or [dur * 0.6])[0]
        frm, to = g["from_value"], g["to_value"]
        if g.get("label"):
            parts.append(f'<div class="slab"><span class="w" style="--d:{t_in:.3f}s">{markup(g["label"])}</span></div>')
        parts.append(f'<div class="snum"><span class="cnt" data-from="{frm}" data-to="{to}" data-t0="{t_in + 0.15:.3f}" '
                     f'data-t1="{t1:.3f}">{frm:,}</span></div>')
        if g.get("unit"):
            parts.append(f'<div class="sunit">{markup(g["unit"])}</div>')
        top = max(frm, to, 1)  # the bar runs between the two values: down for a spend (10,000 -> 8,800), up for a tally (0 -> 2,600)
        p0, p1 = round(100 * frm / top), round(100 * to / top)
        parts.append(f'<div class="bar"><i style="--d:{t_in + 0.15:.3f}s;--bd:{max(0.2, t1 - t_in - 0.15):.3f}s;--fr:{p0}%;--to:{p1}%"></i></div>')
        if g.get("chip"):
            parts.append(f'<span class="chip" style="--d:{t_in + 0.25:.3f}s">{html.escape(g["chip"])}</span>')
    elif k == "chat":
        t_me = t_in + 0.2
        typed = g.get("typed", "")
        cps = g.get("cps", 24)
        t_ai = t_me + 0.3 + len(typed) / cps + 0.2
        lines = "".join(f'<i style="--d:{t_ai + 0.25 + 0.18 * j:.3f}s;--w:{w}%"></i>' for j, w in enumerate((92, 78, 58)))
        parts.append(f'<div class="win" style="--d:{t_in:.3f}s"><div class="whead"><span class="orb">{icon_svg("spark", t_in + 0.1)}</span>'
                     f'<span>{markup(g.get("name", ""))}</span><span class="dots"><i></i><i></i><i></i></span></div>'
                     f'<div class="wbody"><div class="bub me" style="--d:{t_me:.3f}s"><span class="type" data-text="{html.escape(typed)}" '
                     f'data-t0="{t_me + 0.25:.3f}" data-cps="{cps}"></span><i class="caret"></i></div>'
                     f'<div class="bub ai" style="--d:{t_ai:.3f}s"><span class="orb">{icon_svg("spark", t_ai + 0.05)}</span>'
                     f'<div class="lines">{lines}</div></div></div></div>')
    elif k == "week":
        days, done, now = g.get("days", 7), g.get("done", 0), g.get("now", 0)
        tiles = []
        for i in range(days):
            cls = "done" if i < done else ""
            cls += " now" if i + 1 == now else ""
            tiles.append(f'<div class="day {cls}" style="--d:{t_in + 0.25 + 0.06 * i:.3f}s"><b>{i + 1}</b></div>')
        parts.append(f'<div class="days">{"".join(tiles)}</div>')
    if k == "chapter":
        parts.append(f'<svg class="crule" viewBox="0 0 260 6"><line class="dr" style="--d:{t_in + 0.35:.3f}s" x1="260" y1="3" x2="0" '
                     f'y2="3" pathLength="1"/></svg>')
    if g.get("items_text"):
        times = led(rel(g, "items"), g["items_text"]) or [t_in + 0.6 + 0.4 * i for i in range(len(g["items_text"]))]
        icons = g.get("icons", ["check"] * len(times))
        pills = "".join(f'<div class="pill {"r" if i % 2 == 0 else "l"}" style="--d:{t:.3f}s;--n:999s"><span class="orb">'
                        f'{icon_svg(icons[i], t + 0.1)}</span><span>{markup(txt)}</span></div>'
                        for i, (txt, t) in enumerate(zip(g["items_text"], times)))
        parts.append(f'<div class="spills">{pills}</div>')
    return (f'<div class="scene" style="--wo:{max(0.0, dur - WHIP_S):.3f}s"><div class="sstage" style="--dur:{dur:.3f}s">'
            f'<div class="sbg prism"></div><div class="sglow"></div><div class="sgrid"></div>'
            f'<div class="scol">{"".join(parts)}</div></div></div>')


PERSON = '<svg viewBox="0 0 24 24"><circle cx="12" cy="8.2" r="4.2"/><path d="M3.8 21c.6-4.6 4-7.2 8.2-7.2s7.6 2.6 8.2 7.2z"/></svg>'
HEART = ('<svg viewBox="0 0 24 24"><path d="M12 20.5s-8-4.9-8-10.6A4.6 4.6 0 0 1 12 7.2a4.6 4.6 0 0 1 8 2.7c0 5.7-8 10.6-8 '
         '10.6z"/></svg>')
AVATARS = ("linear-gradient(160deg,#60A5FA,#2152C7)", "linear-gradient(160deg,#BFDBFE,#1E5FEC)",
           "linear-gradient(160deg,#3B82F6,#193987)", "linear-gradient(160deg,#A9D4FE,#3B82F6)")


def comments_scene(g, dur):
    """The hook (short-08): viewers' comments land one by one at the bottom of a glass comment sheet and push the
    older ones up and out, the newest glowing, with hearts floating up beside the sheet. "comments": strings, or
    {"text", "react": true} for a heart on the bubble, or {"mention": true} for a friend tagged (the name blurred).
    Names are blurred bars: the comments are the viewers' words, their names stay theirs. "label" heads the sheet.
    "whip_in": false opens on the sheet (the video's first frame), it still whips out to the footage."""
    items = [c if isinstance(c, dict) else {"text": c} for c in g["comments"]]
    times = rel(g, "items") or [0.15 + 0.55 * i for i in range(len(items))]
    rows = []
    for i, (c, t) in enumerate(zip(items, times)):
        n = times[i + 1] if i + 1 < len(times) else 999
        txt = '<span class="cment"></span>' if c.get("mention") else markup(c["text"])
        react = (f'<i class="creact" style="--r:{t + 0.35:.3f}s">{HEART}</i>') if c.get("react") else ""
        rows.append(f'<div class="cmw" style="--d:{t:.3f}s"><div class="cmi"><div class="cm" style="--d:{t:.3f}s">'
                    f'<span class="cav" style="--av:{AVATARS[i % len(AVATARS)]}">{PERSON}</span>'
                    f'<div class="cbody"><div class="cbub" style="--d:{t:.3f}s;--n:{n:.3f}s">'
                    f'<i class="cname" style="--nw:{150 + (i * 53) % 130}px"></i><div class="ctxt">{txt}</div>{react}</div>'
                    f'<div class="cact"><span>أعجبني</span><span>رد</span></div></div></div></div></div>')
    hearts = "".join(f'<i class="fheart" style="--d:{0.5 + 0.62 * j:.2f}s;--x:{90 + (j * 71) % 260}px;--s:{54 + (j * 19) % 30}px;'
                     f'--sw:{(-1) ** j * (14 + j % 3 * 8)}px;--c:{("#60A5FA", "#FFFFFF", "#BFDBFE")[j % 3]}">{HEART}</i>'
                     for j in range(int(max(0, dur - 1.8) / 0.62)))
    head = (f'<div class="chd"><span class="orb">{icon_svg("chat", 0.05)}</span><span>{markup(g.get("label", "التعليقات"))}</span>'
            f'<span class="dots"><i></i><i></i><i></i></span></div>')
    win = "" if g.get("whip_in", True) else " nowin"
    return (f'<div class="scene{win}" style="--wo:{max(0.0, dur - WHIP_S):.3f}s"><div class="sstage" style="--dur:{dur:.3f}s">'
            f'<div class="sbg prism"></div><div class="sglow"></div><div class="sgrid"></div>'
            f'<div class="cpan">{head}<div class="clist">{"".join(rows)}</div></div>{hearts}</div></div>')


def canvas(job):
    gp = json.loads((job / "graphics-plan.json").read_text(encoding="utf-8-sig"))
    if gp.get("canvas"):   # an explicit canvas, e.g. the 4:5 podcast cut (podcast-*-4x5, 2026-12-06)
        return tuple(gp["canvas"])
    return (1080, 1920) if gp.get("format", "long-form") == "short-form" else (1920, 1080)


def theme_css(job):
    """graphics-plan.json -> "theme": {"css": <repo path>, "font": <repo path>}: a client look laid over the house CSS
    (podcast-*, 2026-12-05: presets/brand/<client>/kinetic.css). %THEMEFONT% in the css is the font's URL."""
    t = json.loads((job / "graphics-plan.json").read_text(encoding="utf-8-sig")).get("theme")
    if not t:
        return ""
    css = (REPO / t["css"]).read_text(encoding="utf-8") + t.get("extra", "")   # "extra": job CSS (the 4:5 cut moves the cards)
    return css.replace("%THEMEFONT%", asset(REPO / t["font"])) if t.get("font") else css


def page_css(w, h, font):
    return CSS.replace("%FONT%", font).replace("%BACK%", BACK).replace("%POP%", str(POP_S)) \
              .replace("%DRAW%", str(DRAW_S)).replace("%OUT%", str(OUT_S)).replace("%W%", str(w)).replace("%H%", str(h)) \
              .replace("%CAPY%", str(round(h * CAP_Y))).replace("%CAPPX%", str(CAP_PX)) \
              .replace("%EXPO%", EXPO).replace("%INOUT%", INOUT).replace("%WHIP%", f"{WHIP_S:.4f}")


# HyperFrames: the prism clip and the site recording are <video> layers (the old path swapped a still in per frame), and the
# whip blur is the composition's own motion blur at the same shutter (SHUTTER of a frame = 180 degrees).
HF_CSS = """
.prism{background-image:none!important}
.prism>.pv{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:inherit;z-index:-1;
  filter:brightness(%KEEP%);pointer-events:none}
.phone .scr video{width:100%;height:100%;object-fit:cover;display:block}
""".replace("%KEEP%", f"{1 - WASH:.2f}")
HF_JS = """<script>
const tl = gsap.timeline({ paused: true });
tl.to({}, { duration: %DUR% });
const seekOurs = () => { const t = tl.time(); for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000; }
  if (window.tick) window.tick(t); };
tl.eventCallback("onUpdate", seekOurs);
window.__timelines = window.__timelines || {}; window.__timelines["main"] = tl; tl.seek(0); seekOurs();
</script>"""


def hf_env():
    env = dict(os.environ, HYPERFRAMES_SKIP_SKILLS="1", npm_config_cache=str(REPO / "tools" / ".npm-cache"))
    env["PATH"] = f"{NODE_DIR}{os.pathsep}{env.get('PATH', '')}"
    return env


def render_hf(g, job):
    """One graphic as a HyperFrames project in hf-graphics/<id>/hf/, rendered to hf-graphics/<id>.mov."""
    global ASSET_DIR, CANVAS_W, CANVAS_H
    w, h = canvas(job)
    CANVAS_W, CANVAS_H = w, h
    gid, dur = g["id"], round(g["end"] - g["start"], 3)
    out_dir = job / "hf-graphics"
    proj = out_dir / gid / "hf"
    shutil.rmtree(out_dir / gid, ignore_errors=True)
    proj.mkdir(parents=True)
    caps = g["move"] == "captions"
    ASSET_DIR = proj
    try:
        css = page_css(w, h, asset(REPO / "assets" / "fonts" / "HouseFont.otf")) + HF_CSS + theme_css(job)
        content = captions_body(g, job, dur)[0] if caps else body(g, dur)
        asset(GSAP)
    finally:
        ASSET_DIR = None

    n = max(1, round(dur * FPS))
    video = lambda src, cls: (f'<video class="{cls}" src="{src}" muted playsinline data-start="0" '  # noqa: E731
                              f'data-duration="{dur}"></video>')
    if re.search(r'class="[^"]*\bprism\b', content):
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-stream_loop", "-1", "-i", str(BG),
                        "-t", f"{n / FPS:.3f}", "-vf", f"fps={FPS},{BG_EQ},{PRISM_TINT},scale=1280:-2", "-c:v", "libx264",
                        "-crf", "14", "-pix_fmt", "yuv420p", "-an", str(proj / "prism.mp4")], check=True)
        content = re.sub(r'(<div class="[^"]*\bprism\b[^"]*"[^>]*>)', lambda m: m.group(1) + video("prism.mp4", "pv"), content)
    site = g["move"] == "scene" and g.get("kind") == "site"
    if site:  # the page's screen recording from video_from, held on its last frame if shorter
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f'{g.get("video_from", 0):.3f}',
                        "-i", str(job / g["video"]), "-vf", f"fps={FPS},tpad=stop_mode=clone:stop_duration=30,scale=1080:-2",
                        "-frames:v", str(n), "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-an",
                        str(proj / "site.mp4")], check=True)
        content = content.replace('<img class="siteimg" alt="">', video("site.mp4", "siteimg"))
    blur = ""
    if g["move"] == "scene":
        blur = (f' data-motion-blur="on" data-motion-blur-shutter="{round(SHUTTER * 360)}" '
                f'data-motion-blur-samples="{WHIP_SAMPLES}" data-motion-blur-events="on"')
    (proj / "index.html").write_text(
        f'<!doctype html><html dir="rtl"><head><meta charset="utf-8"><script src="gsap.min.js"></script><style>{css}</style></head>'
        f'<body class="{"v" if h > w * 1.5 else ""}"><div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" '
        f'data-width="{w}" data-height="{h}" style="position:absolute;inset:0"{blur}>{content}</div>{TICK_JS}'
        f'{HF_JS.replace("%DUR%", str(dur))}</body></html>', encoding="utf-8")

    cmd = [str(NODE_DIR / "node.exe"), str(HF_BIN), "render", str(proj), "--fps", str(FPS), "--quiet"]
    if site:
        cmd += ["--video-frame-format", "png"]
    mov = out_dir / f"{gid}.mov"
    if not caps:
        subprocess.run(cmd + ["--format", "mov", "-o", str(mov)], check=True, env=hf_env(), cwd=proj)
        return mov
    frames = proj / "frames"  # captions: PNG-in-MOV keeps the long, mostly empty track small
    subprocess.run(cmd + ["--format", "png-sequence", "-o", str(frames)], check=True, env=hf_env(), cwd=proj)
    first = sorted(frames.glob("*.png"))[0].name
    pattern = re.sub(r"\d+(?=\.png$)", lambda m: f"%0{len(m.group())}d", first)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(FPS),
                    "-start_number", re.search(r"(\d+)\.png$", first).group(1), "-i", str(frames / pattern),
                    "-c:v", "png", "-pix_fmt", "rgba", str(mov)], check=True)
    shutil.rmtree(frames, ignore_errors=True)
    return mov


def render(g, job, page=None):
    if ENGINE == "hf":
        return render_hf(g, job)
    w, h = canvas(job)
    if page is None:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            try:
                return render(g, job, browser.new_page(viewport={"width": w, "height": h}))
            finally:
                browser.close()
    page.set_viewport_size({"width": w, "height": h})

    gid, dur = g["id"], round(g["end"] - g["start"], 3)
    out_dir = job / "hf-graphics"
    cache = out_dir / gid / "cache"
    shutil.rmtree(cache, ignore_errors=True)
    cache.mkdir(parents=True)
    cap_y = round(h * CAP_Y)
    css = page_css(w, h, FONT) + theme_css(job)
    caps = g["move"] == "captions"
    global CANVAS_W, CANVAS_H
    CANVAS_W, CANVAS_H = w, h
    content = captions_body(g, job, dur)[0] if caps else body(g, dur)
    page_path = cache / f"{gid}.html"
    page_path.write_text(f'<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>{css}</style></head>'
                         f'<body class="{"v" if h > w * 1.5 else ""}">{content}{TICK_JS}</body></html>', encoding="utf-8")
    page.goto(page_path.as_uri())
    page.evaluate("document.fonts.ready.then(() => true)")

    n = max(1, round(dur * FPS))
    prism = page.locator(".prism").count() > 0
    if prism:
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-stream_loop", "-1", "-i", str(BG),
                        "-t", f"{n / FPS:.3f}", "-vf", f"fps={FPS},{BG_EQ},{PRISM_TINT},scale=1280:-2", "-q:v", "3",
                        str(cache / "p_%05d.jpg")], check=True)
    site = g["move"] == "scene" and g.get("kind") == "site"
    if site:  # the page's screen recording, one frame per graphic frame (held on its last frame if shorter)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f'{g.get("video_from", 0):.3f}',
                        "-i", str(job / g["video"]), "-vf", f"fps={FPS},tpad=stop_mode=clone:stop_duration=30,scale=1080:-2",
                        "-frames:v", str(n), "-q:v", "2", str(cache / "s_%05d.jpg")], check=True)
        last = len(list(cache.glob("s_*.jpg")))
    band_y, band = cap_y - CAP_BAND // 2, CAP_BAND
    if caps and g.get("y_spans"):  # pages move: render the whole height
        band_y, band = 0, h
    clip = {"x": 0, "y": band_y, "width": w, "height": band} if caps else None
    for i in range(n):
        if prism:
            page.evaluate(PRISM_JS, (cache / f"p_{min(i + 1, n):05d}.jpg").as_uri())
        if site:
            page.evaluate(SITE_JS, (cache / f"s_{min(i + 1, last):05d}.jpg").as_uri())
        t = i / FPS
        if g["move"] == "scene" and ((t < WHIP_S and g.get("whip_in", True)) or t > dur - WHIP_S):
            whip_frame(page, t, cache / f"f_{i:05d}.png")
            continue
        page.evaluate(SEEK_JS, t)
        page.screenshot(path=str(cache / f"f_{i:05d}.png"), omit_background=True, clip=clip)

    mov = out_dir / f"{gid}.mov"
    enc = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]
    if caps:  # a band padded to full frame: PNG-in-MOV keeps the long, mostly empty track small
        enc = (["-vf", f"pad={w}:{h}:0:{band_y}:color=black@0"] if band < h else []) + ["-c:v", "png", "-pix_fmt", "rgba"]
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", str(cache / "f_%05d.png"),
                    *enc, str(mov)], check=True)
    return mov


def whip_frame(page, t, out):
    """Motion blur for a whip: average WHIP_SAMPLES renders across the shutter (premultiplied alpha)."""
    import io
    import numpy as np
    from PIL import Image
    acc = None
    for j in range(WHIP_SAMPLES):
        page.evaluate(SEEK_JS, max(0.0, t + (j / (WHIP_SAMPLES - 1) - 0.5) * SHUTTER / FPS))
        a = np.asarray(Image.open(io.BytesIO(page.screenshot(omit_background=True))).convert("RGBA"), np.float32) / 255
        a[..., :3] *= a[..., 3:]
        acc = a if acc is None else acc + a
    acc /= WHIP_SAMPLES
    alpha = acc[..., 3:]
    rgb = np.where(alpha > 1e-4, acc[..., :3] / np.maximum(alpha, 1e-4), 0)
    Image.fromarray((np.dstack([rgb, alpha]) * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA").save(out)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    from playwright.sync_api import sync_playwright
    job = REPO / "projects" / sys.argv[1]
    only = set(sys.argv[2:])
    plan = json.loads((job / "graphics-plan.json").read_text(encoding="utf-8-sig"))
    todo = [g for g in plan["graphics"] if g["move"] in MOVES and (not only or g["id"] in only)]
    if ENGINE == "hf":
        for g in todo:
            t0 = time.time()
            mov = render_hf(g, job)
            print(f"{g['id']:4} {g['move']:13} {g['end'] - g['start']:5.1f}s -> {mov.name} ({time.time() - t0:.0f}s)")
        return
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        w, h = canvas(job)
        page = browser.new_page(viewport={"width": w, "height": h})
        for g in todo:
            t0 = time.time()
            mov = render(g, job, page)
            print(f"{g['id']:4} {g['move']:13} {g['end'] - g['start']:5.1f}s -> {mov.name} ({time.time() - t0:.0f}s)")
        browser.close()


if __name__ == "__main__":
    main()
