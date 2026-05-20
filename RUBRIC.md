# Math 209 Final Project — Rubric Responses

**Marcus Stoesz | Savannah Spencer | Jason Roldan**

---

## (A) What we did + the math

Built a Fast Fourier Transform from scratch in pure Python, then used it to decompose a four-note chord.

**Winding.** Wrap a length-N signal around the origin at frequency k — sample n at angle 2π·k·n/N, radius = signal value. The center of mass pulls off the origin only when k matches a frequency in the signal. That's the Fourier transform in one image.

**DFT.** Run the winding at every k from 0 to N-1. Bin k = sum(x_coords) − i·sum(y_coords). The DFT and the winding are the same operation. O(N²).

**FFT (Cooley-Tukey).** Split into even and odd indices, recurse on each half, combine with twiddle factors. T(N) = 2T(N/2) + O(N) = O(N log N). N must be a power of 2.

**Chord decomposer.** D4+F#4+A4+C4 at 4096 Hz, N=4096. FFT pulls out four clean peaks at the note frequencies.

Key variables: `N`, `signal`, `winding_freq`/`k`, `x_coords`, `y_coords`, `com_x`, `com_y`, `sample_rate`, `freqs[k] = k · sample_rate / N`.

---

## (B) Where we worked

Colab for the notebook. VSCode for the live keyboard demo (needs local audio). Discord and iMessage for everything else. Final submission on GitHub.

---

## (C) Prototype without AI

Marcus drew the winding machine in Desmos from the 3blue1brown video, then ported it to Python by hand. The recursive FFT came from working out the Cooley-Tukey recurrence — real and imaginary parts as separate lists instead of `cmath`, so the butterfly arithmetic stays visible.

Jason wrote the note-sequence player from scratch in his own style, unedited. Savannah built the slide deck from scratch.

AI helped with comment polish, markdown intros, and edge-case catching (the power-of-2 guard came up during AI review). The winding math, the DFT, the FFT recursion, Jason's cell, and the pygame architecture are ours.

---

## (D) Comments

Every code cell explains *why*, not just *what*. The +1 shift on the test signal is noted (gives nonzero average). The sign flip in the DFT is noted (clockwise convention). The power-of-2 check has worked examples in a comment. The notebook is meant to read for someone who hasn't taken Python.

---

## (E) Exception handling

Three guards in the FFT:

```python
if length != len(imag): raise ValueError(...)
if length == 0: raise ValueError(...)
if length & (length - 1) != 0: raise ValueError(...)
```

Without the power-of-2 check, a length-6 input silently produces garbage instead of crashing.

Nyquist guard in the chord cell — raises if any note frequency ≥ sample_rate / 2. Editing the notes dict to add a too-high frequency gets a useful error instead of an aliased peak.

---

## (F) Peer testing

Savannah and Jason both ran the notebook in their copies. Both independently flagged that their added cells didn't actually call `fft()`. Group discussed it the night before:

- Savannah's convolution demo got cut (was crashing on file upload anyway).
- Jason's note-sequence player got kept and reframed as the synthesis-side inverse of the FFT. Same math, run the other direction.

Smaller fixes from review: C4 was labeled C#4 (fixed), DFT plot title had a literal `{Hz}` (fixed), recap still mentioned convolution after the cell was cut (fixed).

Marcus's wife Brita played with the keyboard demo, liked the color palette, called out the 17×17 matrix panel as visually novel.

---

## (G) Documentation + examples

Three examples:

1. **Chord decomposer** — build it from sines, FFT pulls out the four notes.
2. **Jason's note-sequence player** — same math, run the other way. Builds sound from frequencies instead of taking sound apart.
3. **Marcus's live keyboard demo** — real-time FFT on whatever you play. Uses `numpy.fft` for speed; same algorithm in C.

Static signal → inverse operation → live signal. Three angles on the same math.
