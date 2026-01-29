"""
Example 2: PRI Extraction - Detect Pulse Repetition Interval
============================================================

Multiple methods to extract PRI from received radar signal:
- Envelope autocorrelation (most robust)
- Peak detection (direct measurement)
- Periodogram (frequency domain)
- Variation analysis (constant vs. jittered vs. staggered)

Radar behavior interpretation:
- Constant PRI → simple radar
- Jittered PRI → anti-jamming (ECCM)
- Staggered PRI → anti-clutter (CFAR)
"""

import numpy as np
import matplotlib.pyplot as plt
from pulse_radar import RadarParameters, PulseRadar
from signal_analysis import PRIExtractor

def example_constant_pri():
    """
    Simple radar with constant PRI.
    
    Physical scenario:
    - Standard search radar
    - Regular pulse train
    - Vulnerable to correlation analysis
    """
    print("\n" + "="*70)
    print("SCENARIO 1: CONSTANT PRI (VULNERABLE TO DETECTION)")
    print("="*70)
    
    params = RadarParameters(
        carrier_freq=3e9,
        pulse_duration=2e-6,
        pri=100e-6,  # Fixed PRI
        peak_power=50e3,
    )
    
    radar = PulseRadar(params)
    pulse_train = radar.generate_pulse_train(num_pulses=200)
    
    # Add noise
    noise = np.random.randn(len(pulse_train)) / 3
    signal = pulse_train + noise
    
    # Extract PRI
    extractor = PRIExtractor(signal, radar.fs)
    
    # Method 1: Autocorrelation
    autocorr, lags, pri_autocorr = extractor.envelope_autocorrelation()
    print(f"Autocorrelation Method:")
    print(f"  Estimated PRI: {pri_autocorr*1e6:.2f} µs")
    print(f"  Expected PRI:  {params.pri*1e6:.2f} µs")
    print(f"  Error:         {abs(pri_autocorr - params.pri)*1e9:.2f} ns")
    
    # Method 2: Peak detection
    peak_times, peak_vals, pri_peaks = extractor.peak_detection()
    print(f"\nPeak Detection Method:")
    print(f"  Estimated PRI: {pri_peaks*1e6:.2f} µs")
    print(f"  Number of pulses detected: {len(peak_times)}")
    
    # Method 3: Periodogram
    freqs, power, pri_periodogram = extractor.periodogram_method()
    if pri_periodogram > 0:
        print(f"\nPeriodogram Method:")
        print(f"  Estimated PRI: {pri_periodogram*1e6:.2f} µs")
        print(f"  PRF (1/PRI):   {1/pri_periodogram/1e3:.2f} kHz")
    
    # Plot results
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    
    # Autocorrelation
    axes[0, 0].plot(lags*1e6, autocorr)
    axes[0, 0].axvline(pri_autocorr*1e6, color='r', linestyle='--', label=f'PRI={pri_autocorr*1e6:.1f}µs')
    axes[0, 0].set_xlabel('Lag (µs)')
    axes[0, 0].set_ylabel('Autocorrelation')
    axes[0, 0].set_title('Envelope Autocorrelation - Sharp Peak = Constant PRI')
    axes[0, 0].legend()
    axes[0, 0].grid()
    
    # Signal envelope with pulse peaks
    envelope = np.abs(signal)
    axes[0, 1].plot(np.arange(len(signal[:5000]))/radar.fs*1e6, np.abs(signal[:5000]))
    axes[0, 1].scatter(peak_times[peak_times < 5000/radar.fs]*1e6, peak_vals[peak_times < 5000/radar.fs], 
                       color='r', marker='x', s=100, label='Detected peaks')
    axes[0, 1].set_xlabel('Time (µs)')
    axes[0, 1].set_ylabel('Amplitude')
    axes[0, 1].set_title('Signal with Detected Pulse Peaks')
    axes[0, 1].legend()
    axes[0, 1].grid()
    
    # Periodogram
    axes[1, 0].semilogy(freqs/1e3, power + 1e-10)
    if pri_periodogram > 0:
        prf = 1/pri_periodogram
        axes[1, 0].axvline(prf/1e3, color='r', linestyle='--', label=f'PRF={prf/1e3:.1f}kHz')
    axes[1, 0].set_xlabel('Frequency (kHz)')
    axes[1, 0].set_ylabel('Power')
    axes[1, 0].set_title('Periodogram - Peak at PRF = 1/PRI')
    axes[1, 0].legend()
    axes[1, 0].grid()
    
    # PRI values over time
    if len(peak_times) > 1:
        pri_values = np.diff(peak_times) * 1e6
        axes[1, 1].plot(pri_values)
        axes[1, 1].axhline(params.pri*1e6, color='r', linestyle='--', label='Expected')
        axes[1, 1].set_xlabel('Pulse Number')
        axes[1, 1].set_ylabel('PRI (µs)')
        axes[1, 1].set_title('PRI Over Time - Flat = Constant PRI')
        axes[1, 1].legend()
        axes[1, 1].grid()
    
    plt.tight_layout()
    plt.savefig('/tmp/pri_constant.png', dpi=100)
    print(f"\nPlot saved to /tmp/pri_constant.png")
    
    # Variation analysis
    var_stats = extractor.pri_variation_analysis()
    print(f"\nPRI Variation Analysis:")
    print(f"  Mean PRI:                {var_stats['mean_pri']*1e6:.2f} µs")
    print(f"  Std PRI:                 {var_stats['std_pri']*1e9:.2f} ns")
    print(f"  Coefficient of variation: {var_stats['coefficient_of_variation']:.6f}")
    print(f"  Is jittered:             {var_stats['is_jittered']}")
    print(f"  Is staggered:            {var_stats['is_staggered']}")
    
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Sharp autocorrelation peak = Constant PRI")
    print(f"  ✓ Flat PRI-over-time plot = No variation")
    print(f"  ✓ VULNERABILITY: Easily detected by correlation receivers")
    print(f"  ✓ Easy to synchronize jamming or chaff")


def example_jittered_pri():
    """
    Anti-jamming radar with PRI jitter.
    
    Physical scenario:
    - Radar intentionally varies PRI to defeat jamming
    - Random ±% variation around nominal value
    - Harder to detect and jam
    """
    print("\n" + "="*70)
    print("SCENARIO 2: JITTERED PRI (ANTI-JAMMING)")
    print("="*70)
    
    params = RadarParameters(
        carrier_freq=10e9,
        pulse_duration=0.5e-6,
        pri=50e-6,
    )
    
    radar = PulseRadar(params)
    
    # Create jittered pulse train
    nominal_pri = params.pri
    num_pulses = 300
    jitter_percent = 5  # ±5% jitter
    
    # Generate PRIs with jitter
    pri_values = nominal_pri * (1 + np.random.uniform(-jitter_percent/100, jitter_percent/100, num_pulses))
    
    # Build pulse train with jittered PRIs
    signal_parts = []
    current_time = 0
    
    for pri in pri_values:
        pulse = radar.generate_pulse_train(num_pulses=1)
        signal_parts.append(pulse)
    
    signal = np.concatenate(signal_parts)
    
    # Add noise
    noise = np.random.randn(len(signal)) / 3
    signal = signal + noise
    
    # Extract PRI
    extractor = PRIExtractor(signal, radar.fs)
    
    # Autocorrelation shows broadening
    autocorr, lags, pri_autocorr = extractor.envelope_autocorrelation()
    print(f"Autocorrelation Method:")
    print(f"  Estimated PRI: {pri_autocorr*1e6:.2f} µs")
    print(f"  Expected PRI:  {nominal_pri*1e6:.2f} µs")
    
    # Peak detection shows variation
    peak_times, _, pri_peaks = extractor.peak_detection()
    
    # Variation analysis
    var_stats = extractor.pri_variation_analysis()
    print(f"\nPRI Variation Analysis:")
    print(f"  Mean PRI:                {var_stats['mean_pri']*1e6:.2f} µs")
    print(f"  Std PRI:                 {var_stats['std_pri']*1e9:.2f} ns")
    print(f"  Coefficient of variation: {var_stats['coefficient_of_variation']:.6f}")
    print(f"  Is jittered:             {var_stats['is_jittered']}")
    print(f"  Is staggered:            {var_stats['is_staggered']}")
    
    # Plot
    fig, axes = plt.subplots(2, 1, figsize=(12, 6))
    
    # Autocorrelation - broadened peak
    axes[0].plot(lags*1e6, autocorr)
    axes[0].axvline(pri_autocorr*1e6, color='r', linestyle='--', label='Detected peak')
    axes[0].fill_between(lags*1e6, 0, autocorr, alpha=0.3)
    axes[0].set_xlabel('Lag (µs)')
    axes[0].set_ylabel('Autocorrelation')
    axes[0].set_title('Jittered PRI - Broadened Autocorrelation Peak')
    axes[0].legend()
    axes[0].grid()
    
    # PRI over time - scattered variation
    if len(peak_times) > 1:
        pri_samples = np.diff(peak_times) * 1e6
        axes[1].scatter(np.arange(len(pri_samples)), pri_samples, alpha=0.5, s=20)
        axes[1].axhline(nominal_pri*1e6, color='r', linestyle='--', label='Nominal PRI')
        axes[1].fill_between(np.arange(len(pri_samples)), 
                             nominal_pri*1e6 * (1 - jitter_percent/100),
                             nominal_pri*1e6 * (1 + jitter_percent/100),
                             alpha=0.2, color='red', label='Jitter band')
        axes[1].set_xlabel('Pulse Number')
        axes[1].set_ylabel('PRI (µs)')
        axes[1].set_title(f'PRI Variation - Random ±{jitter_percent}% Jitter (Anti-Jamming)')
        axes[1].legend()
        axes[1].grid()
    
    plt.tight_layout()
    plt.savefig('/tmp/pri_jittered.png', dpi=100)
    print(f"\nPlot saved to /tmp/pri_jittered.png")
    
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Broadened autocorrelation = PRI variation (jitter)")
    print(f"  ✓ CV > 0.5% = Deliberate jitter (anti-jamming)")
    print(f"  ✓ Random scatter in PRI-over-time = Anti-jamming ECCM")
    print(f"  ✓ Harder to detect and lock correlation receivers")
    print(f"  ✓ Typical of: Modern air defense, fire control radars")


def example_staggered_pri():
    """
    Anti-clutter radar with staggered PRIs.
    
    Physical scenario:
    - Uses multiple discrete PRI values
    - Distributed clutter over time
    - Improves clutter rejection
    """
    print("\n" + "="*70)
    print("SCENARIO 3: STAGGERED PRI (ANTI-CLUTTER)")
    print("="*70)
    
    # Use 3 different PRIs
    params = RadarParameters(
        carrier_freq=5e9,
        pulse_duration=1e-6,
        pri=80e-6,
    )
    
    radar = PulseRadar(params)
    
    # Create staggered PRI pattern
    pri_pattern = np.array([80e-6, 90e-6, 85e-6])  # 3 discrete values
    num_repetitions = 100
    pri_values = np.tile(pri_pattern, num_repetitions)
    
    # Generate signal
    signal_parts = []
    for pri in pri_values[:300]:  # 300 pulses
        pulse = radar.generate_pulse_train(num_pulses=1)
        signal_parts.append(pulse)
    
    signal = np.concatenate(signal_parts)
    
    # Add noise
    noise = np.random.randn(len(signal)) / 3
    signal = signal + noise
    
    # Extract PRI
    extractor = PRIExtractor(signal, radar.fs)
    
    # Peak detection
    peak_times, _, _ = extractor.peak_detection()
    
    # Variation analysis
    var_stats = extractor.pri_variation_analysis()
    print(f"PRI Variation Analysis:")
    print(f"  Mean PRI:                {var_stats['mean_pri']*1e6:.2f} µs")
    print(f"  Std PRI:                 {var_stats['std_pri']*1e9:.2f} ns")
    print(f"  Coefficient of variation: {var_stats['coefficient_of_variation']:.6f}")
    print(f"  Is jittered:             {var_stats['is_jittered']}")
    print(f"  Is staggered:            {var_stats['is_staggered']}")
    
    # Plot
    fig, axes = plt.subplots(1, 1, figsize=(12, 4))
    
    if len(peak_times) > 1:
        pri_samples = np.diff(peak_times) * 1e6
        axes.bar(np.arange(min(200, len(pri_samples))), pri_samples[:200], width=1.0, alpha=0.7)
        for pri in pri_pattern:
            axes.axhline(pri*1e6, color='r', linestyle='--', alpha=0.5, linewidth=2)
        axes.set_xlabel('Pulse Number')
        axes.set_ylabel('PRI (µs)')
        axes.set_title('Staggered PRI - Multiple Discrete Values (Bimodal Distribution)')
        axes.grid(axis='y')
    
    plt.tight_layout()
    plt.savefig('/tmp/pri_staggered.png', dpi=100)
    print(f"\nPlot saved to /tmp/pri_staggered.png")
    
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Multiple modes in PRI histogram = Staggered PRIs")
    print(f"  ✓ Discrete jumps between fixed values")
    print(f"  ✓ Used for: Clutter rejection, blind speed elimination")
    print(f"  ✓ Typical of: Air defense, fire control radars")


if __name__ == "__main__":
    example_constant_pri()
    example_jittered_pri()
    example_staggered_pri()
    
    print("\n" + "="*70)
    print("SUMMARY: PRI TELLS YOU ABOUT RADAR ANTI-JAMMING & CLUTTER REJECTION")
    print("="*70)
    print("""
PRI Behavior                 → Radar Capability
─────────────────────────────────────────────────────────────────
Constant, sharp peak        → Simple radar (vulnerable)
Random ±% jitter            → Anti-jamming ECCM
Discrete values (staggered) → Anti-clutter capability
Very fast variation         → Low probability intercept (LPI)
    """)
