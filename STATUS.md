# Status — for the next Claude session

**Last touched:** 2026-05-20 by Marcus + Claude.

## What this project is

Math 209 final project. Three collaborators: Marcus, Savannah, Jason.
The main deliverable is [fft_main_project.py](fft_main_project.py) (exported
from a shared Colab notebook). [fft_live_demo.py](fft_live_demo.py) +
[audio.py](audio.py) / [dsp.py](dsp.py) / [visuals.py](visuals.py) is
Marcus's solo application piece — the real-time keyboard FFT.

Don't lose sight of the group notebook when fixing things — recent sessions
have been heavy on the live demo, but the notebook is what gets graded.

## State of play (as of 2026-05-20 evening)

- [README.md](README.md) was rewritten to lead with the group notebook and
  demote the live demo to "third application." Previously live-demo-first.
- [RUBRIC.md](RUBRIC.md) had two factual mismatches with the code; both
  resolved (see below).
- Three fixes are staged but **not yet committed** — Marcus is reviewing
  tomorrow morning before the presentation. Do not push.
- Memory was updated: Brita is Marcus's **wife**, not fiancée. The global
  `~/CLAUDE.md` still says "engaged" — stale.

## Resolved this session

1. **(A) sample rate** — RUBRIC.md said "44.1 kHz, N=4096." Fixed to
   "4096 Hz, N=4096" to match the code.
2. **(E) Nyquist guard** — RUBRIC.md claimed the chord cell had one; it
   didn't. Added the guard after the `notes` dict in
   [fft_main_project.py](fft_main_project.py) (~line 296). Dormant for the
   current D4/F#4/A4/C4 chord at 4096 Hz (nyquist 2048, all notes ≤ 440),
   but catches future edits that add too-high notes.
3. **Typo** — "implimentations" → "implementations" at line 98.

## What's working / not to touch

- The hand-written `fft()` in [fft_main_project.py](fft_main_project.py)
  (~line 200) is the centerpiece and is correct. Real and imag kept as
  separate lists on purpose (pedagogical — see RUBRIC §C). Don't refactor
  to `cmath`.
- Jason's note-sequence player (~line 360 onward) is intentionally in his
  style and unedited. Per RUBRIC §C this is part of the "prototype without
  AI" claim — don't clean it up.
- [dsp.py](dsp.py) is pure (no audio/pygame imports). Keep it that way.

## Notes

- The deck is [FFT.Presentation.pptx](FFT.Presentation.pptx) at the project
  root (not a `slides/` directory) — README points there. Vlod's
  instructions mentioned `slides/`; leave as-is unless Marcus asks.
- FFT.Presentation.pptx is untracked in git; Marcus to decide whether to
  commit binary slides.

## Next steps Marcus may ask for

- Commit the staged changes after morning review.
- Final polish pass on the notebook before submission.
- Possibly a slides ↔ notebook consistency check.
