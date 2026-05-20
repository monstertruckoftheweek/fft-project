"""AudioEngine: voice synthesis, ring buffer, per-frame FFT cache.

The engine owns all stateful audio concerns — synthesis voices, the
sounddevice callback, the rolling buffer that the visuals read from, and
the temporal smoothing on top of the per-frame FFT. The pure transforms
live in dsp.py and are called from here.
"""
import math
import threading
import numpy as np
import sounddevice as sd

import dsp


class AudioEngine:
    """Generates audio from a set of held MIDI notes, with click-free envelopes.

    Each note has its own phase, current gain, and target gain. The target
    snaps to 1.0 on press and 0.0 on release; the current gain ramps toward
    the target over attack_ms / release_ms to avoid clicks.
    """

    def __init__(self, sample_rate, buffer_size, fft_size, attack_ms, release_ms,
                 spec_min_hz, spec_max_hz, matrix_bands, matrix_frames):
        self.sample_rate  = sample_rate
        self.buffer_size  = buffer_size
        self.fft_size     = fft_size
        self.spec_min_hz  = spec_min_hz
        self.spec_max_hz  = spec_max_hz
        self.matrix_bands = matrix_bands

        self.phase       = {}
        self.gain        = {}
        self.target_gain = {}
        self.lock        = threading.Lock()

        self.attack_coef  = 1.0 / (sample_rate * attack_ms  / 1000)
        self.release_coef = 1.0 / (sample_rate * release_ms / 1000)

        self.recent      = np.zeros(fft_size, dtype=np.float32)
        self.recent_lock = threading.Lock()
        self.enabled     = True

        # Per-frame FFT cache — populated lazily, invalidated by begin_frame()
        self._frame_id    = 0
        self._cached_id   = -1
        self._cached_mags = None    # full linear half-spectrum

        # Temporal smoothing on top of the per-frame spectrum
        self.peak_spectrum = None   # peak-hold per bin, decays slowly
        self.last_mags     = None   # most recent sliced log mags
        self.display_norm  = 1e-6   # slow-decay envelope used for normalization

        # Rolling spectrogram matrix
        self.spectrogram = np.zeros((matrix_bands, matrix_frames), dtype=np.float32)

        self.limiter_gain = 1.0
        self.stream = sd.OutputStream(
            samplerate=sample_rate,
            blocksize=buffer_size,
            channels=1,
            dtype='float32',
            callback=self._callback,
        )

    def start(self):
        self.stream.start()

    def stop(self):
        self.stream.stop()
        self.stream.close()

    def press(self, midi):
        with self.lock:
            self.target_gain[midi] = 1.0
            if midi not in self.phase:
                self.phase[midi] = 0.0
                self.gain[midi]  = 0.0

    def release(self, midi):
        with self.lock:
            if midi in self.target_gain:
                self.target_gain[midi] = 0.0

    def held_notes(self):
        with self.lock:
            return sorted(m for m, g in self.target_gain.items() if g > 0)

    def set_enabled(self, enabled):
        with self.lock:
            self.enabled = enabled
            if not enabled:
                for m in list(self.target_gain.keys()):
                    self.target_gain[m] = 0.0

    def begin_frame(self):
        """Mark a new draw frame — next _ensure_spectrum() will recompute the FFT."""
        self._frame_id += 1

    def _ensure_spectrum(self):
        """Return the linear half-spectrum, recomputing at most once per frame."""
        if self._cached_id == self._frame_id and self._cached_mags is not None:
            return self._cached_mags
        with self.recent_lock:
            samples = self.recent.copy()
        self._cached_mags = dsp.compute_magnitude_spectrum(samples, self.fft_size)
        self._cached_id   = self._frame_id
        return self._cached_mags

    def compute_spectrum(self):
        """Return (mags, peak_mags) sliced to [spec_min_hz, spec_max_hz], log-scaled.

        The pure FFT lives in dsp.compute_magnitude_spectrum; this method adds
        the temporal smoothing (peak-hold and display-norm envelope) on top.
        """
        mags_full = self._ensure_spectrum()
        n         = self.fft_size
        min_bin   = int(self.spec_min_hz * n / self.sample_rate)
        max_bin   = int(self.spec_max_hz * n / self.sample_rate)
        mags      = np.maximum(np.log10(mags_full[min_bin:max_bin] + 1e-3), 0)

        if self.peak_spectrum is None or self.peak_spectrum.shape != mags.shape:
            self.peak_spectrum = mags.copy()
        else:
            self.peak_spectrum = np.maximum(mags, self.peak_spectrum * dsp.PEAK_DECAY)

        # display_norm: instant attack, decays slower than peaks (NORM > PEAK)
        # so peaks / display_norm falls at ~0.99/frame → visually clear in ~3 s
        raw_max = float(mags.max())
        if raw_max > self.display_norm:
            self.display_norm = raw_max
        else:
            self.display_norm = max(self.display_norm * dsp.NORM_DECAY, 1e-6)

        self.last_mags = mags
        return mags, self.peak_spectrum

    def update_spectrogram(self):
        """Append a new column of log-spaced band magnitudes to the rolling matrix."""
        mags_full = self._ensure_spectrum()
        col = dsp.log_spaced_bins(mags_full, self.matrix_bands,
                                  self.sample_rate, self.spec_min_hz, self.spec_max_hz)
        col = np.maximum(np.log10(col + 1e-3), 0).astype(np.float32)
        self.spectrogram = np.roll(self.spectrogram, -1, axis=1)
        self.spectrogram[:, -1] = col
        return self.spectrogram

    def dominant_winding_hz(self):
        """Frequency of the current spectral peak (used by the winding panel)."""
        if self.last_mags is not None and self.last_mags.max() > 0:
            peak_bin = int(np.argmax(self.last_mags))
            min_bin  = int(self.spec_min_hz * self.fft_size / self.sample_rate)
            return (min_bin + peak_bin) * self.sample_rate / self.fft_size
        return dsp.midi_to_hz(60)   # C4 when silent

    def _callback(self, outdata, frames, time_info, status):
        with self.lock:
            enabled = self.enabled
        if not enabled:
            outdata[:, 0] = 0.0
            return

        buffer = np.zeros(frames, dtype=np.float64)
        t      = np.arange(frames, dtype=np.float64)

        with self.lock:
            for midi in list(self.phase.keys()):
                target     = self.target_gain.get(midi, 0.0)
                gain       = self.gain.get(midi, 0.0)
                phase      = self.phase[midi]
                phase_step = 2 * math.pi * dsp.midi_to_hz(midi) / self.sample_rate

                if target > gain:
                    gain_arr = np.minimum(gain + self.attack_coef  * (t + 1), target)
                elif target < gain:
                    gain_arr = np.maximum(gain - self.release_coef * (t + 1), target)
                else:
                    gain_arr = np.full_like(t, gain)

                buffer += np.sin(phase + t * phase_step) * gain_arr

                new_gain         = float(gain_arr[-1])
                self.phase[midi] = (phase + frames * phase_step) % (2 * math.pi)
                self.gain[midi]  = new_gain

                if target == 0.0 and new_gain == 0.0:
                    del self.phase[midi]
                    del self.gain[midi]
                    self.target_gain.pop(midi, None)

        buffer, self.limiter_gain = dsp.soft_limiter(buffer, self.limiter_gain,
                                                    self.sample_rate)
        outdata[:, 0] = buffer.astype(np.float32)

        with self.recent_lock:
            self.recent = np.roll(self.recent, -frames)
            self.recent[-frames:] = outdata[:, 0]
