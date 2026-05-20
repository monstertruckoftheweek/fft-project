"""Pygame draw functions and visual constants for the live FFT demo.

All pixel-pushing lives here. Math is imported from dsp; engine state is
read from an AudioEngine instance passed in by main().
"""
import math
import numpy as np
import pygame

import dsp


# Global palette — tied to the matrix heatmap (blue → violet → red → magenta → white)
COL_BG         = (10,  10,  15)    # window background
COL_SPEC_BG    = (20,  20,  30)    # spectrum panel
COL_PANEL_BG   = (12,  12,  22)    # winding panel
COL_MATRIX_BG  = (8,   8,   18)    # matrix panel
COL_PIANO_BG   = (40,  40,  50)    # piano backdrop
COL_HIGHLIGHT  = (255, 130, 30)    # sunset orange — held-note markers, peak ticks
COL_LABEL      = (160, 160, 160)   # secondary text
COL_REF_CIRCLE = (35,  35,  55)    # winding reference circle
COL_WOUND      = (150, 0,   255)   # violet wound curve (matches heatmap mid)
COL_COM        = (255, 70,  70)    # COM dot + line (kept original red)
COL_COM_DIM    = (140, 35,  35)    # dim line to COM
COL_COM_CENTER = (60,  60,  80)    # tiny origin dot
COL_WHITE_KEY  = (240, 240, 240)
COL_BLACK_KEY  = (30,  30,  30)
COL_KEY_HELD_W = COL_HIGHLIGHT     # white key when held
COL_KEY_HELD_B = (255, 165, 60)    # softer orange for held black key


WHITE_KEYS = [
    (pygame.K_a, 'A', 60), (pygame.K_s, 'S', 62), (pygame.K_d, 'D', 64),
    (pygame.K_f, 'F', 65), (pygame.K_g, 'G', 67), (pygame.K_h, 'H', 69),
    (pygame.K_j, 'J', 71), (pygame.K_k, 'K', 72), (pygame.K_l, 'L', 74),
    (pygame.K_SEMICOLON, ';', 76),
]

BLACK_KEYS = [
    (pygame.K_w, 'W', 61, 1.0),
    (pygame.K_e, 'E', 63, 2.0),
    (pygame.K_t, 'T', 66, 4.0),
    (pygame.K_y, 'Y', 68, 5.0),
    (pygame.K_u, 'U', 70, 6.0),
    (pygame.K_o, 'O', 73, 8.0),
    (pygame.K_p, 'P', 75, 9.0),
]


def _heatmap_rgb(v):
    """dim blue → violet → red → magenta → white (v = 0 → 1)."""
    stops = [
        (0.00, (0,   0,   200)),   # dim blue  (~50% brightness)
        (0.30, (150, 0,   255)),   # violet
        (0.55, (255, 0,   0  )),   # red
        (0.75, (255, 0,   255)),   # magenta
        (1.00, (255, 255, 255)),   # white     (100% brightness)
    ]
    v = max(0.0, min(1.0, v))
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if v <= t1:
            s = (v - t0) / (t1 - t0)
            return (min(int(c0[0] + s * (c1[0] - c0[0])), 255),
                    min(int(c0[1] + s * (c1[1] - c0[1])), 255),
                    min(int(c0[2] + s * (c1[2] - c0[2])), 255))
    return (255, 255, 255)


def make_glyph_cache(font):
    """Pre-render decimal glyphs 0–9, each colored by its heatmap value."""
    return [font.render(str(i), True, _heatmap_rgb(i / 9)) for i in range(10)]


def draw_spectrum(surface, audio, rect, font, note_font, spec_min_hz, spec_max_hz):
    pygame.draw.rect(surface, COL_SPEC_BG, rect)

    mags, peaks = audio.compute_spectrum()

    norm  = audio.display_norm          # slow-decay envelope — keeps peaks in [0, 1]
    mags  = mags  / norm
    peaks = np.clip(peaks / norm, 0.0, 1.0)

    n_bars = len(mags)
    bar_w  = rect.width / n_bars
    inv_n  = 1.0 / max(n_bars - 1, 1)
    for i, (m, p) in enumerate(zip(mags, peaks)):
        h  = min(int(m * rect.height), rect.height)
        ph = min(int(p * rect.height), rect.height)
        x  = rect.x + i * bar_w
        if h > 0:
            # bar color follows the matrix heatmap, indexed by position across band
            pygame.draw.rect(surface, _heatmap_rgb(i * inv_n),
                             (x, rect.bottom - h, max(1, bar_w - 1), h))
        if ph > 2:
            pygame.draw.rect(surface, COL_HIGHLIGHT,
                             (x, rect.bottom - ph - 2, max(1, bar_w - 1), 2))

    freq_range = spec_max_hz - spec_min_hz
    for midi in audio.held_notes():
        hz = dsp.midi_to_hz(midi)
        if spec_min_hz <= hz <= spec_max_hz:
            x = rect.x + ((hz - spec_min_hz) / freq_range) * rect.width
            pygame.draw.line(surface, COL_HIGHLIGHT,
                             (int(x), rect.y), (int(x), rect.bottom), 1)
            label = note_font.render(dsp.midi_to_name(midi), True, COL_HIGHLIGHT)
            surface.blit(label, (int(x) - label.get_width() // 2, rect.y + 6))

    title = font.render(
        f"FFT spectrum   A3 ({int(spec_min_hz)} Hz) — F#5 ({int(spec_max_hz)} Hz)",
        True, COL_LABEL)
    surface.blit(title, (rect.x + 10, rect.bottom - 22))


def draw_winding(surface, audio, rect, font, note_font, sample_rate):
    """Fourier winding: wrap the waveform around a circle at the dominant freq.

    The red dot is the centre of mass of the wound curve — it equals the DFT
    coefficient at the winding frequency, showing geometrically why the FFT works.
    """
    pygame.draw.rect(surface, COL_PANEL_BG, rect)

    with audio.recent_lock:
        samples = audio.recent[-512:].copy()   # ~23 ms — ~5 cycles at C4

    # Wind at the current spectral peak — COM stays stably off-centre regardless
    # of how many notes are held, rather than orbiting from beat interference.
    wind_hz      = audio.dominant_winding_hz()
    nearest_midi = round(69 + 12 * math.log2(max(wind_hz, 1.0) / 440))
    wind_name    = dsp.midi_to_name(nearest_midi)

    xs, ys, com = dsp.winding_transform(samples, wind_hz, sample_rate)

    cx     = rect.centerx
    cy     = rect.centery
    radius = min(rect.width, rect.height) // 2 - 10
    amp    = float(np.max(np.abs(samples))) or 1e-6
    scale  = radius * 0.85 / amp

    # Reference circle
    pygame.draw.circle(surface, COL_REF_CIRCLE, (cx, cy), radius, 1)

    # Wound waveform
    pts = [(int(cx + x * scale), int(cy - y * scale)) for x, y in zip(xs, ys)]
    if len(pts) >= 2:
        pygame.draw.lines(surface, COL_WOUND, False, pts, 1)

    com_sx = int(cx + com.real * scale)
    com_sy = int(cy - com.imag * scale)
    pygame.draw.circle(surface, COL_COM_CENTER, (cx, cy), 4)
    pygame.draw.line(surface, COL_COM, (cx, cy), (com_sx, com_sy), 2)
    pygame.draw.circle(surface, COL_COM, (com_sx, com_sy), 6)

    title = font.render("Fourier winding", True, COL_LABEL)
    surface.blit(title, (rect.x + 10, rect.bottom - 44))
    freq_label = note_font.render(f"{wind_name}  {wind_hz:.1f} Hz", True, COL_HIGHLIGHT)
    surface.blit(freq_label, (rect.x + 10, rect.bottom - 22))


def draw_matrix(surface, audio, rect, glyph_cache, font, matrix_bands, matrix_frames):
    """Rolling log-spaced spectrogram: heatmap cell + hex digit per bin.

    Rows = frequency bands (low at bottom), columns = time (newest on right).
    Glyphs are pre-rendered so the inner loop is blit-only — no font.render().
    """
    pygame.draw.rect(surface, COL_MATRIX_BG, rect)

    mat  = audio.update_spectrogram()
    vmax = mat.max()
    norm = (mat / vmax) if vmax > 0 else mat

    cell_w = rect.width  / matrix_frames
    cell_h = rect.height / matrix_bands
    gw, gh = glyph_cache[0].get_size()
    x_off  = int((cell_w - gw) / 2)
    y_off  = int((cell_h - gh) / 2)

    for row in range(matrix_bands):
        for col in range(matrix_frames):
            v  = float(norm[row, col])
            cx = rect.x + col * cell_w
            cy = rect.y + (matrix_bands - 1 - row) * cell_h  # low freq at bottom

            surface.blit(glyph_cache[min(int(v * 10), 9)],
                         (int(cx) + x_off, int(cy) + y_off))

    title = font.render("17x17 FFT matrix   freq up  time right",
                        True, COL_LABEL)
    surface.blit(title, (rect.x + 10, rect.bottom - 20))


def draw_piano(surface, audio, rect, font, note_font):
    pygame.draw.rect(surface, COL_PIANO_BG, rect)

    n_white = len(WHITE_KEYS)
    white_w = rect.width / n_white
    white_h = rect.height
    held    = set(audio.held_notes())

    for i, (_, label, midi) in enumerate(WHITE_KEYS):
        x     = rect.x + i * white_w
        color = COL_KEY_HELD_W if midi in held else COL_WHITE_KEY
        pygame.draw.rect(surface, color, (x, rect.y, white_w - 2, white_h))
        pygame.draw.rect(surface, (0, 0, 0),   (x, rect.y, white_w - 2, white_h), 1)
        key_lbl  = font.render(label, True, (0, 0, 0))
        note_lbl = note_font.render(dsp.midi_to_name(midi), True, (30, 30, 30))
        surface.blit(key_lbl,  (x + white_w // 2 - key_lbl.get_width()  // 2,
                                rect.bottom - 26))
        surface.blit(note_lbl, (x + white_w // 2 - note_lbl.get_width() // 2,
                                rect.bottom - 52))

    bk_w = white_w * 0.6
    bk_h = white_h * 0.6
    for _, label, midi, pos in BLACK_KEYS:
        x          = rect.x + pos * white_w - bk_w / 2
        color      = COL_KEY_HELD_B if midi in held else COL_BLACK_KEY
        text_color = (0, 0, 0) if midi in held else (220, 220, 220)
        pygame.draw.rect(surface, color, (x, rect.y, bk_w, bk_h))
        pygame.draw.rect(surface, (0, 0, 0), (x, rect.y, bk_w, bk_h), 1)
        note_lbl = font.render(dsp.midi_to_name(midi), True, text_color)
        key_lbl  = font.render(label, True, text_color)
        surface.blit(note_lbl, (x + bk_w // 2 - note_lbl.get_width() // 2,
                                rect.y + 5))
        surface.blit(key_lbl,  (x + bk_w // 2 - key_lbl.get_width()  // 2,
                                rect.y + bk_h - 22))


def draw_toggle(surface, rect, enabled, font):
    color = (80, 200, 100) if enabled else (200, 80, 80)
    pygame.draw.rect(surface, color, rect, border_radius=8)
    pygame.draw.rect(surface, (255, 255, 255), rect, 2, border_radius=8)
    label = font.render("ON" if enabled else "OFF", True, (255, 255, 255))
    surface.blit(label, (rect.centerx - label.get_width()  // 2,
                         rect.centery - label.get_height() // 2))
