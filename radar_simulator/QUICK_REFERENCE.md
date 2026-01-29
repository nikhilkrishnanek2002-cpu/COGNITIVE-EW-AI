# Quick Reference: Radar Simulator Parameters

## Physical Constants

```
Speed of light:      c = 299,792,458 m/s ≈ 3×10⁸ m/s
Boltzmann constant:  k_B = 1.38×10⁻²³ J/K
```

## Typical Radar Parameters by Band

### L-Band (1-2 GHz) - Long-Range Search
```
Wavelength:          15-30 cm
Typical Frequency:   1.3 GHz
Use Case:            Air surveillance, early warning
Pulse Duration:      2-4 µs
PRF:                 300-1000 Hz
Range Resolution:    300-600 m
Max Range:           300-500 km
Power:               5-50 MW peak
Antenna:             Large (10-30 m)
```

### S-Band (2-4 GHz) - 3D Search & Track
```
Wavelength:          7.5-15 cm
Typical Frequency:   3.0 GHz
Use Case:            Air defense, 3D radar
Pulse Duration:      1-2 µs
PRF:                 500-2000 Hz
Range Resolution:    150-300 m
Max Range:           200-300 km
Power:               1-10 MW peak
Antenna:             Medium (4-8 m)
```

### C-Band (4-8 GHz) - Weather & ATC
```
Wavelength:          3.75-7.5 cm
Typical Frequency:   5.6 GHz
Use Case:            Weather radar, air traffic control
Pulse Duration:      0.5-1.5 µs
PRF:                 1-5 kHz
Range Resolution:    75-225 m
Max Range:           100-300 km
Power:               100 kW - 1 MW
Weather Sensitivity: Good (rain reflectivity)
```

### X-Band (8-12 GHz) - Fire Control
```
Wavelength:          2.5-3.75 cm
Typical Frequency:   10 GHz
Use Case:            Fire control, missile guidance
Pulse Duration:      0.2-0.5 µs
PRF:                 5-15 kHz
Range Resolution:    30-75 m
Max Range:           30-100 km
Power:               100 kW - 2 MW peak
Rain Attenuation:    Significant (rain clutter)
Antenna:             Small (0.5-2 m)
```

### Ku-Band (12-18 GHz) - Precision Tracking
```
Wavelength:          1.67-2.5 cm
Typical Frequency:   14 GHz
Use Case:            Precision tracking, airborne
Pulse Duration:      0.1-0.3 µs
PRF:                 10-30 kHz
Range Resolution:    15-45 m
Max Range:           50-150 km
Power:               50-500 kW peak
Rain Attenuation:    Very significant
Antenna:             Compact (20-50 cm)
```

## Quick Formulas

### Range Parameters
```
Range Resolution = c × τ / 2 = 150 × τ(µs) [meters]

Unambiguous Range = c × PRI / 2 = 150 × PRI(µs) [kilometers]

PRI = 1 / PRF [seconds]

Wavelength = c / f = 3×10⁸ / f(Hz) [meters]
```

### Power & Energy
```
Duty Cycle = τ × PRF = (pulse duration) × (repetition frequency)

Average Power = Peak Power × Duty Cycle

Pulse Energy = Peak Power × τ
```

### Noise & Detection
```
Thermal Noise Power = k_B × T × F × B
                    = 1.38×10⁻²³ × 290 × F_linear × B(Hz)
                    ≈ -174 + 10·log₁₀(B) + NF(dB) [dBm]

SNR(dB) = 10·log₁₀(Signal Power / Noise Power)

Min SNR for Detection ≈ 10-15 dB (single pulse, P_fa = 10⁻⁶)
```

### Integration Gain
```
Incoherent Integration Gain = 10·log₁₀(N) - losses [dB]

where N = number of pulses integrated

Typical losses: 2-7 dB (mismatch, scanning, fluctuation)
```

### Radar Equation
```
SNR = (P_t × G_t × λ² × σ) / ((4π)³ × R⁴ × N₀ × B)

where:
  P_t     = transmit power
  G_t     = transmit antenna gain
  λ       = wavelength
  σ       = target RCS
  R       = range
  N₀      = noise spectral density
  B       = receiver bandwidth
```

### Doppler Effects
```
Doppler Frequency Shift = (2 × v × f_c) / c

where:
  v   = radial velocity (m/s)
  f_c = carrier frequency (Hz)
  c   = 3×10⁸ m/s

Example: 100 m/s target at 10 GHz → Δf = 6.67 kHz

Clutter Doppler = (2 × v_wind × f_c × cos(elevation)) / c
Typical range: 10-500 Hz
```

## Realistic Constraints

### Duty Cycle Limits
```
Peak Power Limited:    τ × PRF ≤ 0.5 (50% typical maximum)
Thermal Limits:        Peak voltage × pulse duration ≤ component rating
Average Power:         Limited by power supply and cooling
```

### PRI Constraints
```
Typical Range:         50-1000 µs (PRF = 1-20 kHz)
Stagger Range:         ±5-10% of nominal PRI
Jitter Range:          ±1-5% of nominal PRI for anti-jamming
```

### Pulse Duration Constraints
```
Minimum:               50-100 ns (receiver saturation recovery)
Maximum:               5-10 µs (transmitter capability, heat dissipation)
For Pulse Compression: B × τ ≥ 1 (typically 100-500)
```

### Frequency Agility Constraints
```
Hop Rate:              Typically 1-100 hops/second
Coherence Time:        Limited by oscillator frequency stability
Dwell Time:            2-16 pulses per frequency (typical)
Hop Spacing:           1-50 MHz (coherent) to 100+ MHz (non-coherent)
```

## Common Noise Figures

| System | Noise Figure |
|--------|--------------|
| Space-qualified LNA | 0.5-1.5 dB |
| Standard LNA | 1-3 dB |
| Receiver front-end | 4-8 dB |
| Integrated receiver | 8-12 dB |
| Degraded/field | 12-20 dB |

## Typical RCS Values (m²)

| Target | RCS |
|--------|-----|
| Fighter jet | 1-5 |
| Transport aircraft | 50-100 |
| Helicopter | 5-20 |
| Missile | 0.1-1 |
| Sea clutter (calm) | 10⁻⁴-10⁻³ (per m²) |
| Sea clutter (rough) | 10⁻²-10⁻¹ (per m²) |
| Land clutter (grass) | 10⁻²-10⁻¹ (per m²) |
| Land clutter (forest) | 10⁻¹-1 (per m²) |
| Rain clutter | 10⁻²⁰-10⁻¹⁵ (per m³) |

## Signal-to-Noise Ratio (SNR) Interpretation

```
SNR (dB)    Interpretation
-----------+------------------------------------------
< -10       No signal detected, pure noise
-10 to 0    Very weak signal, barely detectable
0 to 10     Weak signal, difficult detection
10 to 20    Moderate signal, reliable detection
20 to 30    Strong signal, comfortable SNR margin
> 30        Very strong signal, saturated receiver
```

## Detection Probability Tables

For Swerling 0 (non-fluctuating) target, single pulse:

```
P_fa = 10⁻⁶ (1 false alarm per million cells):

SNR(dB)    P_d (%)
-----------+-------
8          10%
10         50%
13         90%
15         99%

Integration of N pulses adds approximately 10·log₁₀(N) dB SNR
```

## Common Radar Abbreviations

```
CPI     - Coherent Processing Interval
CFAR    - Constant False Alarm Rate
PRF/PRI - Pulse Repetition Frequency/Interval
RCS     - Radar Cross Section
SNR     - Signal-to-Noise Ratio
MTI     - Moving Target Indicator
SAR     - Synthetic Aperture Radar
FMCW    - Frequency Modulated Continuous Wave
ESM     - Electronic Support Measures
ELINT   - Electronic Intelligence
ECM     - Electronic Counter-Measures
ECCM    - Electronic Counter-Counter-Measures
```

## Physical Unit Conversions

```
Frequency:
  1 GHz = 10⁹ Hz
  1 MHz = 10⁶ Hz
  1 kHz = 10³ Hz

Time:
  1 ms  = 10⁻³ s
  1 µs  = 10⁻⁶ s
  1 ns  = 10⁻⁹ s

Power:
  1 W = 0 dBm = 30 dBm (at 1 ohm load)
  1 mW = 0 dBm (at 50 ohm load)
  1 MW = 60 dBm = 1,000,000 W

Gain:
  20 dB = 10× voltage gain = 100× power gain
  3 dB = 1.414× voltage = 2× power
  6 dB = 2× voltage = 4× power
  10 dB = √10 ≈ 3.16× voltage = 10× power
```

---

**Last Updated:** January 29, 2026  
**For:** Electronic Warfare Systems Engineering
