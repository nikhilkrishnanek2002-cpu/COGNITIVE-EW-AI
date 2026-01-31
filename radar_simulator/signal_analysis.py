"""
Radar Signal Analysis - Feature Extraction for ESM
===================================================

STFT and Wavelet-based analysis to extract radar parameters:
- Carrier frequency (frequency estimation)
- PRI (Pulse Repetition Interval)
- Pulse width (pulse duration)
- Modulation patterns (LFM, PSK, FSK, etc.)

PHYSICAL BASIS:

1. CARRIER FREQUENCY DETECTION:
   - Use STFT to create time-frequency map
   - Peak in frequency domain at each time frame reveals carrier
   - Frequency stability indicates coherent vs. agile radar
   - Hopping radars show frequency jumps between frames
   
2. PRI EXTRACTION:
   - Analyze pulse envelope via lowpass filtering
   - Compute autocorrelation of envelope
   - PRI appears as peak in autocorrelation
   - Constant vs. varying PRI visible in autocorrelation pattern
   
3. PULSE WIDTH MEASUREMENT:
   - Wavelet transform detects pulse edges (energy concentrations)
   - Pulse duration = time between rising and falling edges
   - Shorter pulses → higher frequency content
   - Longer pulses → better energy concentration
   
4. MODULATION DETECTION:
   - LFM (Chirp): Linear frequency sweep visible in STFT spectrogram
   - PSK/FSK: Phase/frequency transitions at pulse edges
   - BPSK: Binary phase shifts (180°) between pulses
   - Unmodulated: Flat frequency response
   
FEATURE MAPPING TO RADAR BEHAVIOR:

Stable Carrier + Constant PRI + Short Pulse + No Modulation
  → Early warning search radar (simple, long-range)

Hopping Frequency + Jittered PRI + Medium Pulse + LFM Chirp
  → Modern air defense radar (anti-jamming)

Stable Carrier + Fast PRI Changes + Ultra-short Pulse + PSK
  → Fire control/SAM guidance radar (precision)

Multiple Frequencies + CPI Structure + Phase Coherence
  → Radar with frequency hopping within CPI
"""

import numpy as np
from typing import Tuple, Dict, List, Optional
from scipy import signal, stats
from scipy.fftpack import fft, fftfreq
import warnings
from heartbeat import heartbeat


class CarrierFrequencyEstimator:
    """
    Estimate carrier frequency from received signal using multiple methods.
    
    PHYSICAL BASIS:
    - Radar signals are narrowband (modulation BW << carrier freq)
    - Carrier appears as peak in power spectral density
    - Moving average or STFT shows carrier over time
    """
    
    def __init__(self, signal_data: np.ndarray, sampling_rate: float):
        """
        Initialize estimator.
        
        Args:
            signal_data: Complex baseband or RF signal
            sampling_rate: ADC sampling rate (Hz)
        """
        self.signal = signal_data
        self.fs = sampling_rate
        self.nyquist = sampling_rate / 2
    
    def fft_method(self, window_length: Optional[int] = None) -> Tuple[float, float, np.ndarray]:
        """
        Estimate carrier frequency via FFT.
        
        Method: Compute FFT, find peak in magnitude spectrum
        Assumes signal is narrowband (energy concentrated around carrier)
        
        Args:
            window_length: Window size for FFT (None = full signal)
        
        Returns:
            (carrier_freq, confidence, fft_magnitude)
        
        where confidence = (peak power) / (total noise power)
        """
        if window_length is None:
            window_length = len(self.signal)
        else:
            window_length = min(window_length, len(self.signal))
        
        # Apply Hamming window to reduce spectral leakage
        window = np.hamming(window_length)
        windowed = self.signal[:window_length] * window
        
        # Compute FFT
        fft_result = np.fft.fft(windowed, n=2**int(np.ceil(np.log2(window_length))))
        magnitude = np.abs(fft_result)
        freq = np.fft.fftfreq(len(fft_result), 1/self.fs)
        
        # For complex signals, only look at positive frequencies
        pos_freq_idx = freq >= 0
        pos_freqs = freq[pos_freq_idx]
        pos_mags = magnitude[pos_freq_idx]
        
        # Find peak in positive frequencies
        peak_idx = np.argmax(pos_mags)
        carrier_freq = pos_freqs[peak_idx]
        
        # Confidence: power ratio (peak vs. noise floor)
        peak_power = pos_mags[peak_idx]
        noise_floor = np.median(magnitude)
        confidence = peak_power / (noise_floor + 1e-10)
        
        return carrier_freq, confidence, magnitude
    
    def welch_method(self, nperseg: int = 1024) -> Tuple[float, float]:
        """
        Welch's method for power spectral density.
        
        Method: Average periodograms of overlapping windows
        More robust than raw FFT for noisy signals
        
        Advantage: Better noise floor estimation
        Use when: Signal has significant noise
        
        Args:
            nperseg: Length of each segment
        
        Returns:
            (carrier_freq, confidence)
        """
        # Compute Welch PSD
        frequencies, psd = signal.welch(self.signal, fs=self.fs, nperseg=nperseg)
        
        # Find peak
        peak_idx = np.argmax(psd)
        carrier_freq = frequencies[peak_idx]
        
        # Confidence: Signal-to-Noise Ratio
        peak_power = psd[peak_idx]
        noise_floor = np.median(psd)
        confidence = peak_power / (noise_floor + 1e-10)
        
        return carrier_freq, confidence
    
    def stft_method(self, nperseg: int = 512) -> Tuple[float, np.ndarray, np.ndarray, np.ndarray]:
        """
        STFT-based carrier tracking over time.
        
        Method: Compute STFT, track peak frequency in each time frame
        Reveals frequency hopping, chirping, or frequency stability
        
        Physical interpretation:
        - Stable peak → constant carrier (no frequency agility)
        - Discontinuous jumps → frequency hopping
        - Continuous sweep → LFM modulation or frequency drift
        
        Args:
            nperseg: Window length for STFT
        
        Returns:
            (mean_carrier, frequencies, times, spectrogram)
        """
        frequencies, times, Sxx = signal.stft(self.signal, fs=self.fs, nperseg=nperseg)
        
        # Find peak frequency in each time frame
        peak_freqs = frequencies[np.argmax(np.abs(Sxx), axis=0)]
        
        # Average carrier frequency
        mean_carrier = np.mean(peak_freqs)
        
        return mean_carrier, frequencies, times, np.abs(Sxx)
    
    def phase_unwrapping_method(self) -> Tuple[float, float]:
        """
        Phase-based frequency estimation via unwrapped phase derivative.
        
        Physical basis:
        - Phase of complex signal: φ(t) = 2π·f_c·t + modulation
        - Derivative of phase: dφ/dt = 2π·f_c + modulation_rate
        - For narrowband signal, dominant component is carrier
        
        Advantage: Highly accurate for long observations
        Use when: Long coherent observation available
        
        Returns:
            (carrier_freq, phase_coherence)
        """
        # Compute analytic signal (complex envelope)
        # If signal is complex, use it directly; if real, use Hilbert transform
        if np.iscomplexobj(self.signal):
            analytic = self.signal
        else:
            analytic = signal.hilbert(self.signal)
        
        # Unwrap phase
        phase = np.unwrap(np.angle(analytic))
        
        # Linear fit to phase (least squares)
        t = np.arange(len(phase)) / self.fs
        coeffs = np.polyfit(t, phase, 1)
        
        carrier_freq = coeffs[0] / (2 * np.pi)  # Derivative of phase = 2π·f
        
        # Fit residual = phase coherence (lower = better fit)
        fitted_phase = np.polyval(coeffs, t)
        residual = np.sum((phase - fitted_phase)**2)
        max_phase = np.max(np.abs(phase))
        coherence = 1 - (residual / (max_phase**2 + 1e-10))
        
        return carrier_freq, coherence


class PRIExtractor:
    """
    Extract Pulse Repetition Interval (PRI) from radar signal.
    
    PHYSICAL BASIS:
    - Radar pulses repeat at regular intervals (PRI = Pulse Repetition Interval)
    - Pulse envelope has peaks at transmission times
    - Autocorrelation of envelope shows periodicity at PRI
    - Variations in PRI visible as broadening in autocorrelation
    
    METHODS:
    1. Envelope Autocorrelation: Peak shows most common PRI
    2. Peak Detection: Direct detection of pulse times
    3. Periodogram: Shows PRI as frequency = 1/PRI
    """
    
    def __init__(self, signal_data: np.ndarray, sampling_rate: float):
        """
        Initialize PRI extractor.
        
        Args:
            signal_data: Complex signal or envelope
            sampling_rate: ADC sampling rate (Hz)
        """
        self.signal = signal_data
        self.fs = sampling_rate
    
    def envelope_autocorrelation(self, max_pri_time: float = 1e-3) -> Tuple[np.ndarray, np.ndarray, float]:
        """
        Extract PRI via autocorrelation of signal envelope.
        
        Physical interpretation:
        - |signal(t)| = envelope (pulse amplitudes)
        - Autocorr(envelope)[lag] = sum(envelope[n]·envelope[n+lag])
        - First peak (after lag=0) indicates PRI
        
        Process:
        1. Compute signal magnitude (envelope)
        2. Autocorrelate envelope
        3. Find peaks in autocorrelation
        4. First peak lag = PRI (in samples)
        
        Args:
            max_pri_time: Maximum expected PRI in seconds
        
        """
        # Emit heartbeat
        heartbeat.emit("SignalAnalysis", "EXTRACTING_PRI", {"max_pri": max_pri_time})
        
        # Compute envelope
        envelope = np.abs(self.signal)
        
        # Normalize
        envelope = (envelope - np.mean(envelope)) / (np.std(envelope) + 1e-10)
        
        # Autocorrelation
        autocorr = np.correlate(envelope, envelope, mode='full')
        autocorr = autocorr / np.max(autocorr)
        
        # Lags in time
        max_lag_samples = int(max_pri_time * self.fs)
        center = len(autocorr) // 2
        autocorr = autocorr[center:center + max_lag_samples]
        lags = np.arange(len(autocorr)) / self.fs
        
        # Find first peak after lag=0 (skip first few samples)
        min_lag_samples = int(10e-6 * self.fs)  # Minimum 10 µs PRI
        peak_region = autocorr[min_lag_samples:]
        
        if len(peak_region) > 0:
            first_peak_idx = np.argmax(peak_region) + min_lag_samples
            pri_samples = first_peak_idx
            pri_value = pri_samples / self.fs
        else:
            pri_value = 0
            pri_samples = 0
        
        return autocorr, lags, pri_value
    
    def peak_detection(self, threshold_factor: float = 2.0) -> Tuple[np.ndarray, np.ndarray, float]:
        """
        Extract PRI by detecting pulse peaks in envelope.
        
        Physical interpretation:
        - Pulse peaks occur at transmission times
        - Spacing between peaks = PRI
        - Constant spacing → regular PRI
        - Varying spacing → PRI jitter/stagger
        
        Process:
        1. Compute envelope
        2. Apply threshold (mean + k·std)
        3. Find peaks above threshold
        4. Calculate spacing between peaks
        
        Args:
            threshold_factor: Multiplier for threshold (k in mean + k·std)
        
        Returns:
            (pulse_times, peak_values, mean_pri)
        """
        # Envelope
        envelope = np.abs(self.signal)
        
        # Threshold
        mean_env = np.mean(envelope)
        std_env = np.std(envelope)
        threshold = mean_env + threshold_factor * std_env
        
        # Find points above threshold
        above_threshold = envelope > threshold
        
        # Detect peaks (local maxima in above-threshold regions)
        peaks = []
        peak_values = []
        
        for i in range(1, len(envelope) - 1):
            if above_threshold[i] and envelope[i] > envelope[i-1] and envelope[i] > envelope[i+1]:
                peaks.append(i)
                peak_values.append(envelope[i])
        
        # Calculate spacing between peaks
        peaks = np.array(peaks)
        peak_times = peaks / self.fs
        
        if len(peaks) > 1:
            pri_samples = np.diff(peaks)
            mean_pri = np.mean(pri_samples) / self.fs
            pri_std = np.std(pri_samples) / self.fs
        else:
            mean_pri = 0
            pri_std = 0
        
        return peak_times, np.array(peak_values), mean_pri
    
    def periodogram_method(self) -> Tuple[np.ndarray, np.ndarray, float]:
        """
        Extract PRI via periodogram of pulse times.
        
        Physical interpretation:
        - If pulses at times t_n with spacing PRI
        - Periodogram has peak at frequency = 1/PRI
        - This is the PRF (Pulse Repetition Frequency)
        
        Process:
        1. Detect pulse times
        2. Compute periodogram of pulse times (not signal)
        3. Convert peak frequency to PRI
        
        Returns:
            (frequencies, power, pri_value)
        """
        # Get pulse times
        peak_times, _, _ = self.peak_detection()
        
        if len(peak_times) < 3:
            return np.array([]), np.array([]), 0
        
        # Create sparse pulse train (only used for analysis)
        # Avoid creating massive arrays for long durations
        max_time = np.max(peak_times)
        if max_time * self.fs > 1e6: # Limit to 1M samples for safety
            # If too long, work on a subset or downsample
            # For PRI, we can just use the intervals directly
            pass 
        
        # Robust Welch periodogram on the intervals between peaks
        pri_samples = np.diff(peak_times)
        if len(pri_samples) > 0:
            # PRF is 1/mean_pri
            mean_pri = np.mean(pri_samples)
            pri_value = mean_pri
            # For the periodogram return, we'll provide a simplified one 
            # or skip the large array creation if not needed.
            # Fix: only create pulse train for short segments
            duration_to_model = min(max_time, 1000 / (1/mean_pri + 1e-10)) # Max 1000 pulses
            num_samples = int(duration_to_model * self.fs) + 1
            if num_samples > 1e6:
                num_samples = 1_000_000
                duration_to_model = num_samples / self.fs
            
            pulse_train = np.zeros(num_samples)
            valid_peaks = peak_times[peak_times <= duration_to_model]
            pulse_indices = (valid_peaks * self.fs).astype(int)
            pulse_train[pulse_indices] = 1
            
            frequencies, power = signal.welch(pulse_train, fs=self.fs, nperseg=min(len(pulse_train)//2, 4096))
        else:
            return np.array([]), np.array([]), 0
        
        # Find peak (excluding DC)
        power_copy = power.copy()
        power_copy[0] = 0  # Ignore DC component
        
        if np.max(power_copy) > 0:
            prf_idx = np.argmax(power_copy)
            prf = frequencies[prf_idx]
            pri_value = 1 / (prf + 1e-10) if prf > 0 else 0
        else:
            pri_value = 0
        
        return frequencies, power, pri_value
    
    def pri_variation_analysis(self) -> Dict[str, float]:
        """
        Analyze PRI variation (jitter, stagger, dithering).
        
        Physical interpretation:
        - Constant PRI: Standard staggered pulse radar
        - Jittered PRI: Random ±% variation, visible as broadening
        - Staggered PRI: 2-3 discrete values, visible as multiple peaks
        - Dithered PRI: Smooth variation, visible as continuous broadening
        
        Returns:
            Dictionary with statistics:
            - 'mean_pri': Mean PRI
            - 'std_pri': Standard deviation
            - 'cv' (coefficient of variation) = std/mean
            - 'min_pri', 'max_pri': Range
            - 'is_jittered': True if std > 0.5% of mean
            - 'is_staggered': True if bimodal distribution detected
        """
        peak_times, _, _ = self.peak_detection()
        
        if len(peak_times) < 2:
            return {}
        
        # PRI samples
        pri_samples = np.diff(peak_times)
        
        mean_pri = np.mean(pri_samples)
        std_pri = np.std(pri_samples)
        cv = std_pri / (mean_pri + 1e-10)  # Coefficient of variation
        
        # Detect jitter vs. stagger
        # Jitter: smooth distribution around mean
        # Stagger: multiple discrete values
        
        # Bimodality test (simplified)
        hist, edges = np.histogram(pri_samples, bins=10)
        num_peaks = len([i for i in range(1, len(hist)-1) if hist[i] > hist[i-1] and hist[i] > hist[i+1]])
        
        is_jittered = cv > 0.005  # >0.5% variation
        is_staggered = num_peaks >= 2  # Multiple modes
        
        return {
            'mean_pri': mean_pri,
            'std_pri': std_pri,
            'coefficient_of_variation': cv,
            'min_pri': np.min(pri_samples),
            'max_pri': np.max(pri_samples),
            'is_jittered': is_jittered,
            'is_staggered': is_staggered,
            'num_pulses': len(pri_samples) + 1,
        }


class PulseWidthEstimator:
    """
    Measure pulse width (pulse duration) using multiple techniques.
    
    PHYSICAL BASIS:
    - Pulse width τ determines range resolution: ΔR = c·τ/2
    - Short pulse → better resolution but less energy
    - Pulse edges can be detected via energy concentration
    - Wavelet transform sensitive to edges (fast transitions)
    
    METHODS:
    1. -3dB Point Method: Measure width at half-power points
    2. Envelope Peak Method: Find rising/falling edges
    3. Energy Centroid Method: Center of mass of pulse energy
    """
    
    def __init__(self, signal_data: np.ndarray, sampling_rate: float):
        self.signal = signal_data
        self.fs = sampling_rate
    
    def halfpower_width(self) -> Tuple[float, np.ndarray]:
        """
        Measure pulse width at -3dB points (half-power).
        
        Physical interpretation:
        - Standard definition of pulse width
        - -3dB = 1/√2 of peak power
        - Width measured between rising and falling -3dB crossings
        
        Returns:
            (pulse_width, envelope)
        """
        # Envelope smoothing to handle noise spikes
        if np.iscomplexobj(self.signal):
            envelope = np.abs(self.signal)
        else:
            analytic = signal.hilbert(self.signal)
            envelope = np.abs(analytic)
        
        # Smooth envelope with a small moving average (5 samples)
        # This prevents single noise spikes from setting the threshold too high
        kernel_size = 5
        kernel = np.ones(kernel_size) / kernel_size
        smoothed_envelope = np.convolve(envelope, kernel, mode='same')
        
        # Find peak in smoothed envelope
        peak_idx = np.argmax(smoothed_envelope)
        
        # Estimate peak value more robustly (mean of top 10% in the immediate vicinity)
        vicinity = smoothed_envelope[max(0, peak_idx-20):min(len(envelope), peak_idx+20)]
        peak_value = np.percentile(vicinity, 95) # 95th percentile is robust to single outliers
        
        # -3dB level
        half_power_level = peak_value / np.sqrt(2)
        
        # Find rising edge -3dB crossing (using smoothed envelope for stability)
        rising_idx = peak_idx
        while rising_idx > 0 and smoothed_envelope[rising_idx] > half_power_level:
            rising_idx -= 1
        
        # Find falling edge -3dB crossing
        falling_idx = peak_idx
        while falling_idx < len(smoothed_envelope) - 1 and smoothed_envelope[falling_idx] > half_power_level:
            falling_idx += 1
        
        # Pulse width in time
        pulse_width = (falling_idx - rising_idx) / self.fs
        
        return pulse_width, envelope
    
    def energy_centroid_width(self, percentile: float = 90.0) -> Tuple[float, np.ndarray]:
        """
        Measure pulse width via energy centroid method.
        
        Physical interpretation:
        - Energy is concentrated in pulse duration
        - Calculate center-of-mass of energy
        - Measure span containing specified percentage of energy
        
        Args:
            percentile: Percentage of energy to contain (default 90%)
        
        Returns:
            (pulse_width, envelope)
        """
        envelope = np.abs(self.signal)
        
        # Energy = intensity²
        energy = envelope**2
        energy = energy / np.sum(energy)  # Normalize
        
        # Cumulative energy
        cumsum = np.cumsum(energy)
        
        # Find indices containing percentile% of energy
        threshold = percentile / 100
        indices = np.where(cumsum < threshold)[0]
        
        if len(indices) > 1:
            pulse_width = (indices[-1] - indices[0]) / self.fs
        else:
            pulse_width = 0
        
        return pulse_width, envelope
    
    def wavelet_edge_detection(self, wavelet: str = 'db4') -> Tuple[float, np.ndarray, np.ndarray]:
        """
        Detect pulse edges using continuous wavelet transform.
        
        Physical interpretation:
        - Wavelet responsive to sharp transitions (edges)
        - Rising edge → positive wavelet response
        - Falling edge → negative wavelet response
        - Width = time between zero crossings of wavelet coefficients
        
        Wavelet choice:
        - 'db4': Daubechies (good edge detection)
        - 'morlet': Morlet (good time-frequency localization)
        - 'mexh': Mexican Hat (bipolar, good for edges)
        
        Args:
            wavelet: Wavelet family name
        
        Returns:
            (pulse_width, wavelet_coefficients, scales)
        """
        from scipy import signal as sp_signal
        
        # Normalize signal
        sig = np.real(self.signal)
        sig = (sig - np.mean(sig)) / (np.std(sig) + 1e-10)
        
        # Continuous wavelet transform
        scales = np.arange(1, 128)
        coefficients = sp_signal.morlet2(sig, scales)
        
        # Find scale with maximum energy (corresponds to pulse width)
        max_scale_idx = np.argmax(np.sum(np.abs(coefficients), axis=1))
        
        # Pulse width related to scale
        # Rough approximation: pulse_width ≈ scale / frequency_resolution
        pulse_width = (scales[max_scale_idx] / self.fs) * 4  # Empirical factor
        
        return pulse_width, coefficients, scales


class ModulationDetector:
    """
    Detect and classify radar modulation types.
    
    MODULATION TYPES & DETECTION:
    
    1. UNMODULATED (CW)
       - Constant frequency, constant amplitude
       - STFT: Single bright line
       - Phase: Linear
       - Spectrum: Single peak
       
    2. LFM CHIRP (Linear Frequency Modulation)
       - Frequency sweeps linearly
       - STFT: Diagonal line (frequency changes linearly with time)
       - Instantaneous frequency: dφ/dt = linear
       - Spectrum: Broad (entire chirp bandwidth)
       - Feature: Chirp rate = bandwidth / duration
       
    3. PSK (Phase Shift Keying)
       - Phase changes at symbol boundaries
       - STFT: Interruptions at phase transitions
       - Phase: Abrupt jumps (180° for BPSK)
       - Spectrum: Wider than unmodulated
       
    4. FSK (Frequency Shift Keying)
       - Frequency changes between discrete values
       - STFT: Multiple horizontal lines
       - Phase: Discontinuous
       - Spectrum: Multiple peaks
       
    5. AM (Amplitude Modulation)
       - Amplitude varies with time
       - STFT: Constant frequency, varying intensity
       - Envelope: Modulated sinusoid
       - Spectrum: Carrier + sidebands
    """
    
    def __init__(self, signal_data: np.ndarray, sampling_rate: float):
        self.signal = signal_data
        self.fs = sampling_rate
    
    def instantaneous_frequency(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute instantaneous frequency from phase.
        
        Physical basis:
        - f_inst(t) = (1/2π) · dφ/dt
        - Constant → unmodulated
        - Linear change → LFM
        - Jumps → FSK/PSK
        
        Returns:
            (times, frequencies)
        """
        # Analytic signal
        if np.iscomplexobj(self.signal):
            analytic = self.signal
        else:
            analytic = signal.hilbert(self.signal)
        
        # Unwrapped phase
        phase = np.unwrap(np.angle(analytic))
        
        # Derivative of phase
        dphase = np.diff(phase)
        
        # Instantaneous frequency
        inst_freq = dphase * self.fs / (2 * np.pi)
        
        times = np.arange(len(inst_freq)) / self.fs
        
        return times, inst_freq
    
    def instantaneous_amplitude(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute instantaneous amplitude (envelope).
        
        Detects AM modulation and pulse structure.
        
        Returns:
            (times, amplitudes)
        """
        if np.iscomplexobj(self.signal):
            analytic = self.signal
        else:
            analytic = signal.hilbert(self.signal)
        amplitude = np.abs(analytic)
        times = np.arange(len(amplitude)) / self.fs
        
        return times, amplitude
    
    def chirp_detection(self, stft_nperseg: int = 512) -> Tuple[bool, float, float]:
        """
        Detect LFM chirp modulation.
        
        Physical interpretation:
        - LFM: frequency sweeps from f1 to f2 over duration τ
        - Chirp rate = (f2 - f1) / τ
        - STFT shows diagonal line pattern
        - Time-frequency energy follows frequency change
        
        Detection method:
        1. Compute STFT
        2. Find peak frequency in each time frame
        3. Check if frequency changes linearly
        
        Returns:
            (is_chirp, chirp_rate, confidence)
        
        where:
            - chirp_rate in Hz/second
            - confidence = linearity of frequency sweep (0-1)
        """
        frequencies, times, Sxx = signal.stft(self.signal, fs=self.fs, nperseg=stft_nperseg)
        
        # Track peak frequency over time
        peak_freqs = frequencies[np.argmax(np.abs(Sxx), axis=0)]
        
        # Fit line to frequency trajectory
        time_indices = np.arange(len(peak_freqs))
        coeffs = np.polyfit(time_indices, peak_freqs, 1)
        chirp_rate = coeffs[0] * self.fs  # Convert to Hz/second
        
        # Check if fit is linear (low residual)
        fitted_freqs = np.polyval(coeffs, time_indices)
        residual = np.sum((peak_freqs - fitted_freqs)**2)
        max_var = np.max(peak_freqs) - np.min(peak_freqs)
        
        # Confidence: inverse of relative error
        linearity = 1 - (residual / (max_var**2 + 1e-10))
        linearity = np.clip(linearity, 0, 1)
        
        # Chirp if: rate > threshold (100 Hz/s typical) and linear
        is_chirp = (np.abs(chirp_rate) > 100) and (linearity > 0.7)
        
        return is_chirp, chirp_rate, linearity
    
    def phase_shift_detection(self) -> Tuple[bool, List[float], float]:
        """
        Detect phase shift keying (PSK/BPSK).
        
        Physical interpretation:
        - PSK: Phase changes abruptly at symbol boundaries
        - BPSK: 180° phase shifts
        - Characteristic: Phase discontinuities
        
        Detection method:
        1. Compute unwrapped phase
        2. Find large phase jumps (discontinuities)
        3. Count and measure jumps
        
        Returns:
            (is_psk, jump_magnitudes, confidence)
        """
        # Phase
        if np.iscomplexobj(self.signal):
            analytic = self.signal
        else:
            analytic = signal.hilbert(self.signal)
        phase = np.angle(analytic)
        
        # Unwrap phase (modulo 2π)
        phase_wrapped = np.angle(analytic)
        
        # Compute phase differences
        phase_diff = np.diff(phase_wrapped)
        
        # Detect phase jumps (wrapping around ±π)
        large_jumps = np.abs(phase_diff) > np.pi * 0.5
        
        # Get jump magnitudes
        jump_mags = np.abs(phase_diff[large_jumps])
        
        # PSK has jumps around π (for BPSK)
        is_bpsk = np.any(np.abs(jump_mags - np.pi) < 0.5)
        
        # Confidence should be based on jump frequency relative to pulse density
        # or just the presence of clear jumps.
        # Improvement: Confidence based on the consistency of jump magnitudes
        if len(jump_mags) > 2:
            jump_std = np.std(jump_mags)
            confidence = 1.0 / (1.0 + jump_std) # Higher confidence if all jumps are similar size (e.g. all 180°)
        else:
            confidence = 0.1
            
        is_psk = len(jump_mags) > 5 and confidence > 0.5
        
        return is_psk, jump_mags.tolist(), confidence
    
    def modulation_classification(self, stft_nperseg: int = 512) -> Dict[str, float]:
        """
        Comprehensive modulation classification.
        
        Returns dictionary with confidence scores for each modulation type:
        - 'unmodulated': No frequency or phase variation
        - 'lfm': Linear frequency modulation (chirp)
        - 'psk': Phase shift keying
        - 'fsk': Frequency shift keying
        - 'am': Amplitude modulation
        
        Returns:
            Dictionary of modulation scores (0-1 confidence)
        """
        scores = {}
        
        # Test for LFM
        is_chirp, chirp_rate, linearity = self.chirp_detection(stft_nperseg)
        scores['lfm'] = linearity if is_chirp else 0.1
        
        # Test for PSK/Phase modulation
        is_psk, _, psk_conf = self.phase_shift_detection()
        scores['psk'] = psk_conf if is_psk else 0.1
        
        # Test for unmodulated (constant frequency, constant amplitude)
        times_f, inst_freqs = self.instantaneous_frequency()
        freq_std = np.std(inst_freqs) / (np.mean(np.abs(inst_freqs)) + 1e-10)
        
        times_a, amplitudes = self.instantaneous_amplitude()
        amp_std = np.std(amplitudes) / (np.mean(amplitudes) + 1e-10)
        
        # Low variation = unmodulated
        if freq_std < 0.01 and amp_std < 0.1:
            scores['unmodulated'] = 0.9
        else:
            scores['unmodulated'] = freq_std
        
        # FSK detection: multiple discrete frequencies
        # (Simplified: check if frequency has multiple modes)
        hist, edges = np.histogram(inst_freqs, bins=20)
        num_modes = len([i for i in range(1, len(hist)-1) if hist[i] > hist[i-1] and hist[i] > hist[i+1]])
        scores['fsk'] = min(1.0, num_modes / 3) if num_modes > 1 else 0.1
        
        # AM detection: significant amplitude variation
        scores['am'] = min(1.0, amp_std) if amp_std > 0.1 else 0.1
        
        # Normalize to sum = 1
        total = sum(scores.values())
        scores = {k: v/total for k, v in scores.items()}
        
        return scores
