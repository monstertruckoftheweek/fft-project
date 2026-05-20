# fft-project

**Math 209 Final Project — Marcus Stoesz, Savannah Spencer, Jason Roldan**

A from-scratch Fast Fourier Transform in pure Python, with three demonstrations:
the geometric "winding machine" intuition, a chord decomposer that pulls four
notes back out of a summed waveform, and a real-time keyboard visualizer.

## The group project

[fft_main_project.py](fft_main_project.py) is the main deliverable — exported
from the shared Colab notebook. It walks through, in order:

1. **The winding machine** — wrap a signal around the origin at frequency `k`
   and watch the center of mass. The CoM only pulls off the origin when `k`
   matches a frequency in the signal. That's the Fourier transform as one
   picture.
2. **DFT** — the direct O(N²) algorithm, six lines, matches the math
   definition exactly.
3. **FFT** — the recursive Cooley-Tukey O(N log N) version. Real and
   imaginary parts kept as separate lists so the butterfly arithmetic stays
   visible (no `cmath`).
4. **Benchmark** — race the two at increasing sizes, plot the O(N²) vs
   O(N log N) gap.
5. **Chord decomposer** — build a D4 + F#4 + A4 + C4 chord by summing sines,
   then run the hand-written FFT on it and watch the four peaks come back out.

Two experimental applications follow the core notebook:

- **Jason's note-sequence player** — the synthesis-side inverse of the FFT.
  Takes a list of note names and builds audio by summing sines at each
  frequency. Same math as the chord decomposer, run the other direction.
- **Marcus's live keyboard demo** — see below.

Open it in Colab, or run locally with `matplotlib` and a Jupyter-style
display (the chord cell uses `IPython.display.Audio` for playback).

## The live demo

[fft_live_demo.py](fft_live_demo.py) is the third application — a pygame
window that turns your QWERTY row into a piano and runs an FFT on the audio
30 times a second. It uses `numpy.fft` for speed (same Cooley-Tukey
algorithm, written in C), since the pure-Python version is ~1000× too slow
to redraw at 30 fps.

```bash
python -m venv .venv
source .venv/bin/activate
pip install pygame numpy sounddevice
python fft_live_demo.py
```

Keys: home row (A S D F G H J K L `;`) for white notes, row above
(W E T Y U O P) for black. Range C4–E5. `F11` fullscreen, `Esc` quits,
ON/OFF button (top right) mutes.

Panels:

- **FFT spectrum (top).** 2048-point magnitude spectrum on the most recent
  audio buffer. Orange ticks are peak-hold; vertical orange lines mark the
  frequencies of any notes you're currently holding.
- **Fourier winding (lower left).** The waveform wrapped around a circle
  spinning at the dominant frequency. The red dot is the center of mass —
  the same construction as the notebook, running live.
- **17×17 matrix (lower right).** Rolling log-spaced spectrogram. Rows are
  frequency bands, columns are time (newest on the right).
- **Piano (bottom).** Held notes light up in orange.

Code split: [fft_live_demo.py](fft_live_demo.py) for the main loop,
[audio.py](audio.py) for synthesis and the sounddevice callback,
[dsp.py](dsp.py) for the pure DSP functions (windowing, FFT magnitude,
winding, MIDI ↔ Hz), [visuals.py](visuals.py) for pygame drawing.
`dsp.py` has no audio or pygame imports.

## Files

- [fft_main_project.py](fft_main_project.py) — group notebook (the main thing)
- [RUBRIC.md](RUBRIC.md) — responses to the project rubric
- [FFT.Presentation.pdf](FFT.Presentation.pdf) — slide deck (viewable in
  the browser); [FFT.Presentation.pptx](FFT.Presentation.pptx) is the
  editable source
- [fft_live_demo.py](fft_live_demo.py), [audio.py](audio.py),
  [dsp.py](dsp.py), [visuals.py](visuals.py) — the live demo
