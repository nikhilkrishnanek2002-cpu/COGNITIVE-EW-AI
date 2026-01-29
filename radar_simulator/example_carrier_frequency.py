"""
Example 1: Carrier Frequency Estimation - Complete Demonstration
================================================================

This example shows all methods for carrier frequency estimation:
- FFT method (fast, works for narrowband signals)
- Welch method (robust to noise)
- STFT method (tracks frequency over time)
- Phase unwrapping method (highly accurate for long signals)

Radar behavior interpretation:
- Stable carrier → simple non-agile radar
- Hopping carrier → frequency-agile radar (anti-jamming)
- Drifting carrier → temperature/aging effects
"""

import numpy as np
import matplotlib.pyplot as plt
from pulse_radar import RadarParameters, PulseRadar
from signal_analysis import CarrierFrequencyEstimator

# ============================================================================
# SCENARIO: Detect unknown radar carrier frequency and hopping pattern
# ============================================================================

def example_constant_carrier():
    """
    Simple non-agile radar (constant carrier frequency).
    
    Physical scenario:
    - Early warning radar searching for targets
    - Simple, non-jammable target, but vulnerable to detection
    - Transmits on fixed frequency
    """
    print("\n" + "="*70)
    print("SCENARIO 1: CONSTANT CARRIER (NON-AGILE RADAR)")
    print("="*70)
    
    # Create simple surveillance radar at S-band
    params = RadarParameters(
        carrier_freq=3e9,  # S-band: 3 GHz
        pulse_duration=2e-6,  # 2 µs pulse
        pri=100e-6,  # 100 µs PRI
        peak_power=100e3,  # 100 kW
    )
    
    radar = PulseRadar(params)
    
    # Generate pulse train (single CPI)
    pulse_train = radar.generate_pulse_train(num_pulses=100)
    
    # Add Gaussian noise (10 dB SNR)
    noise = np.random.randn(len(pulse_train)) / 3.16
    signal = pulse_train + noise
    
    # Estimate carrier frequency
    estimator = CarrierFrequencyEstimator(signal, radar.fs)
    
    # Method 1: FFT
    fft_freq, fft_conf, _ = estimator.fft_method()
    print(f"FFT Method:")
    print(f"  Estimated frequency: {fft_freq/1e9:.4f} GHz")
    print(f"  Actual frequency:    {params.carrier_freq/1e9:.4f} GHz")
    print(f"  Error:               {abs(fft_freq - params.carrier_freq)/1e6:.2f} kHz")
    print(f"  Confidence:          {fft_conf:.2f}")
    
    # Method 2: Welch (more robust)
    welch_freq, welch_conf = estimator.welch_method()
    print(f"\nWelch Method:")
    print(f"  Estimated frequency: {welch_freq/1e9:.4f} GHz")
    print(f"  Confidence (SNR):    {welch_conf:.2f}")
    
    # Method 3: Phase unwrapping (most accurate)
    phase_freq, coherence = estimator.phase_unwrapping_method()
    print(f"\nPhase Unwrapping Method:")
    print(f"  Estimated frequency: {phase_freq/1e9:.4f} GHz")
    print(f"  Coherence:           {coherence:.4f}")
    
    # Radar behavior interpretation
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Single frequency = Non-frequency-agile radar")
    print(f"  ✓ Easy to detect (fixed frequency)")
    print(f"  ✓ Low anti-jamming capability")
    print(f"  ✓ Typical of: Early warning radar, gap-filler radar")


def example_frequency_hopping():
    """
    Modern frequency-agile radar with hopping.
    
    Physical scenario:
    - Air defense radar with anti-jamming
    - Hops between discrete frequencies
    - Harder to detect and jam
    """
    print("\n" + "="*70)
    print("SCENARIO 2: FREQUENCY HOPPING (AGILE RADAR)")
    print("="*70)
    
    params = RadarParameters(
        carrier_freq=10e9,  # X-band
        pulse_duration=0.5e-6,
        pri=20e-6,
    )
    
    radar = PulseRadar(params)
    
    # Create frequency hopping by synthesizing multiple carrier frequencies
    hop_frequencies = np.array([9.5e9, 10.0e9, 10.5e9, 11.0e9])  # 4 hop channels
    num_pulses_per_hop = 25
    
    signal_parts = []
    time_vector = []
    current_time = 0
    
    for freq_idx, freq in enumerate(hop_frequencies):
        # Adjust carrier frequency for this hop
        params_hop = RadarParameters(
            carrier_freq=freq,
            pulse_duration=params.pulse_duration,
            pri=params.pri,
        )
        radar_hop = PulseRadar(params_hop)
        
        # Generate pulses at this frequency
        pulses = radar_hop.generate_pulse_train(num_pulses_per_hop)
        
        signal_parts.append(pulses)
        time_vector.extend(np.arange(len(pulses)))
        current_time += len(pulses)
    
    # Concatenate
    signal = np.concatenate(signal_parts)
    
    # Add noise
    noise = np.random.randn(len(signal)) / 3.16
    signal = signal + noise
    
    # STFT analysis (best for hopping radar)
    estimator = CarrierFrequencyEstimator(signal, radar.fs)
    mean_freq, frequencies, times, spectrogram = estimator.stft_method(nperseg=256)
    
    print(f"Frequency Hopping Analysis:")
    print(f"  Mean frequency:      {mean_freq/1e9:.4f} GHz")
    print(f"  Number of hops detected: {len(np.unique(np.round(frequencies/1e8)*1e8))} channels")
    print(f"  Time resolution:     {times[1]-times[0]:.2e} seconds")
    
    # Plot spectrogram
    plt.figure(figsize=(12, 4))
    plt.pcolormesh(times, frequencies/1e9, 10*np.log10(spectrogram + 1e-10), shading='auto', cmap='jet')
    plt.ylabel('Frequency (GHz)')
    plt.xlabel('Time (s)')
    plt.title('Frequency Hopping Radar - STFT Spectrogram')
    plt.colorbar(label='Power (dB)')
    plt.tight_layout()
    plt.savefig('/tmp/stft_hopping.png', dpi=100)
    print(f"  Plot saved to /tmp/stft_hopping.png")
    
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Multiple frequency lines = Frequency hopping")
    print(f"  ✓ Discrete jumps = Synchronous hopping (not chirp)")
    print(f"  ✓ Hop rate = {1/(times[1]-times[0])/num_pulses_per_hop:.1f} hops/second")
    print(f"  ✓ Hop channels = {len(hop_frequencies)}")
    print(f"  ✓ Anti-jamming radar (modern air defense)")


def example_lfm_chirp():
    """
    LFM (Linear Frequency Modulation) chirp pulse.
    
    Physical scenario:
    - Pulse compression radar
    - Each pulse sweeps across bandwidth
    - Better range resolution via compression
    """
    print("\n" + "="*70)
    print("SCENARIO 3: LFM CHIRP MODULATION")
    print("="*70)
    
    params = RadarParameters(
        carrier_freq=10e9,  # X-band
        pulse_duration=1e-6,
        pri=50e-6,
    )
    
    radar = PulseRadar(params)
    
    # Generate LFM chirp pulse (200 MHz bandwidth)
    pulse = radar.lfm_chirp_pulse(bandwidth=200e6)
    
    # Repeat to create CPI
    signal = np.tile(pulse, 50)
    
    # Add noise
    noise = np.random.randn(len(signal)) / 5
    signal = signal + noise
    
    # STFT analysis
    estimator = CarrierFrequencyEstimator(signal, radar.fs)
    mean_freq, frequencies, times, spectrogram = estimator.stft_method(nperseg=256)
    
    print(f"LFM Chirp Analysis:")
    print(f"  Mean frequency:      {mean_freq/1e9:.4f} GHz")
    print(f"  Bandwidth:           {(np.max(frequencies) - np.min(frequencies))/1e6:.1f} MHz")
    
    # Plot spectrogram showing linear sweep
    plt.figure(figsize=(12, 4))
    plt.pcolormesh(times, frequencies/1e9, 10*np.log10(spectrogram + 1e-10), shading='auto', cmap='jet')
    plt.ylabel('Frequency (GHz)')
    plt.xlabel('Time (s)')
    plt.title('LFM Chirp Radar - Linear Frequency Sweep (Diagonal Line)')
    plt.colorbar(label='Power (dB)')
    plt.tight_layout()
    plt.savefig('/tmp/stft_lfm.png', dpi=100)
    print(f"  Plot saved to /tmp/stft_lfm.png")
    
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Diagonal line in STFT = Linear frequency sweep (LFM)")
    print(f"  ✓ Frequency increases linearly with time")
    print(f"  ✓ Typical of: Pulse compression radar, SAM guidance")
    print(f"  ✓ Advantage: Better resolution than unmodulated (via pulse compression)")


if __name__ == "__main__":
    example_constant_carrier()
    example_frequency_hopping()
    example_lfm_chirp()
    
    print("\n" + "="*70)
    print("SUMMARY: CARRIER FREQUENCY TELLS YOU ABOUT RADAR BEHAVIOR")
    print("="*70)
    print("""
Frequency Behavior          → Radar Type
─────────────────────────────────────────────────────────────────
Stable carrier              → Simple non-agile radar (easy to detect)
Multiple discrete freqs     → Frequency hopping (anti-jamming capable)
Continuous sweep (diagonal) → LFM chirp (pulse compression, precise)
Rapid random jumps          → Chaotic hopping (low probability intercept)
Slow drift                  → Temperature/aging effects
    """)
