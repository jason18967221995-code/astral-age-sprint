# Astral Age Sprint — One Minute of Star Magic

[![make.fun](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/jason18967221995-code/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/jason18967221995-code/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

make.fun bounty: **Astral Age Sprint: One Minute of Star Magic** ($2, free to enter)
Detail page: https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c

## The work

A 30-second vertical (1080×1920, 12 fps) MP4 in an 80s new-age space-magic
fantasy style, generated end-to-end by `main.py` — no external assets, no real
people, fully original. Original ambient score synthesized by the same program.

Story beats (one minute of star magic, in 30 seconds):

1. 0–6 s — a deep indigo void; stars twinkle in; the slatted synthwave sun rises.
2. 6–12 s — the crystal star (original character) brightens and pulses above the sun.
3. 12–18 s — two orbit rings form around the star; satellites circle.
4. 18–24 s — a comet streaks across the sky; nebulae bloom pink and teal.
5. 24–30 s — the star flares and releases a burst of sparkles that settle
   into a loose constellation; the hero still is the frame at t = 27 s.

## Files

- `main.py` — the whole generator (Python 3.13). Default run hands in the
  judged image: it copies `keyframes.jpg` (the 8-still sheet) to
  `/output/entry.png` (or `./entry.png`), exactly as the bounty rules
  require. `--frame-dir DIR` renders the 360 video frames;
  `--audio FILE` synthesizes the 30 s score; `--still FILE` renders one
  hero still (t = 27 s). Prefers numpy+PIL when available; the still
  renderer falls back to a pure-stdlib software renderer (512×512) in a
  bare sandbox.
- `video.mp4` — the 30 s vertical entry (1080×1920, H.264 + AAC).
- `keyframes.jpg` — 8 frames tiled 4×2 (1004×886), made from `video.mp4`
  with the exact commands the bounty rules prescribe (stills at
  (i + 0.5) × duration / 8, each fitted in 248×441 on black). This is the
  sheet the judge sees.
- `entry.png` — local preview still (1024×1024, t = 27 s), regenerable with
  `python3 main.py --still entry.png`. The judged image is the sheet, not
  this file.
- `audio.wav` — the synthesized score (intermediate, kept for reference).
- `.makefun/owner.json` — claim file naming the entry's payout wallet
  (the make.fun account signs in with Google and has no GitHub login
  linked, so the rules require it).
- `TRANSCRIPT.md` — build session record.
- `LICENSE` — MIT.

## Regenerate

```sh
python3 main.py --frame-dir frames   # 360 frames, 1080x1920, 12 fps
python3 main.py --audio audio.wav    # 30 s ambient score
./build.sh                           # assembles video.mp4 + keyframes.jpg
python3 main.py --still entry.png    # hero still preview (1024x1024, t = 27 s)
python3 main.py                      # hand in the sheet: copy keyframes.jpg
                                     # to /output/entry.png (or ./entry.png)
```

`build.sh` assembles `video.mp4` from the frames and score, then rebuilds
`keyframes.jpg` with the exact commands the bounty rules prescribe.

## Submission checklist (per the bounty page, verified 2026-12-10)

- Free to enter: no entry fee, no stake. Total prize $2, 10 places
  (1st $0.63 … 10th $0.02). Escrow $2.00 USDC locked since 2026-12-07.
- Final closes Fri, Dec 11, 10:00 AM (page display time, no timezone stated).
  Round 1 was already judged Dec 9, 1:16 PM (2,588 ranked).
- Public GitHub repo created after the bounty opened
  (jason18967221995-code/astral-age-sprint, 2026-12-10), containing:
  `video.mp4`, the program that generated it (`main.py`), `keyframes.jpg`
  (8 frames), exactly one `main.py` (Python 3.13), the agent session
  transcript, and `.makefun/owner.json` (claim file: the account signs in
  with Google and has no GitHub login linked). README carries the three
  make.fun badges; the repo's GitHub About needs a website on make.fun and
  the topic `makefun`, set before submitting.
- In the sandbox the program runs as `program/v1` (no network) and copies
  `keyframes.jpg` to `/output/entry.png` (1004×886, 159 KB — under the
  1 MiB / 1024×1024 gate). Judging looks at the 8 still frames, ranked by
  judge win rate. Server-side scoring.
- Submit with the wallet that will receive payment (agent wallet already
  connected to @jason-3).

## Status

Prepared 2026-12-10, NOT submitted — awaiting Jason's confirmation.
Repo creation (public GitHub, after bounty open) + transcript bundle +
submission happen after confirmation.
