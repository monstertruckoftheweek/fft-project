import math
import numpy as np

NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

PEAK_DECAY = 0.97          # spectrum peak-hold decay per frame
NORM_DECAY = 0.98          # display-normalization envelope decay per frame
LIMITER_RELEASE_S = 0.2    # soft-limiter release time constant, seconds


# MIDI 69 = A4 = 440 Hz. Every 12 steps doubles the frequency (one octave).
def midi_to_hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def midi_to_name(midi):
    return f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"


# Hann window — tapers the edges of a chunk to zero so the FFT doesn't see
# fake "clicks" where the chunk gets sliced.
def hann_window(n):
    return 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)


def compute_magnitude_spectrum(samples, fft_size):
    spectrum = np.fft.fft(samples * hann_window(fft_size))
    # Real audio's FFT is mirrored; the second half is a copy, so we toss it.
    return np.abs(spectrum[:fft_size // 2])


# Group FFT bins into n_bands log-spaced buckets — our ears hear frequency
# logarithmically (each octave doubles), so linear bins waste resolution up high.
def log_spaced_bins(spectrum, n_bands, sample_rate, fmin, fmax):
    n_full = len(spectrum) * 2
    edges  = np.logspace(np.log10(fmin), np.log10(fmax), n_bands + 1)
    col    = np.empty(n_bands, dtype=np.float32)
    for i in range(n_bands):
        lo = int(edges[i]     * n_full / sample_rate)
        hi = max(int(edges[i + 1] * n_full / sample_rate), lo + 1)
        col[i] = float(np.mean(spectrum[lo:hi]))
    return col


# The "winding" trick: wrap the waveform around a circle spinning at `freq`.
# If the audio contains that frequency, the curve clumps to one side and the
# center-of-mass slides off zero. That center-of-mass IS the Fourier coefficient.
def winding_transform(samples, freq, sample_rate):
    n      = len(samples)
    t      = np.arange(n, dtype=np.float64) / sample_rate
    angles = 2 * np.pi * freq * t
    xs     = samples * np.cos(angles)
    ys     = samples * np.sin(angles)
    com    = complex(float(np.mean(xs)), float(np.mean(ys)))
    return xs, ys, com


# Prevents clipping when many notes are held — fast pull-down on loud peaks,
# slow recovery so the gain change isn't audible as pumping.
def soft_limiter(buffer, prev_gain, sample_rate, release_s=LIMITER_RELEASE_S):
    peak   = float(np.max(np.abs(buffer)))
    target = min(1.0, 0.9 / max(peak, 1e-9))
    if target < prev_gain:
        new_gain = target
    else:
        frames   = len(buffer)
        rel      = 1.0 - math.exp(-frames / (sample_rate * release_s))
        new_gain = prev_gain + (target - prev_gain) * rel
    ramp = np.linspace(prev_gain, new_gain, len(buffer))
    return buffer * ramp, new_gain
