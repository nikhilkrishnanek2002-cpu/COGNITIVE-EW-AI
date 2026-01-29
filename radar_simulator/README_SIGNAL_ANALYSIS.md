"""
RADAR SIGNAL ANALYSIS - README
═════════════════════════════════════════════════════════════════════

Comprehensive radar signal feature extraction using STFT and wavelet transforms.

QUICK START
════════════════════════════════════════════════════════════════════

1. Basic Carrier Frequency Extraction:
   ────────────────────────────────────
   
   from signal_analysis import CarrierFrequencyEstimator
   import numpy as np
   
   # Your radar signal
   signal = np.array(...)  # Complex baseband signal
   fs = 1e9                # Sampling rate (Hz)
   
   # Estimate carrier frequency
   estimator = CarrierFrequencyEstimator(signal, fs)
   carrier_freq, confidence, magnitude = estimator.fft_method()
   
   print(f"Carrier: {carrier_freq/1e9:.4f} GHz")
   print(f"Confidence: {confidence:.2f}")


2. Extract PRI (Pulse Repetition Interval):
   ───────────────────────────────────────
   
   from signal_analysis import PRIExtractor
   
   extractor = PRIExtractor(signal, fs)
   
   # Method 1: Autocorrelation (most robust)
   autocorr, lags, pri = extractor.envelope_autocorrelation()
   print(f"PRI: {pri*1e6:.2f} µs")
   
   # Method 2: Detect PRI variations (ECCM)
   var_stats = extractor.pri_variation_analysis()
   if var_stats['is_jittered']:
       print("Anti-jamming radar (PRI jitter detected)")
   elif var_stats['is_staggered']:
       print("Anti-clutter radar (staggered PRIs)")


3. Measure Pulse Width:
   ──────────────────
   
   from signal_analysis import PulseWidthEstimator
   
   pw_estimator = PulseWidthEstimator(signal, fs)
   pulse_width, envelope = pw_estimator.halfpower_width()
   
   # Calculate range resolution
   c = 3e8  # Speed of light
   range_resolution = (c * pulse_width) / 2
   print(f"Pulse width: {pulse_width*1e6:.2f} µs")
   print(f"Range resolution: {range_resolution:.1f} meters")


4. Classify Modulation Type:
   ─────────────────────────
   
   from signal_analysis import ModulationDetector
   
   detector = ModulationDetector(signal, fs)
   
   # Comprehensive classification
   scores = detector.modulation_classification()
   print("Modulation Scores:")
   for mod_type, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
       print(f"  {mod_type}: {score:.3f}")
   
   # Detect specific modulations
   is_chirp, chirp_rate, linearity = detector.chirp_detection()
   if is_chirp:
       print(f"LFM Chirp detected: {chirp_rate/1e9:.2f} GHz/sec")
   
   is_psk, jumps, confidence = detector.phase_shift_detection()
   if is_psk:
       print(f"PSK detected: {len(jumps)} phase transitions")


FILE STRUCTURE
════════════════════════════════════════════════════════════════════

signal_analysis.py (800+ lines)
├── Class: CarrierFrequencyEstimator
│   ├── fft_method()                - Fast FFT-based detection
│   ├── welch_method()              - Robust noise handling
│   ├── stft_method()               - Tracks frequency over time
│   └── phase_unwrapping_method()   - Ultra-accurate phase-based
│
├── Class: PRIExtractor
│   ├── envelope_autocorrelation()  - Detects periodicity
│   ├── peak_detection()            - Direct pulse timing
│   ├── periodogram_method()        - Frequency-domain analysis
│   └── pri_variation_analysis()    - Classify ECCM techniques
│
├── Class: PulseWidthEstimator
│   ├── halfpower_width()           - Standard -3dB method
│   ├── energy_centroid_width()     - Energy-based approach
│   └── wavelet_edge_detection()    - Transient-sensitive
│
└── Class: ModulationDetector
    ├── instantaneous_frequency()   - Extracts frequency trajectory
    ├── instantaneous_amplitude()   - Envelope extraction
    ├── chirp_detection()           - Identifies LFM modulation
    ├── phase_shift_detection()     - Finds PSK/BPSK
    └── modulation_classification() - Multi-type confidence scoring


EXAMPLE SCRIPTS
════════════════════════════════════════════════════════════════════

1. example_carrier_frequency.py (280 lines)
   ─────────────────────────────────────────
   Demonstrates carrier frequency extraction for:
   - Non-agile radar (constant carrier)
   - Frequency-hopping radar (multiple discrete frequencies)
   - LFM chirp radar (linear sweep)
   
   Run: python example_carrier_frequency.py
   Output: STFT spectrograms showing frequency behavior

2. example_pri_extraction.py (360 lines)
   ──────────────────────────────────────
   Demonstrates PRI extraction and variation analysis:
   - Constant PRI (vulnerable to detection)
   - Jittered PRI (anti-jamming ECCM)
   - Staggered PRI (anti-clutter technique)
   
   Run: python example_pri_extraction.py
   Output: Autocorrelation and PRI-over-time plots

3. example_modulation_detection.py (300 lines)
   ───────────────────────────────────────────
   Demonstrates modulation classification:
   - Unmodulated CW radar
   - LFM chirp (pulse compression)
   - PSK/BPSK modulation (phase shifts)
   
   Run: python example_modulation_detection.py
   Output: Spectrogram and instantaneous frequency plots

4. example_complete_analysis.py (500+ lines)
   ────────────────────────────────────────────
   Complete end-to-end analysis workflow:
   - Generate unknown radar signals
   - Extract all parameters
   - Classify radar type
   - Compare with ground truth
   
   Run: python example_complete_analysis.py
   Output: Comprehensive identification report

5. test_signal_analysis.py (200 lines)
   ────────────────────────────────────
   Verification test with synthetic signals:
   - Tests all four feature extraction classes
   - Validates accuracy against known parameters
   - Demonstrates proper usage
   
   Run: python test_signal_analysis.py
   Output: Test pass/fail summary


PHYSICAL BASIS & INTERPRETATION
════════════════════════════════════════════════════════════════════

CARRIER FREQUENCY tells you:
──────────────────────────────
✓ Stable frequency              → Non-agile radar (vulnerable)
✓ Multiple discrete frequencies → Frequency hopping (anti-jamming)
✓ Continuous sweep              → LFM chirp (pulse compression)
✓ Rapid random jumps            → Low probability intercept (LPI)

PRI tells you:
──────────────
✓ Constant PRI                  → Simple radar (easy to jam)
✓ Jittered PRI (±5-10%)         → Anti-jamming ECCM radar
✓ Staggered PRI (discrete vals) → Anti-clutter radar
✓ Variable + dithering          → Modern military radar

PULSE WIDTH tells you:
──────────────────────
✓ Short (0.3-0.5 µs)   → Fire control (high resolution)
✓ Medium (1-2 µs)      → Tracking radar
✓ Long (5-10 µs)       → Search radar (long range)

Range Resolution = c × (pulse width) / 2

MODULATION tells you:
─────────────────────
✓ Unmodulated CW       → Simple surveillance radar
✓ LFM Chirp            → Pulse compression, precision measurement
✓ PSK/BPSK             → SAM guidance, precision radar
✓ FSK                  → Coded identification system
✓ AM                   → Older radar systems


TECHNICAL DETAILS
════════════════════════════════════════════════════════════════════

STFT (Short-Time Fourier Transform):
─────────────────────────────────────
- Provides time-frequency localization
- Reveals how frequency changes over time
- Spectrogram patterns unique to each modulation type
- Window size trade-off: frequency vs. time resolution

Wavelet Transforms:
───────────────────
- Better for transient/edge detection
- Multi-scale time-frequency analysis
- Automatic frequency-scale mapping
- Good for pulse width measurement

Autocorrelation:
────────────────
- Detects periodic components
- Peak lag indicates PRI
- Broad peak → PRI variation (jitter)
- Multiple peaks → staggered PRIs

Phase Unwrapping:
──────────────────
- Removes 2π discontinuities
- Derivative gives instantaneous frequency
- Ultra-accurate for long observations
- Sensitive to phase wrapping errors


PERFORMANCE & ACCURACY
════════════════════════════════════════════════════════════════════

Signal-to-Noise Ratio (SNR) Effects:
─────────────────────────────────────
SNR       Carrier Freq      PRI           Modulation
          Error             Accuracy      Classification
─────────────────────────────────────────────────────
-10 dB    ±200 kHz          ±20%          Poor (<50%)
0 dB      ±50 kHz           ±5%           Fair (50-70%)
+10 dB    ±10 kHz           ±1%           Good (70-90%)
+20 dB    ±1 kHz            ±0.1%         Excellent (>90%)

Signal Length Effects:
──────────────────────
For PRI extraction: Need ≥ 3 pulses minimum
For modulation: Need ≥ 1 full CPI (Coherent Processing Interval)
For stability: Longer signals give better frequency estimates


APPLICATIONS
════════════════════════════════════════════════════════════════════

ESM (Electronic Support Measures):
───────────────────────────────────
- Detect hostile radar transmissions
- Extract parameters for threat assessment
- Use carrier frequency for frequency band identification

ELINT (Electronic Intelligence):
──────────────────────────────────
- Intercept and analyze enemy radar signals
- Classify radar types and capabilities
- Build radar threat library

ECM (Electronic Countermeasures):
──────────────────────────────────
- Generate intelligent jamming signals
- Exploit radar vulnerabilities identified through analysis
- Plan countermeasure strategies

Radar Classification & Identification:
───────────────────────────────────────
- Identify radar type from observed parameters
- Cross-reference with threat database
- Track radar mode changes (search → track)


TROUBLESHOOTING & FAQs
════════════════════════════════════════════════════════════════════

Q: Why is carrier frequency estimated as 0?
A: Check signal sampling rate. Must have fs > 2×carrier_freq (Nyquist theorem)
   Use Welch method if FFT seems wrong.

Q: PRI extraction returns very small value?
A: Signal may not have enough pulses. Need ≥ 3 pulses for autocorrelation.
   Increase signal duration or lower sampling rate.

Q: Modulation scores all ~20% (inconclusive)?
A: Signal too short. Need full CPI for good statistics.
   More pulses = higher confidence. Increase signal length.

Q: FFT shows very broad peak?
A: High noise floor. Use Welch method (averages multiple windows)
   or increase window length for frequency resolution.

Q: PSK detection always fails?
A: Check for phase coherence. PSK requires phase alignment.
   May need to remove phase drift first.

Q: What if signal is real (not complex)?
A: Hilbert transform automatically applied to generate analytic signal.
   Class handles both real and complex inputs.


PARAMETER GUIDE
════════════════════════════════════════════════════════════════════

CarrierFrequencyEstimator:
──────────────────────────
- window_length: FFT window size (larger = better frequency resolution)
- nperseg: Welch window size (typical: 512-2048)

PRIExtractor:
──────────────
- max_pri_time: Maximum expected PRI (default: 1 ms)
- threshold_factor: Peak detection threshold (default: 2.0)

ModulationDetector:
───────────────────
- stft_nperseg: STFT window size (default: 512)
- For LFM: Look for linearity > 0.7 and chirp_rate > 100 Hz/sec
- For PSK: Look for phase jumps near ±π


REFERENCES & EQUATIONS
════════════════════════════════════════════════════════════════════

Range Resolution:
    ΔR = c·τ / 2
    where τ = pulse width, c = speed of light

Unambiguous Range:
    R_max = c·PRI / 2

Doppler Shift:
    Δf = 2v·f_c / c
    where v = target velocity

Time-Bandwidth Product:
    TB = B·τ
    Typical: 10 < TB < 1000

Chirp Rate (LFM):
    Rate = Bandwidth / Pulse Duration

Duty Cycle:
    ω = τ·PRF ≤ 50%  (physical constraint)

Autocorrelation:
    ACF[lag] = Σ signal[n]·signal[n+lag]
    Peak lag = PRI (in samples)


CONTACT & SUPPORT
════════════════════════════════════════════════════════════════════

For usage examples: See example_*.py files
For technical details: See SIGNAL_ANALYSIS_GUIDE.md
For implementation: See signal_analysis.py
For testing: Run test_signal_analysis.py

Performance issues? Try:
1. Reduce signal length (faster computation)
2. Use Welch instead of FFT for noisy signals
3. Adjust window parameters for specific use case
"""

if __name__ == "__main__":
    print(__doc__)
