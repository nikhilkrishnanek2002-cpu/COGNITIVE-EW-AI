"""
Example 3: Modulation Detection - Identify Signal Types
======================================================

Detect and classify radar modulation types:
- Unmodulated (CW)
- LFM (Linear Frequency Modulation / Chirp)
- PSK (Phase Shift Keying)
- FSK (Frequency Shift Keying)
- AM (Amplitude Modulation)

Uses:
- Instantaneous frequency (time-derivative of phase)
- Instantaneous amplitude (envelope)
- Chirp rate detection
- Phase discontinuity detection
"""

import numpy as np
import matplotlib.pyplot as plt
from pulse_radar import RadarParameters, PulseRadar
from signal_analysis import ModulationDetector
from noise_clutter import ClutterGenerator, ClutterParameters

def example_unmodulated():
    """
    Simple unmodulated radar pulse.
    
    Physical scenario:
    - Basic surveillance radar
    - CW carrier with no frequency/phase variation within pulse
    """
    print("\n" + "="*70)
    print("SCENARIO 1: UNMODULATED RADAR (CW CARRIER)")
    print("="*70)
    
    params = RadarParameters(
        carrier_freq=3e9,
        pulse_duration=2e-6,
        pri=100e-6,
    )
    
    radar = PulseRadar(params)
    
    # Unmodulated rectangular pulses
    pulse = radar.rectangular_pulse()
    signal = np.tile(pulse, 20)  # Repeat
    
    # Add noise
    noise = np.random.randn(len(signal)) / 5
    signal = signal + noise
    
    # Detect modulation
    detector = ModulationDetector(signal, radar.fs)
    
    # Instantaneous frequency (should be constant)
    times_f, inst_freqs = detector.instantaneous_frequency()
    
    # Instantaneous amplitude (should be constant in pulse, 0 outside)
    times_a, amplitudes = detector.instantaneous_amplitude()
    
    # Modulation classification
    scores = detector.modulation_classification()
    
    print(f"Instantaneous Frequency Analysis:")
    print(f"  Mean frequency:  {np.mean(inst_freqs)/1e9:.4f} GHz")
    print(f"  Freq std dev:    {np.std(inst_freqs)/1e6:.2f} MHz")
    print(f"  Freq variation:  {(np.std(inst_freqs)/np.abs(np.mean(inst_freqs)))*100:.4f}%")
    
    print(f"\nInstantaneous Amplitude Analysis:")
    print(f"  Max amplitude:   {np.max(amplitudes):.4f}")
    print(f"  Min amplitude:   {np.min(amplitudes):.4f}")
    print(f"  Amp variation:   {(np.std(amplitudes)/np.mean(amplitudes))*100:.4f}%")
    
    print(f"\nModulation Classification Scores:")
    for mod_type, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        print(f"  {mod_type:15s}: {score:.3f}")
    
    # Plot
    fig, axes = plt.subplots(3, 1, figsize=(12, 8))
    
    # Time domain signal
    axes[0].plot(times_a[:5000]*1e6, signal[:5000])
    axes[0].set_xlabel('Time (µs)')
    axes[0].set_ylabel('Amplitude')
    axes[0].set_title('Unmodulated Radar Signal - Time Domain')
    axes[0].grid()
    
    # Instantaneous frequency (should be flat)
    axes[1].plot(times_f[:5000]*1e6, inst_freqs[:5000]/1e9, linewidth=0.5)
    axes[1].axhline(params.carrier_freq/1e9, color='r', linestyle='--', label='Expected carrier')
    axes[1].set_xlabel('Time (µs)')
    axes[1].set_ylabel('Frequency (GHz)')
    axes[1].set_title('Instantaneous Frequency - Flat = Unmodulated')
    axes[1].legend()
    axes[1].grid()
    
    # Instantaneous amplitude (should show pulse envelope)
    axes[2].plot(times_a[:5000]*1e6, amplitudes[:5000])
    axes[2].set_xlabel('Time (µs)')
    axes[2].set_ylabel('Amplitude')
    axes[2].set_title('Instantaneous Amplitude (Envelope) - Rectangular Pulse')
    axes[2].grid()
    
    plt.tight_layout()
    plt.savefig('/tmp/modulation_unmodulated.png', dpi=100)
    print(f"\nPlot saved to /tmp/modulation_unmodulated.png")
    
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Flat instantaneous frequency = No frequency modulation")
    print(f"  ✓ Low frequency variation = CW carrier")
    print(f"  ✓ Rectangular amplitude = Simple unmodulated pulse")
    print(f"  ✓ Typical of: Search radar, target designation")


def example_lfm_modulation():
    """
    LFM (Linear Frequency Modulation) chirp radar.
    
    Physical scenario:
    - Pulse compression radar
    - Frequency sweeps linearly from f1 to f2
    - Better range resolution after compression
    """
    print("\n" + "="*70)
    print("SCENARIO 2: LFM CHIRP MODULATION")
    print("="*70)
    
    params = RadarParameters(
        carrier_freq=10e9,
        pulse_duration=1e-6,
        pri=50e-6,
    )
    
    radar = PulseRadar(params)
    
    # LFM chirp with 200 MHz bandwidth
    chirp_bandwidth = 200e6
    pulse = radar.lfm_chirp_pulse(bandwidth=chirp_bandwidth)
    
    signal = np.tile(pulse, 30)  # Repeat
    
    # Add noise
    noise = np.random.randn(len(signal)) / 5
    signal = signal + noise
    
    # Detect modulation
    detector = ModulationDetector(signal, radar.fs)
    
    # Instantaneous frequency (should sweep linearly)
    times_f, inst_freqs = detector.instantaneous_frequency()
    
    # Chirp detection
    is_chirp, chirp_rate, linearity = detector.chirp_detection()
    
    # Modulation classification
    scores = detector.modulation_classification()
    
    print(f"Chirp Detection:")
    print(f"  Is LFM chirp:    {is_chirp}")
    print(f"  Chirp rate:      {chirp_rate/1e9:.2f} GHz/sec")
    print(f"  Linearity:       {linearity:.4f}")
    
    print(f"\nModulation Classification Scores:")
    for mod_type, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        print(f"  {mod_type:15s}: {score:.3f}")
    
    # Calculate actual chirp rate from bandwidth and pulse duration
    actual_chirp_rate = chirp_bandwidth / params.pulse_duration
    print(f"\nChirp Rate Comparison:")
    print(f"  Detected:  {chirp_rate/1e9:.2f} GHz/sec")
    print(f"  Expected:  {actual_chirp_rate/1e9:.2f} GHz/sec")
    
    # Plot
    fig, axes = plt.subplots(3, 1, figsize=(12, 8))
    
    # Time domain (chirp pulse shows increasing frequency)
    pulse_time = np.arange(len(pulse)) / radar.fs
    axes[0].plot(pulse_time*1e6, np.real(pulse))
    axes[0].set_xlabel('Time (µs)')
    axes[0].set_ylabel('Amplitude')
    axes[0].set_title('LFM Chirp Signal - Frequency Increases Over Pulse Duration')
    axes[0].grid()
    
    # Spectrogram (diagonal line = chirp)
    from scipy import signal as sp_signal
    f, t, Sxx = sp_signal.spectrogram(signal, fs=radar.fs, nperseg=256)
    axes[1].pcolormesh(t*1e6, f/1e9, 10*np.log10(Sxx + 1e-10), shading='auto', cmap='jet')
    axes[1].set_ylabel('Frequency (GHz)')
    axes[1].set_xlabel('Time (µs)')
    axes[1].set_title('Spectrogram - Diagonal Line = Linear Chirp')
    axes[1].set_ylim([params.carrier_freq/1e9 - 0.2, params.carrier_freq/1e9 + 0.2])
    
    # Instantaneous frequency (should be linear)
    # Filter to single pulse duration
    pulse_len_samples = int(params.pulse_duration * radar.fs)
    axes[2].plot(times_f[:pulse_len_samples]*1e6, inst_freqs[:pulse_len_samples]/1e9, linewidth=1)
    
    # Fit line
    x_fit = np.linspace(0, params.pulse_duration, 100)
    y_fit = (params.carrier_freq + chirp_bandwidth/2 * np.linspace(-1, 1, 100))/1e9
    axes[2].plot(x_fit*1e6, y_fit, 'r--', linewidth=2, label='Linear fit')
    axes[2].set_xlabel('Time (µs)')
    axes[2].set_ylabel('Frequency (GHz)')
    axes[2].set_title('Instantaneous Frequency - Linear Sweep = LFM Chirp')
    axes[2].legend()
    axes[2].grid()
    
    plt.tight_layout()
    plt.savefig('/tmp/modulation_lfm.png', dpi=100)
    print(f"\nPlot saved to /tmp/modulation_lfm.png")
    
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Linearly increasing instantaneous frequency = LFM chirp")
    print(f"  ✓ Diagonal line in spectrogram = Chirp sweep")
    print(f"  ✓ Bandwidth = {chirp_bandwidth/1e6:.0f} MHz over {params.pulse_duration*1e6:.2f} µs")
    print(f"  ✓ Used in: Pulse compression radar, fire control")
    print(f"  ✓ Advantage: Better range resolution after pulse compression")


def example_psk_modulation():
    """
    PSK (Phase Shift Keying) modulation.
    
    Physical scenario:
    - Digital modulation (binary phase shifts)
    - BPSK: 0° or 180° phase shifts
    - Used in: SAM guidance, precision measurement
    """
    print("\n" + "="*70)
    print("SCENARIO 3: PSK MODULATION (PHASE SHIFT KEYING)")
    print("="*70)
    
    params = RadarParameters(
        carrier_freq=10e9,
        pulse_duration=1e-6,
        pri=20e-6,
    )
    
    radar = PulseRadar(params)
    
    # Create BPSK signal (random phase shifts)
    pulse_rate = radar.fs
    symbols = np.random.choice([-1, 1], size=int(params.pri * radar.fs * 30))
    
    # Upsample each symbol
    symbol_duration_samples = int(params.pri * radar.fs / 20)  # 20 symbols per PRI
    signal = np.repeat(symbols, symbol_duration_samples)
    
    # Modulate onto carrier
    t = np.arange(len(signal)) / radar.fs
    carrier = np.exp(1j * 2 * np.pi * params.carrier_freq * t)
    signal = signal * carrier[:len(signal)]
    
    # Add noise
    noise = np.random.randn(len(signal)) / 5
    signal = signal + noise
    
    # Detect modulation
    detector = ModulationDetector(signal, radar.fs)
    
    # PSK detection
    is_psk, jump_mags, psk_conf = detector.phase_shift_detection()
    
    # Modulation classification
    scores = detector.modulation_classification()
    
    print(f"PSK Detection:")
    print(f"  Is PSK modulation:  {is_psk}")
    print(f"  Phase jump magnitudes: {len(jump_mags)} jumps detected")
    print(f"  Confidence:          {psk_conf:.4f}")
    
    print(f"\nModulation Classification Scores:")
    for mod_type, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        print(f"  {mod_type:15s}: {score:.3f}")
    
    # Plot
    fig, axes = plt.subplots(2, 1, figsize=(12, 6))
    
    # Phase over time (should show jumps)
    analytic = detector.signal
    phase = np.unwrap(np.angle(analytic))
    
    axes[0].plot(np.arange(len(phase[:5000]))/radar.fs*1e6, phase[:5000])
    axes[0].set_xlabel('Time (µs)')
    axes[0].set_ylabel('Phase (radians)')
    axes[0].set_title('Phase Over Time - Discontinuities = Phase Modulation')
    axes[0].grid()
    
    # Phase differences (shows jumps)
    phase_diff = np.diff(phase)
    # Wrap to ±π
    phase_diff = np.arctan2(np.sin(phase_diff), np.cos(phase_diff))
    
    axes[1].plot(np.arange(len(phase_diff[:5000]))/radar.fs*1e6, phase_diff[:5000]*180/np.pi)
    axes[1].axhline(180, color='r', linestyle='--', alpha=0.5, label='180° = BPSK')
    axes[1].axhline(-180, color='r', linestyle='--', alpha=0.5)
    axes[1].set_xlabel('Time (µs)')
    axes[1].set_ylabel('Phase Change (degrees)')
    axes[1].set_title('Phase Discontinuities - BPSK Detection')
    axes[1].legend()
    axes[1].grid()
    
    plt.tight_layout()
    plt.savefig('/tmp/modulation_psk.png', dpi=100)
    print(f"\nPlot saved to /tmp/modulation_psk.png")
    
    print(f"\n📊 INTERPRETATION:")
    print(f"  ✓ Phase jumps near ±180° = BPSK modulation")
    print(f"  ✓ Phase discontinuities at symbol boundaries")
    print(f"  ✓ Used in: SAM guidance radar, precision measurement")
    print(f"  ✓ Advantage: Provides extra information channel")


if __name__ == "__main__":
    example_unmodulated()
    example_lfm_modulation()
    example_psk_modulation()
    
    print("\n" + "="*70)
    print("SUMMARY: MODULATION TYPE REVEALS RADAR FUNCTION")
    print("="*70)
    print("""
Modulation Type     → Radar Function & Capability
─────────────────────────────────────────────────────────────────
Unmodulated CW      → Simple surveillance radar
LFM Chirp           → Pulse compression, precise range measurement
PSK/BPSK            → SAM guidance, precision measurement
FSK                 → Frequency-coded identification
AM                  → Older radars, target tracking
    """)
