"""
RADAR SIGNAL ANALYSIS: FEATURE EXTRACTION GUIDE
===============================================

This guide explains how to extract key radar parameters from received signals
using STFT and wavelet transforms. Focuses on PHYSICAL INTERPRETATION of each
feature and what it tells you about the radar's behavior and capabilities.

DOCUMENT STRUCTURE:
1. Theoretical foundation (signal processing basics)
2. Feature extraction methods (how they work)
3. Radar behavior mapping (what features mean)
4. Physical constants and equations
5. Practical tips and troubleshooting
"""

# ==============================================================================
# PART 1: THEORETICAL FOUNDATION
# ==============================================================================

"""
RADAR SIGNAL MODEL
──────────────────

Received radar signal (baseband):
    s(t) = A(t) · exp(j[φ(t) + 2πf_c·t]) + n(t)

where:
    A(t)    = Amplitude (envelope)
    φ(t)    = Modulation phase (LFM, PSK, etc.)
    f_c     = Carrier frequency
    n(t)    = Noise

Key insight: Each component tells us something different about the radar.


1. AMPLITUDE A(t)
─────────────────

Contains information about:
- Pulse envelope (when radar transmits)
- PRI (spacing between pulses)
- Pulse width (duration of each pulse)
- Amplitude modulation (if present)
- Clutter and interference

Extract by: Computing |s(t)| or analytic signal |H(s(t))|


2. PHASE φ(t) + 2πf_c·t
──────────────────────

Carrier component 2πf_c·t:
- Determines frequency detection
- Must unwrap phase to extract: f_inst = (1/2π) · dφ/dt
- Constant phase derivative = constant carrier
- Linear phase change = LFM chirp
- Discontinuous phase = PSK/FSK

Modulation phase φ(t):
- LFM: φ(t) = π·(B/τ)·t² (quadratic for chirp)
- PSK: φ(t) changes abruptly
- Frequency sweep rate dφ/dt determines chirp rate


3. TIME-FREQUENCY STRUCTURE
──────────────────────────

STFT (Short-Time Fourier Transform) reveals:
- How frequency changes over time
- Presence of multiple frequency components
- Bandwidth of signal
- Time-frequency interactions

Spectrogram patterns:
- Horizontal line      → Constant frequency (unmodulated)
- Vertical lines       → Impulsive energy (pulse edges)
- Diagonal line        → Linear frequency sweep (LFM)
- Multiple horizontal  → Frequency hopping or FSK
- Broadband blur       → Wideband noise or jamming


WAVELET TRANSFORMS
──────────────────

Wavelets detect:
- Sharp transitions (pulse edges)
- Scale-dependent features (pulse width)
- Transient energy concentrations

Advantages over STFT:
- Better time-localization for short transients
- Automatic scale-frequency mapping
- No window size trade-off
- Good for edge detection


PHYSICAL TIME SCALES
────────────────────

Different phenomena occur at different time scales:

Nanosecond (10⁻⁹ s):     Pulse modulation, LFM rate
Microsecond (10⁻⁶ s):    Pulse width, pulse envelope
10 microseconds (10⁻⁵ s): PRI (Pulse Repetition Interval)
Millisecond (10⁻³ s):    CPI duration, frequency hopping
Second (1 s):            Long-term radar behavior

Feature extraction must use STFT/wavelet windows matched to these scales.
"""


# ==============================================================================
# PART 2: FEATURE EXTRACTION METHODS
# ==============================================================================

"""
METHOD 1: CARRIER FREQUENCY DETECTION
═════════════════════════════════════

GOAL: Find the center frequency of the radar signal

PHYSICAL BASIS:
- Radar is narrowband: BW << f_c (typically 100 MHz << 10 GHz)
- Energy concentrated in narrow band around carrier
- Can be found as peak in power spectral density (PSD)

THREE APPROACHES:

A) FFT-BASED (Fast Fourier Transform)
─────────────────────────────────────

Process:
1. Compute FFT of received signal
2. Find magnitude peak
3. Peak frequency = carrier frequency

Advantages:
- Fast (O(N log N))
- Straightforward
- Works for moderate SNR

Limitations:
- Spectral leakage (window function helps)
- Poor frequency resolution for short signals
- Vulnerable to off-center noise

Use when:
- Need quick answer
- SNR > 0 dB (signal stronger than noise)
- Signal length > 100 μs

Window functions (reduce leakage):
- Rectangular: No windowing, maximum leakage
- Hamming: -43 dB side lobes
- Hann: -32 dB side lobes
- Blackman: -58 dB side lobes


B) WELCH'S METHOD (Averaged Periodogram)
───────────────────────────────────────

Process:
1. Divide signal into overlapping segments
2. Compute FFT of each segment
3. Average power spectra

Advantages:
- More robust to noise (averaging effect)
- Better noise floor estimation
- Reduced variance

Disadvantages:
- Slower than raw FFT
- Reduced frequency resolution (resolution = fs/N_segments)

Use when:
- Noisy signal (SNR < 3 dB)
- Need reliable noise floor
- Have sufficient signal length


C) STFT METHOD (Short-Time Fourier Transform)
──────────────────────────────────────────────

Process:
1. Apply sliding window to signal
2. Compute FFT in each window
3. Track frequency peak over time
4. Average or plot frequency trajectory

Advantages:
- Reveals frequency changes over time
- Detects frequency hopping
- Shows frequency stability

Mathematical form:
    STFT(t, f) = ∫ s(τ) · w(τ-t) · exp(-j2πfτ) dτ
    
where w(τ) is window function

Use when:
- Signal has time-varying frequency
- Need to detect hopping
- Interested in frequency stability


D) PHASE UNWRAPPING METHOD
────────────────────────────

Process:
1. Compute analytic signal: s_a(t) = s(t) + jH(s(t))
   where H is Hilbert transform
2. Extract phase: φ(t) = arg(s_a(t))
3. Unwrap phase (remove 2π discontinuities)
4. Fit line to phase: φ(t) = φ_0 + 2πf_c·t
5. Carrier frequency = slope / 2π

Advantages:
- Extremely accurate for coherent signals
- Works even with noise
- Gives phase coherence metric

Disadvantages:
- Requires long observation
- Sensitive to phase wrapping
- Computationally intensive

Use when:
- Need highest accuracy
- Have long coherent observation (> 1 ms)
- Signal is mostly coherent (low scattering)


ACCURACY COMPARISON (typical SNR = 10 dB):
───────────────────────────────────────────
FFT:            ±100 kHz (depends on window length)
Welch:          ±50 kHz
STFT:           ±20 kHz (per-frame)
Phase method:   ±5 kHz

Feature: Frequency Stability
───────────────────────────────
Deviation of carrier over time reveals radar type:
- Std dev < 100 kHz  → Frequency-locked oscillator (non-agile)
- Std dev 100k-10M   → Frequency hopping
- Std dev > 50 MHz   → LFM or chaotic hopping


═══════════════════════════════════════════════════════════════════════════════


METHOD 2: PRI EXTRACTION (Pulse Repetition Interval)
════════════════════════════════════════════════════

GOAL: Find spacing between radar pulses

PHYSICAL BASIS:
- Radar transmits pulses at regular intervals
- PRI = 1/PRF (PRF = Pulse Repetition Frequency)
- Determines unambiguous range: R_max = c·PRI/2
- Variation in PRI is anti-jamming technique

THREE APPROACHES:

A) ENVELOPE AUTOCORRELATION
────────────────────────────

Process:
1. Compute envelope: env(t) = |analytic_signal(t)|
2. Normalize: env_norm = (env - mean) / std
3. Autocorrelate: ACF[lag] = Σ env[n]·env[n+lag]
4. Find first peak after lag=0
5. Peak lag (in samples) / fs = PRI

Mathematical:
    ACF[m] = (1/N) Σ_{n=0}^{N-1} env[n] · env[n+m]

Advantages:
- Works even with noisy pulses
- Robust to pulse shape variation
- Detects multiple PRI values (staggered)
- Gives good confidence metric

Disadvantages:
- Requires good envelope estimation
- May miss weak pulses
- Resolution limited by window length

Use when:
- Unknown PRI range
- Noisy signal
- Want to detect PRI variations


KEY INSIGHT: Autocorrelation characteristics reveal PRI structure:
─────────────────────────────────────────────────────────────────
Sharp peak          → Constant PRI (coherent radar)
Broad peak          → PRI jitter (anti-jamming)
Multiple peaks      → Staggered PRIs (anti-clutter)
Very broad          → No PRI structure (noise)


B) PEAK DETECTION
─────────────────

Process:
1. Compute envelope env(t) = |s(t)|
2. Find threshold: T = mean(env) + k·std(env)
   where k = 1.5 to 3
3. Find local maxima above threshold
4. Spacing between peaks = PRI

Advantages:
- Direct measurement
- Very fast
- Shows PRI variations clearly
- Can detect weak pulses if threshold chosen well

Disadvantages:
- Sensitive to threshold choice
- May detect false peaks in noise
- Requires good envelope estimation

Implementation:
───────────────
for i in range(1, N-1):
    if env[i] > threshold and env[i] > env[i-1] and env[i] > env[i+1]:
        peaks.append(i)

PRI_samples = diff(peaks)
PRI_seconds = PRI_samples / fs

Threshold selection:
- Too low (k=1)   → False peaks
- Too high (k=5)  → Missed pulses
- Good value: k=2-3 (mean + 2-3 std)


C) PERIODOGRAM METHOD
──────────────────────

Process:
1. Detect pulse times (from peak detection)
2. Create pulse train: p[n] = 1 if pulse, else 0
3. Compute power spectral density of pulse train
4. Find peak frequency: PRF = 1/PRI
5. PRI = 1/PRF

Mathematical:
    S_pp(f) = FFT(pulse_train) 
    PRF = f_peak (frequency with maximum power)
    PRI = 1/PRF

Advantages:
- Works in frequency domain
- Resistant to single missed/false pulse
- Good for averaging effects

Disadvantages:
- Requires accurate pulse detection first
- DC component must be removed
- Frequency resolution depends on observation time

Use when:
- Have long observation (many pulses)
- Want frequency domain analysis
- Need to correlate with other radars


VARIATION ANALYSIS (detecting anti-jamming)
────────────────────────────────────────────

After extracting PRIs, analyze variation:

Coefficient of Variation (CV):
    CV = σ_PRI / μ_PRI
    
Interpretation:
- CV < 0.001 (< 0.1%)  → Constant PRI (non-agile)
- CV = 0.005-0.010     → Jittered PRI (±5-10% jitter)
- CV > 0.01            → Staggered or dithered

Bimodality test:
    If histogram has > 1 peak → Staggered PRI (anti-clutter)
    If CV > 0 but smooth      → Jittered PRI (anti-jamming)

Statistical moments:
- Mean PRI      → Average pulse rate
- Std PRI       → Randomness level
- Min/max PRI   → Range of variation
- Skewness      → Asymmetry (clues to pattern)


═══════════════════════════════════════════════════════════════════════════════


METHOD 3: PULSE WIDTH MEASUREMENT
═════════════════════════════════

GOAL: Measure duration of each radar pulse

PHYSICAL BASIS:
- Pulse width τ determines range resolution: ΔR = c·τ/2
- Shorter pulse → better resolution but less energy
- Longer pulse → more energy but worse resolution
- Related to bandwidth by time-bandwidth product

THREE APPROACHES:

A) HALF-POWER (-3dB) METHOD
────────────────────────────

Process:
1. Compute envelope: env(t) = |analytic_signal(t)|
2. Find peak value: V_peak = max(env)
3. -3dB level: V_3dB = V_peak / √2
4. Find rising edge crossing at -3dB
5. Find falling edge crossing at -3dB
6. Pulse width = time between crossings

Advantages:
- Standard industry definition
- Works for any pulse shape
- Robust to noise (uses relative levels)

Disadvantages:
- Requires good envelope
- May fail with overlapping pulses
- Sensitive to near noise floor

Mathematical:
    -3dB = 20 log₁₀(1/√2) = -3.01 dB
    
    For complex signal:
    Envelope = |Analytic_signal| = √(real² + imag²)


B) ENERGY CENTROID METHOD
─────────────────────────

Process:
1. Compute energy: E(t) = |s(t)|²
2. Find center of mass: t_center = Σ t·E(t) / Σ E(t)
3. Find span containing ξ% of energy (typically ξ = 90%)
4. Pulse width = time span of energy

Advantages:
- Works with non-rectangular pulses
- Robust to small noise
- Reflects actual energy distribution

Disadvantages:
- Requires tuning (which % of energy?)
- Sensitive to tails and sidelobe structure

Formula:
    CDF(t) = Σ E(τ) for τ < t, normalized
    
    Width = t(CDF=ξ/100) - t(CDF=(1-ξ)/100)


C) WAVELET EDGE DETECTION
──────────────────────────

Process:
1. Apply continuous wavelet transform (CWT)
2. Find scales with maximum energy
3. Edges appear as zero-crossings in detail coefficients
4. Measure time span between rising and falling edges

Mathematical:
    CWT(scale, time) = ∫ s(t) · ψ((t-time)/scale) dt
    
where ψ is the wavelet function

Wavelet choice:
- Mexican Hat ('mexh'): Bipolar, good edge detection
- Morlet ('morlet'):    Time-frequency localization
- Daubechies ('db4'):   Discrete, fast computation

Advantages:
- Automatically detects edges
- Works for complex pulse shapes
- Gives multi-scale information

Disadvantages:
- Computationally intensive
- Wavelet choice affects result
- Difficult to automate

Wavelet interpretation:
- High energy at small scales → Short, sharp pulses
- Low energy at small scales  → Long, smooth pulses


═══════════════════════════════════════════════════════════════════════════════


METHOD 4: MODULATION CLASSIFICATION
═══════════════════════════════════

GOAL: Identify what type of signal modulation is present

PHYSICAL BASIS:
- Different radar types use different modulation schemes
- Modulation visible in: instantaneous frequency, phase, amplitude
- STFT spectrogram patterns unique to each type

MODULATION TYPES:

A) UNMODULATED (CW)
────────────────────

Signal structure:
    s(t) = A · exp(j2πf_c·t)

Characteristics:
✓ Constant amplitude
✓ Constant frequency
✓ No phase variation

Detection signature:
✓ Flat instantaneous frequency (std < 1% of mean)
✓ Rectangular STFT (single bright line)
✓ Zero phase jumps

Used in:
- Simple surveillance radar
- Unmodulated CW illuminators
- Beacon/transponder


B) LFM (Linear Frequency Modulation)
─────────────────────────────────────

Signal structure:
    s(t) = A · exp(j[2πf_c·t + π·(B/τ)·t²])
    
where:
    B = bandwidth (f_max - f_min)
    τ = pulse duration

Instantaneous frequency:
    f_inst(t) = f_c + (B/τ)·t  [linear increase]

Characteristics:
✓ Linear frequency sweep
✓ Constant amplitude (in pulse)
✓ Quadratic phase
✓ Chirp rate = B/τ (Hz/sec)

Detection signature:
✓ Linear instantaneous frequency
✓ Diagonal line in STFT
✓ Smooth phase increase
✓ Bandwidth = ∫(df/dt)·dt

Example: 200 MHz bandwidth over 1 µs
    Chirp rate = 200×10⁶ / 1×10⁻⁶ = 200 GHz/sec

Used in:
- Pulse compression radar
- Fire control radar
- SAM guidance
- Weather radar (increased resolution)

Advantages:
- Better range resolution (after compression)
- Low peak power for given energy
- Range-Doppler decoupling


C) PSK/BPSK (Phase Shift Keying)
─────────────────────────────────

Signal structure:
    s(t) = A(t) · d(t) · exp(j2πf_c·t)
    
where:
    d(t) = ±1 or phase symbols (PSK)

BPSK specific:
    d(t) ∈ {+1, -1}  (180° phase switches)

Characteristics:
✓ Abrupt phase jumps
✓ Constant amplitude (between symbols)
✓ Constant frequency
✓ Multiple discrete phase values

Detection signature:
✓ Phase discontinuities at symbol boundaries
✓ Jumps near ±π in unwrapped phase
✓ No frequency change (flat inst. freq)

Symbol rate detection:
- Average phase jump time = symbol duration
- Symbol rate = 1 / symbol_duration

Used in:
- SAM guidance
- Precision measurement radars
- Coded aperture radars
- Modern military radars


D) FSK (Frequency Shift Keying)
────────────────────────────────

Signal structure:
    s(t) = A(t) · exp(j[2π(f_c + Δf·d(t))·t])
    
where:
    d(t) = digital data symbols
    Δf = frequency deviation

Characteristics:
✓ Frequency jumps between discrete values
✓ Constant amplitude
✓ Discontinuous phase
✓ No smooth frequency change

Detection signature:
✓ Multiple horizontal lines in STFT
✓ Frequency jumps (not continuous)
✓ Instantaneous frequency has discrete values

Use when:
- See multiple frequency lines
- Frequencies are constant within symbols
- Frequency changes are discontinuous


E) AM (Amplitude Modulation)
─────────────────────────────

Signal structure:
    s(t) = [A_0 + m(t)] · exp(j2πf_c·t)
    
where:
    m(t) = modulating signal

Characteristics:
✓ Amplitude varies over time
✓ Constant frequency
✓ Constant phase (except for envelope)
✓ Envelope carries information

Detection signature:
✓ Varying STFT intensity (same frequency)
✓ Flat instantaneous frequency
✓ Amplitude variation > 10%

Used in:
- Older radar systems
- Monopulse comparator output
- Target tracking (beacon response)


MODULATION CLASSIFICATION STRATEGY
───────────────────────────────────

1. Compute instantaneous frequency f_inst(t)
2. Compute instantaneous amplitude A(t)
3. Check frequency stability:
   - Stable (std < 1%)          → Unmodulated or PSK
   - Linear sweep              → LFM
   - Multiple discrete values  → FSK
   - Frequency jumps           → PSK or FSK
   
4. Check phase:
   - Continuous                → Unmodulated or LFM
   - Phase jumps near ±π       → PSK/BPSK
   - Phase jumps at symbols    → FSK or PSK
   
5. Check amplitude:
   - Constant in pulse         → Most modulations
   - Varying                   → AM or pulse envelope
   
6. Compute confidence scores for each type
7. Return highest-confidence classification


═══════════════════════════════════════════════════════════════════════════════
"""

# ==============================================================================
# PART 3: RADAR BEHAVIOR MAPPING
# ==============================================================================

"""
What does each feature tell you?

1. CARRIER FREQUENCY EXTRACTION
───────────────────────────────────

Radar Type Identification:
✓ Single frequency (stable, <1% variation)
  → Non-frequency-agile radar (simple, easy to detect)
  → Typical: Early warning, search radar, gap-filler
  → Vulnerability: Fixed frequency can be jammed

✓ Multiple discrete frequencies
  → Frequency hopping (hops between channels)
  → Typical: Air defense, fire control (anti-jamming)
  → Capability: Resistant to narrow-band jamming

✓ Continuous frequency sweep
  → LFM chirp or frequency chirp
  → Typical: Pulse compression radar
  → Capability: Better range resolution, pulse compression

✓ Random/chaotic frequency hops
  → Low probability intercept (LPI) radar
  → Typical: Modern military, stealth detection
  → Capability: Hard to detect and jam


Frequency Agility Patterns:

Frequency stability metric:
    σ_f / f_c × 100% (std dev / mean)

< 0.01%        → Rock-stable oscillator (non-agile)
0.01% - 0.1%   → Frequency-locked (still non-agile)
0.1% - 1%      → Frequency hopping (few channels)
1% - 10%       → Rapid hopping (many channels)
> 10%          → Chaotic hopping or LPI


2. PRI EXTRACTION
──────────────────────

Radar Capability Identification:

Constant PRI:
✓ Signature: Sharp autocorrelation peak, CV < 0.1%
✓ Meaning: Simple radar without anti-jamming
✓ Vulnerability: Correlation receivers can lock
✓ Example: Search radar, surveillance

Jittered PRI (±5-10% random):
✓ Signature: Broad autocorrelation, CV = 0.5%-2%
✓ Meaning: Anti-jamming ECCM technique
✓ Benefit: Defeats correlation jamming
✓ Typical: Air defense, fire control radar

Staggered PRI (2-3 discrete values):
✓ Signature: Multiple peaks in autocorrelation
✓ Meaning: Anti-clutter technique
✓ Benefit: Eliminates blind speeds (clutter)
✓ Typical: Airborne radar, SAM guidance

Dithered PRI (smooth variation):
✓ Signature: Very broad autocorrelation
✓ Meaning: Combined ECCM and clutter rejection
✓ Benefit: Maximum anti-jamming + anti-clutter
✓ Typical: Modern military radar


3. PULSE WIDTH MEASUREMENT
────────────────────────────

Range Resolution Capability:

τ = pulse width (seconds)
ΔR = c·τ/2 = range resolution

Pulse Width          → Resolution
────────────────────────────────
100 ns (0.1 µs)      → 15 meters
500 ns (0.5 µs)      → 75 meters
1 µs                 → 150 meters
2 µs                 → 300 meters
10 µs                → 1.5 kilometers

Interpretation:
✓ Short pulse (50-500 ns)  → Precision radar (fire control)
✓ Medium pulse (1-2 µs)    → Tracking radar
✓ Long pulse (5-10 µs)     → Search radar

Multiple pulse widths in signal:
→ Radar switching between modes
→ Possible: Search then track


4. MODULATION TYPE
────────────────────

Radar Function Identification:

Unmodulated (CW):
✓ Function: Simple surveillance or illumination
✓ Range resolution: Poor (no compression)
✓ Doppler accuracy: Good

LFM Chirp:
✓ Function: Precision measurement, pulse compression
✓ Range resolution: Excellent (BW-limited)
✓ Doppler-range coupling: Must handle
✓ Typical: Fire control, tracking, SAM guidance

PSK/BPSK:
✓ Function: Coded transmission, measurement
✓ Feature: Transmits information via phase
✓ Typical: SAM guidance, reference radar

FSK:
✓ Function: Frequency-coded identification
✓ Feature: Information in frequency jumps
✓ Typical: Older systems


═══════════════════════════════════════════════════════════════════════════════


FEATURE COMBINATIONS FOR RADAR IDENTIFICATION
──────────────────────────────────────────────

COMBINATION 1: Constant carrier + constant PRI + short pulse + unmodulated
→ IDENTIFICATION: Non-agile search radar
→ TYPICAL USE: Early warning, air traffic control
→ VULNERABILITY: Easy to detect, jam, or decoy
→ DEFENSE: Non-jamming radar (vulnerable)

COMBINATION 2: Hopping frequency + jittered PRI + medium pulse + LFM
→ IDENTIFICATION: Modern air defense radar
→ TYPICAL USE: Weapon system guidance, target tracking
→ VULNERABILITY: Resistant to jamming
→ CAPABILITY: Anti-jamming, pulse compression

COMBINATION 3: Stable carrier + fast PRF + ultra-short pulse + LFM
→ IDENTIFICATION: Fire control/SAM guidance radar
→ TYPICAL USE: Missile guidance, precision measurement
→ VULNERABILITY: None (highly capable)
→ CAPABILITY: Excellent range/Doppler resolution

COMBINATION 4: Chaotic hopping + staggered PRI + variable pulse + PSK
→ IDENTIFICATION: Modern military radar (LPI)
→ TYPICAL USE: Stealth detection, low probability intercept
→ VULNERABILITY: Very difficult to detect/jam
→ CAPABILITY: Maximum ECCM + LPI


═══════════════════════════════════════════════════════════════════════════════
"""

# ==============================================================================
# PART 4: PHYSICAL CONSTANTS
# ==============================================================================

"""
Physical Constants and Formulas
═══════════════════════════════════

Speed of light:
    c = 299,792,458 m/s ≈ 3×10⁸ m/s

Wavelength:
    λ = c / f

Sampling theorem (for ADC):
    f_s ≥ 2 · f_max  (Nyquist rate)

Range resolution (unmodulated):
    ΔR = c·τ/2
    where τ = pulse width

Range resolution (chirp/LFM):
    ΔR = c / (2·B)
    where B = bandwidth

Unambiguous range:
    R_max = c·PRI/2

Doppler shift:
    Δf = 2·v·f_c / c

Doppler resolution:
    Δv_min = λ / (2·CPI_duration)

Radar equation:
    P_rx = (P_tx·G_tx·G_rx·λ²·σ) / ((4π)³·R⁴)

Time-bandwidth product (for signals):
    TB = B·τ  where B = bandwidth, τ = duration
    
    Typical range: 10 < TB < 1000
    LFM: TB can be 100-500
"""
