# Realistic Enemy Radar Simulator
## Comprehensive Electronic Warfare (EW) System

---

## Overview

This is a production-grade radar signal simulator designed for electronic warfare research, ESM (Electronic Support Measures) testing, and EW system validation. It models realistic enemy radar systems with:

- **Pulse radar generation** with proper signal chain modeling
- **Frequency agility** (frequency hopping for anti-jamming)
- **PRI variation** (staggered/jittered pulse timing)
- **Realistic noise models** (thermal/Gaussian noise)
- **Clutter generation** (sea, land, rain with proper statistics)
- **RF interference** (CW, chirp, pulsed jamming)

**All parameters are physically grounded with SI units and realistic constraints.**

---

## Architecture

### Module 1: `pulse_radar.py`
Core pulse radar signal generation.

#### Key Classes:

**`RadarBand` (Enum)**
- Standard radar frequency bands with ranges
- L-band: 1-2 GHz (long-range surveillance)
- S-band: 2-4 GHz (3D search/track)
- C-band: 4-8 GHz (weather radar)
- X-band: 8-12 GHz (fire control)
- Ku-band: 12-18 GHz (airborne)

**`RadarParameters`**
Physical radar configuration with validation.

Key attributes:
- `carrier_freq`: Center frequency (Hz) - determines wavelength and antenna size
- `pulse_duration`: Pulse width (seconds) - shorter = better resolution
- `pri`: Pulse Repetition Interval (seconds)
- `peak_power`: Transmitted peak power (W)
- `tx_gain`, `rx_gain`: Antenna gains (dBi)
- `system_noise_figure`: Receiver quality (dB)

Computed properties (automatically calculated):
- `prf = 1/pri` - Pulse Repetition Frequency
- `duty_cycle = pulse_duration × prf` - Energy efficiency (typically 1-10%)
- `range_resolution = c×pulse_duration/2` - Minimum resolvable range
- `max_unambiguous_range = c×pri/2` - Maximum unambiguous distance
- `average_power = peak_power × duty_cycle` - Time-averaged power
- `wavelength = c/carrier_freq` - Determines antenna size and RCS

#### Physical Constraints:
```python
# Realistic ranges enforced
duty_cycle ≤ 50%              # Thermal limits
pulse_duration: 0.01-10 µs    # Practical range
prf: 1-100 kHz                # Typical surveillance to fire-control
peak_power: 100 W - 100 MW    # Modern systems
```

**`PulseRadar` Class**
Generates radar pulse signals with proper signal chain.

Methods:
- `rectangular_pulse()` - Simple unmodulated pulse, -13 dB sidelobe
- `hamming_windowed_pulse()` - Reduced sidelobe (-43 dB), broader lobe
- `hann_windowed_pulse()` - Better sidelobe suppression (-32 dB)
- `lfm_chirp_pulse(bandwidth)` - Linear Frequency Modulation for pulse compression
- `generate_pulse_train(num_pulses, envelope_func)` - Generate CPI (Coherent Processing Interval)

#### Physical Basis for Pulse Shaping:

**Rectangular Pulse:**
```
Autocorrelation: sinc²(f·τ/2)
Main lobe width: 1/τ (frequency domain)
Sidelobe level: -13 dB (trade 5% main lobe widening for 30 dB sidelobe reduction)
Use case: Simple surveillance radars, basic acquisition
```

**Windowed Pulses (Hamming/Hann):**
```
Objective: Reduce range sidelobe by weighting pulse edges to zero
Hamming: w[n] = 0.54 - 0.46·cos(2πn/N)
Hann: w[n] = 0.5 - 0.5·cos(2πn/N)
Trade-off: Broader main lobe (1.3× rectangular) but much lower sidelobes
Use case: Fire-control radars, high-clutter environments
```

**LFM Chirp:**
```
Instantaneous frequency: f(t) = f₀ + (B/τ)·t    where B = bandwidth, τ = pulse duration
Phase: φ(t) = 2π[f₀·t + (B/2τ)·t²]
Pulse compression ratio: B·τ (typically 100-500 in modern radars)
Advantages:
  - Can transmit long pulse (low peak power) but achieve short-pulse resolution
  - Requires matched filter in receiver
  - Clutter rejection via Doppler filtering
Use case: Modern SAM radars, weather radars, synthetic aperture
```

---

### Module 2: `noise_clutter.py`
Realistic noise and clutter models.

#### Noise Generation

**Thermal Noise Physical Model:**

Receiver noise power spectral density:
```
N₀ = k_B × T × F

where:
  k_B = 1.38×10⁻²³ J/K (Boltzmann constant)
  T = Effective noise temperature (K), typically 290 K
  F = Noise figure (linear) = 10^(dB/10)
  
Total noise power in bandwidth B:
  N = N₀ × B = k_B × T × F × B
```

Typical noise figures:
- **Low-Noise Amplifier (LNA):** 1-3 dB (space-qualified)
- **Standard receiver front-end:** 4-8 dB (field equipment)
- **Degraded/field condition:** 10-15 dB

**Generation:**
- Complex Gaussian (I and Q channels independently)
- Circular complex distribution: proper statistical properties
- Power-normalized to meet noise specification

#### Clutter Models

**1. Rayleigh-Faded Clutter (Standard):**

Physical basis: Many independent scatterers with random phases
```
PDF: p(r) = (r/σ²)·exp(-r²/2σ²)    for r ≥ 0
Mean: σ·√(π/2)
Variance: σ²(2 - π/2)
Correlation: ~λ/2 in space, variable in time
```

Typical RCS values:
- Sea clutter (calm, high angle): 10⁻⁴ - 10⁻³ m²/m²
- Sea clutter (rough, low angle): 10⁻² - 10⁻¹ m²/m²
- Land clutter (forest): 10⁻² - 10⁻¹ m²/m²
- Urban clutter: 10⁻¹ - 10⁰ m²/m²

**2. Log-Normal Clutter (Realistic):**

Real clutter, especially sea clutter, follows log-normal distribution better:
```
p(r) = (1/(r·σ·√(2π)))·exp(-(ln(r)-μ)²/(2σ²))

Parameters:
  μ = mean of ln(r) (in dB)
  σ = std dev of ln(r) (in dB), typically 2-4 dB
  
Advantage: Captures empirical observations better than Rayleigh
Note: Requires specialized detectors (CFAR with log detection)
```

**3. Coherent Multipath:**

Ground bounce, building reflections create coherent interference:
```
Received = Transmitted + A·Transmitted(t - τ_delay)·exp(jφ)

where:
  A = amplitude factor (0-1)
  τ_delay = path delay (determined by geometry)
  φ = phase shift (environmental)
  
Creates fading nulls when paths interfere destructively
Frequency-dependent (coherent path, not dispersive)
```

#### Doppler Effects on Clutter

Moving clutter exhibits frequency shift:
```
Δf = (2·v·f_c)/c

where:
  v = radial velocity (m/s)
  f_c = carrier frequency (Hz)
  c = 3×10⁸ m/s (speed of light)
  
Example: 100 m/s target at 10 GHz:
  Δf = (2 × 100 × 10×10⁹) / 3×10⁸ = 6.67 kHz
```

**Clutter Doppler bandwidth** (wind-induced motion):
```
Typical: 10-500 Hz (depends on wind speed and radar elevation angle)
Low angles: Clutter Doppler can overlap with target (requires MTI)
High angles: Clutter at zero Doppler, easy to separate
```

---

### Module 3: `agile_radar.py`
Frequency and PRI agility for modern radars.

#### Frequency Hopping

**Physical Motivation:**

1. **Anti-Jamming:**
   - Constant frequency: Jammer covers single frequency
   - Hopping band (500 MHz): Jammer must either:
     - Cover full band: 50× power increase
     - Predict frequency: Requires signal intelligence
     - Pulse-jam each frequency: Lower effectiveness

2. **Spectrum Coexistence:**
   - Share ISM band with WiFi/communications
   - Avoid interference

3. **Electronic Protection:**
   - Complicates enemy ESM (Electronic Support Measures)
   - Makes radar harder to classify

**Hopping Patterns:**

```
1. RANDOM:
   Frequency_hop[n] = random_choice(frequency_bins)
   Advantage: Maximum unpredictability
   Disadvantage: Poor integration across hops (signal decorrelation)

2. SEQUENTIAL:
   Frequency_hop[n] = frequency_bins[(n × dwell_time) // num_pulses]
   Advantage: Systematic coverage
   Disadvantage: Predictable

3. PSEUDO-RANDOM:
   Frequency_hop[n] = frequency_bins[LCG(n) mod num_bins]
   Advantage: Deterministic but appears random (reproducible ESM testing)
   Implementation: Linear Congruential Generator (LCG)

4. CHIRP_SWEEP:
   Frequency_hop[n] = f_min + (f_max - f_min) × (n / num_pulses)
   Advantage: Continuous frequency sweep
   Disadvantage: Very predictable
```

**Dwell Time Impact:**

```
Coherent integration loss = (sin(π·N·Δf/PRF))² / (π·N·Δf/PRF)²

where:
  N = pulses per frequency (dwell time)
  Δf = frequency separation
  
Lower dwell time:
  - More agility (hop faster)
  - Greater integration loss (need more hops)
  - Better clutter decorrelation

Typical dwell time: 2-16 pulses
```

#### PRI Variation

**Physical Motivation:**

1. **Clutter Decorrelation:**
   - Constant PRI: Clutter adds coherently across pulses
   - Varying PRI: Clutter decorrelates
   - CFAR thresholds rise (clutter dominates over integration gain)

2. **Anti-Synchronization:**
   - Jammer synchronizes to constant PRI
   - Varying PRI: Jammer must track or give up

3. **Doppler Ambiguity:**
   - Single PRF has blind speeds: v = n·λ·PRF/2
   - Multiple PRFs: Eliminate ambiguities

**PRI Patterns:**

```
1. CONSTANT (Baseline):
   PRI[n] = nominal_pri
   Easiest for receiver processing
   Vulnerable to sync jamming

2. JITTERED (Random dither):
   PRI[n] = nominal_pri × (1 + uniform(-Δ/2, Δ/2))
   Typical jitter: ±5-10% of nominal
   Good balance: Clutter decorrelation + minimal processing loss

3. STAGGERED (Discrete values):
   PRI[n] ∈ {nominal, nominal×1.1, nominal×0.9}
   Use 2-3 discrete values in fixed pattern
   Easier processing than continuous variation

4. DITHERED (Triangular wave):
   PRI[n] = nominal_pri × (1 + triangular_wave(n))
   Smooth variation, deterministic pattern
   Processing: Can recover original pulse timing
```

**CPI (Coherent Processing Interval):**

```
CPI = Σ PRI[n]  for n = 0 to N-1

Doppler resolution: Δf_doppler = 1 / CPI

Longer CPI:
  - Better Doppler resolution
  - More integration gain (√N improves SNR)
  - Slower update rate
  - May lose track of maneuvering target

Typical CPI: 10-500 pulses (10-500 ms for 1-10 kHz PRF)
```

---

## Physical Parameter Reference

### Frequency Bands

| Band | Frequency | Wavelength | Typical Use | Advantages | Disadvantages |
|------|-----------|-----------|-------------|------------|----------------|
| L | 1-2 GHz | 30-15 cm | Long-range search | Excellent propagation, low attenuation | Poor resolution, large antennas |
| S | 2-4 GHz | 15-7.5 cm | Air defense, 3D search | Good range/res balance, weather tolerant | Medium performance |
| C | 4-8 GHz | 7.5-3.75 cm | Weather radar, ATC | Weather sensing capability | Rain attenuation |
| X | 8-12 GHz | 3.75-2.5 cm | Fire control, tracking | Good resolution, reasonably sized antenna | Higher attenuation, rain impact |
| Ku | 12-18 GHz | 2.5-1.67 cm | Airborne, precise tracking | Excellent resolution | Significant attenuation, expensive |

### Pulse Characteristics

```
Range Resolution = c × τ / 2

Examples:
  τ = 1 µs  → ΔR = 150 m
  τ = 0.5 µs → ΔR = 75 m
  τ = 0.1 µs → ΔR = 15 m (requires LFM compression)

Unambiguous Range = c × PRI / 2

Examples:
  PRI = 100 µs (10 kHz PRF) → R_unambig = 15 km
  PRI = 500 µs (2 kHz PRF) → R_unambig = 75 km
  PRI = 1 ms (1 kHz PRF) → R_unambig = 150 km

Duty Cycle = τ × PRF

Examples:
  τ = 1 µs, PRF = 10 kHz → DC = 10%
  τ = 0.5 µs, PRF = 2 kHz → DC = 1%
```

### Antenna Effects

```
Antenna Gain (dBi) determines effective radiated power:
EIRP = Transmit Power + Transmit Antenna Gain

Radar Range Equation (simplified):
P_received = (P_tx × G_tx × λ² × σ) / (64π³ × R⁴ × L)

where:
  P_tx = transmit power
  G_tx = transmit gain
  λ = wavelength
  σ = target RCS
  R = range
  L = system loss (usually ~1)

Key insight: Received power ∝ 1/R⁴ (fourth-power law)

Doubling range requires 16× more power!
```

### Detection Theory

```
For Gaussian noise (single pulse):
  SNR_min ≈ 10-15 dB (for P_d ≈ 90%, P_fa ≈ 10⁻⁶)

With N-pulse integration:
  SNR_required ≈ 10 dB + 20·log₁₀(N) - 10·log₁₀(N)
              ≈ 10 dB + 10·log₁₀(N)

Example: 64-pulse CPI
  SNR_single = 10 dB
  SNR_64_pulse ≈ 10 + 10·log₁₀(64) ≈ 10 + 18 = 28 dB
  (Actually ~20-22 dB with real losses)
```

---

## Usage Examples

### Example 1: S-Band Surveillance Radar

```python
from pulse_radar import RadarParameters, PulseRadar

# Define radar
radar = RadarParameters(
    carrier_freq=3.2e9,      # S-band
    pulse_duration=2.0e-6,   # 2 µs long pulse
    pri=500e-6,              # 2 kHz PRF
    peak_power=5e6,          # 5 MW
)

# Check performance
print(f"Range resolution: {radar.range_resolution:.0f} m")
print(f"Max range: {radar.max_unambiguous_range/1000:.1f} km")
print(f"Duty cycle: {radar.duty_cycle*100:.1f}%")

# Generate signal
gen = PulseRadar(radar, sampling_rate=50e6)
signal, time = gen.generate_pulse_train(num_pulses=16,
                                        envelope_func=gen.hamming_windowed_pulse)
```

### Example 2: Agile Radar with Frequency Hopping

```python
from agile_radar import AgileRadarParameters, AgileRadarSimulator, FrequencyHoppingPattern

agile_params = AgileRadarParameters(
    base_frequency=10e9,
    frequency_band_hz=500e6,  # ±250 MHz band
    num_frequency_bins=16,
    dwell_time_pulses=4,
    hopping_pattern=FrequencyHoppingPattern.PSEUDO_RANDOM,
    num_pulses=64,
)

simulator = AgileRadarSimulator(radar, agile_params)

# Get frequency for each pulse
freqs = simulator.frequencies
print(f"Frequency hops per CPI: {len(np.unique(freqs))}")
print(f"Coverage: {np.min(freqs)/1e9:.3f} - {np.max(freqs)/1e9:.3f} GHz")
```

### Example 3: Realistic Received Signal with Clutter

```python
from noise_clutter import NoiseParameters, ThermalNoiseGenerator, ClutterGenerator

# Noise
noise_gen = ThermalNoiseGenerator(NoiseParameters(
    noise_figure_db=6.0,
    receiver_bandwidth=2e6,
))

# Clutter
clutter_gen = ClutterGenerator(ClutterParameters(
    rcs_per_m2=1e-3,  # Sea clutter
))

# Generate
noise = noise_gen.generate(num_samples=1000000)
clutter = clutter_gen.rayleigh_faded_clutter(num_samples=1000000)
received = signal + noise + clutter
```

---

## Advanced Topics

### Pulse Compression (Range-Doppler Processing)

LFM radar transmits long pulse but achieves high resolution:

```python
# Generate LFM chirp
lfm = gen.lfm_chirp_pulse(bandwidth=100e6)

# Matched filter (time-reversed complex conjugate)
matched_filter = np.conj(lfm[::-1])

# Apply to received signal
compressed = np.convolve(received_signal, matched_filter, mode='same')

# Compression ratio = bandwidth × duration
compression_ratio = 100e6 * 1e-6 = 100
(20 dB improvement in SNR)
```

### Moving Target Indicator (MTI)

Remove stationary clutter via Doppler filtering:

```python
# Filter out zero-Doppler (stationary clutter)
# Simple: H(z) = 1 - z^-1 (delay-and-cancel)

clutter_only = signal[1:] - signal[:-1]  # Differencing
```

### CFAR (Constant False Alarm Rate)

Adaptive threshold based on noise/clutter power:

```python
# For each range cell:
signal_power = compute_power(signal_in_window)
background_power = np.median(surrounding_cells)

threshold = K × background_power  # K ≈ 2-4 for target detection
detected = signal_power > threshold
```

---

## EW Application Scenarios

### 1. ESM Reception (Radar Detection)

Use this simulator to generate test signals for:
- Pulse detection algorithms
- Frequency measurement accuracy
- PRI estimation
- Radar classification

### 2. ELINT Analysis (Signal Intelligence)

Extract radar parameters:
- Time-frequency analysis (spectrogram)
- PRI measurement via autocorrelation
- Frequency hopping patterns
- Antenna scan patterns (from signal amplitude)

### 3. ECM/Jamming Testing

Simulate radar response to:
- CW jamming at fixed frequency
- Swept-frequency jamming
- Synchronized pulsed jamming
- Clutter reflections

### 4. ECCM Validation

Verify radar's defensive techniques:
- Frequency agility effectiveness
- PRI jitter performance
- Clutter suppression via MTI/CFAR
- Target detection in jammers

---

## Performance Metrics

### Radar Equation (Simplified)

```
Signal-to-Noise Ratio (SNR):
  SNR = (P_t × G_t × λ² × σ) / ((4π)³ × R⁴ × N_0 × B_0)

where:
  P_t = transmit power
  G_t = transmit antenna gain
  λ = wavelength
  σ = target RCS
  R = range
  N_0 = noise spectral density
  B_0 = receiver bandwidth
```

### Detection Performance (Gaussian noise)

```
Probability of Detection vs. SNR:
  P_d = Q(Q⁻¹(P_fa) - √(2·SNR))

where Q is complementary error function.

Typical operating point:
  P_fa = 10⁻⁶ (1 false alarm per million cells)
  P_d = 0.9 (90% detection)
  Required SNR ≈ 13-14 dB (single pulse)
```

### Integration Gain

```
Coherent integration (perfect):
  Gain = 10·log₁₀(N) dB

Incoherent integration (real):
  Gain ≈ 10·log₁₀(N) - losses
  
Typical losses:
  - Pulse-to-pulse fluctuations: 0-3 dB
  - Mismatch loss: 1-2 dB
  - Scanning loss: 1-2 dB
  - Total: 2-7 dB
```

---

## References

### Physical Constants

```
Speed of light: c = 299,792,458 m/s ≈ 3×10⁸ m/s
Boltzmann constant: k_B = 1.38064852×10⁻²³ J/K
```

### Standard Documents

- IEEE STD 686-2017: Radar Terminology
- IEEE STD 686.2: Radar Definitions and Symbols
- MIL-HDBK-231C: Radar Performance in a Clutter Environment
- AGARD Report 207: Characteristics of Radar Clutter

### Textbooks

- "Radar System Analysis and Design for Electronic Warfare" - Manus I. Rubin
- "Radar and Electronic Warfare Principles" - Roger Sullivan
- "Understanding Radar Systems" - Mahafza
- "Electronic Warfare Systems" - Adamy

---

## File Structure

```
radar_simulator/
├── pulse_radar.py          # Core pulse generation
├── noise_clutter.py        # Noise and clutter models
├── agile_radar.py          # Frequency/PRI agility
├── radar_simulator.ipynb   # Comprehensive notebook
├── README.md               # This file
└── examples/
    ├── basic_radar.py      # Simple usage example
    ├── agile_detection.py  # Detect agile radar
    └── jamming_test.py     # Test ECM scenario
```

---

## Version History

- **v1.0** (2026-01-29): Initial release
  - Core pulse generation
  - Realistic noise/clutter models
  - Frequency and PRI agility
  - Physical parameter validation
  - Comprehensive documentation

---

**Author:** Electronic Warfare Systems Research  
**Last Updated:** January 29, 2026  
**Status:** Production Ready
