import sys
import pygame
from audio import AudioEngine
import visuals


# 22050 Hz is half of CD quality — plenty for a synth demo and keeps the
# FFT cheap. Bigger FFT_SIZE = finer frequency resolution but slower updates.
SAMPLE_RATE = 22050
BUFFER_SIZE = 256
FFT_SIZE    = 2048
WINDOW_W, WINDOW_H = 1000, 930
FPS         = 120
ATTACK_MS   = 50      # milliseconds to ramp a note up on key-down (avoids clicks)
RELEASE_MS  = 100     # milliseconds to ramp a note back down on key-up
SPEC_MIN_HZ = 220.0   # A3
SPEC_MAX_HZ = 740.0   # F5
MATRIX_BANDS  = 17   # frequency rows
MATRIX_FRAMES = 17    # time columns


# QWERTY → MIDI: a row of the keyboard becomes a piano. A=C4, W=C#4, S=D4...


KEY_TO_MIDI = {
    pygame.K_a: 60, pygame.K_w: 61, pygame.K_s: 62, pygame.K_e: 63,
    pygame.K_d: 64, pygame.K_f: 65, pygame.K_t: 66, pygame.K_g: 67,
    pygame.K_y: 68, pygame.K_h: 69, pygame.K_u: 70, pygame.K_j: 71,
    pygame.K_k: 72, pygame.K_o: 73, pygame.K_l: 74, pygame.K_p: 75,
    pygame.K_SEMICOLON: 76,
}


def compute_layout(window_w, window_h):
    """Lay out the five panel rects from the current window size, so resizing
    the window (and toggling fullscreen) re-flows the layout each frame."""
    margin    = 20
    panel_gap = 10
    panel_w   = (window_w - 2 * margin - panel_gap) // 2

    toggle_rect   = pygame.Rect(window_w - 100, margin, 80, 40)
    spectrum_rect = pygame.Rect(margin, margin + 60, window_w - 2 * margin, 170)
    panel_top     = spectrum_rect.bottom + 10
    piano_h       = 160
    panel_h       = window_h - panel_top - piano_h - margin - 20
    winding_rect  = pygame.Rect(margin,                       panel_top, panel_w, panel_h)
    matrix_rect   = pygame.Rect(margin + panel_w + panel_gap, panel_top, panel_w, panel_h)
    piano_rect    = pygame.Rect(margin, window_h - piano_h - margin,
                                window_w - 2 * margin, piano_h)
    return toggle_rect, spectrum_rect, winding_rect, matrix_rect, piano_rect


def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H), pygame.RESIZABLE)
    pygame.display.set_caption("musical typing — live FFT")
    clock = pygame.time.Clock()
    is_fullscreen = False
    windowed_size = (WINDOW_W, WINDOW_H)

    font_matrix = pygame.font.SysFont("menlo", 24, bold=True)  # matrix digits
    font        = pygame.font.SysFont("menlo", 14)             # general labels
    note_font   = pygame.font.SysFont("menlo", 30, bold=True)  # note names
    big_font    = pygame.font.SysFont("helvetica", 24, bold=True)  # title / toggle

    glyph_cache = visuals.make_glyph_cache(font_matrix)

    audio = AudioEngine(
        sample_rate=SAMPLE_RATE, buffer_size=BUFFER_SIZE, fft_size=FFT_SIZE,
        attack_ms=ATTACK_MS, release_ms=RELEASE_MS,
        spec_min_hz=SPEC_MIN_HZ, spec_max_hz=SPEC_MAX_HZ,
        matrix_bands=MATRIX_BANDS, matrix_frames=MATRIX_FRAMES,
    )
    audio.start()

    # Main loop: poll input, recompute layout for the current window size,
    # ask the engine to refresh its FFT cache, redraw all panels.
    running = True
    while running:
        toggle_rect, spectrum_rect, winding_rect, matrix_rect, piano_rect = \
            compute_layout(*screen.get_size())

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_F11:
                    if is_fullscreen:
                        screen = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
                        is_fullscreen = False
                    else:
                        windowed_size = screen.get_size()
                        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                        is_fullscreen = True
                elif event.key in KEY_TO_MIDI and audio.enabled:
                    audio.press(KEY_TO_MIDI[event.key])
            elif event.type == pygame.KEYUP:
                if event.key in KEY_TO_MIDI:
                    audio.release(KEY_TO_MIDI[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if toggle_rect.collidepoint(event.pos):
                    audio.set_enabled(not audio.enabled)

        audio.begin_frame()

        screen.fill(visuals.COL_BG)
        title = big_font.render("Musical typing  →  live FFT", True, (255, 255, 255))
        screen.blit(title, (20, 30))

        visuals.draw_toggle(screen, toggle_rect, audio.enabled, big_font)
        visuals.draw_spectrum(screen, audio, spectrum_rect, font, note_font,
                              SPEC_MIN_HZ, SPEC_MAX_HZ)
        visuals.draw_winding(screen, audio, winding_rect, font, note_font, SAMPLE_RATE)
        visuals.draw_matrix(screen, audio, matrix_rect, glyph_cache, font,
                            MATRIX_BANDS, MATRIX_FRAMES)
        visuals.draw_piano(screen, audio, piano_rect, font, note_font)

        pygame.display.flip()
        clock.tick(FPS)

    audio.stop()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
