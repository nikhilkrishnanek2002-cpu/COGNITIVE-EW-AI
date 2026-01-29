"""
Example 1: Basic Radar Signal Generation
========================================
Simple pulse radar generation demonstrating core parameters.
"""

import sys
sys.path.insert(0, '/home/nikhil/PycharmProjects/COGNITIVE EW-AI/radar_simulator')

import numpy as np
import matplotlib.pyplot as plt
from pulse_radar import RadarParameters, RadarBand, PulseRadar

def example_basic_radar():
    """Generate and analyze basic pulse radar signal."""
    
    print("\n" + "="*80)
    print("EXAMPLE 1: BASIC RADAR SIGNAL GENERATION")
    print("="*80)
    
    # Create S-band surveillance radar
    radar = RadarParameters(
        carrier_freq=3.2e9,      # S-band (3.2 GHz)
        pulse_duration=1.0e-6,   # 1 microsecond
        pri=200e-6,              # 200 µs (5 kHz PRF)
        peak_power=2e6,          # 2 Megawatt
        tx_gain=32.0,
        rx_gain=32.0,
    )
    
    # Validate parameters
    radar.validate()
    
    # Print characteristics
    print("\nRadar Configuration:")
    print(f"  Frequency Band: S-band ({radar.carrier_freq/1e9:.2f} GHz)")
    print(f"  Wavelength: {radar.wavelength*100:.2f} cm")
    print(f"  Pulse Duration: {radar.pulse_duration*1e6:.2f} µs")
    print(f"  PRI: {radar.pri*1e6:.1f} µs")
    print(f"  PRF: {radar.prf/1000:.1f} kHz")
    print(f"  Duty Cycle: {radar.duty_cycle*100:.1f}%")
    print(f"  Peak Power: {radar.peak_power/1e6:.1f} MW")
    print(f"  Average Power: {radar.average_power/1e3:.1f} kW")
    
    print(f"\nPerformance Characteristics:")
    print(f"  Range Resolution: {radar.range_resolution:.1f} m")
    print(f"  Max Unambiguous Range: {radar.max_unambiguous_range/1000:.1f} km")
    print(f"  Detection Range (approx 10 m² RCS): {(radar.max_unambiguous_range * 10**0.25)/1000:.1f} km")
    
    # Generate pulse train
    gen = PulseRadar(radar, sampling_rate=100e6)
    signal, time = gen.generate_pulse_train(num_pulses=8)
    
    # Plot
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    
    # Time domain
    ax = axes[0, 0]
    ax.plot(time*1e6, np.abs(signal), 'b-', linewidth=1.5)
    ax.set_xlabel('Time (µs)')
    ax.set_ylabel('Amplitude (V)')
    ax.set_title('Pulse Train Envelope')
    ax.grid(True, alpha=0.3)
    
    # Frequency domain
    ax = axes[0, 1]
    fft = np.abs(np.fft.fft(signal))
    freq = np.fft.fftfreq(len(signal), 1/100e6) / 1e9
    ax.plot(freq, 20*np.log10(fft/np.max(fft) + 1e-10), 'b-', linewidth=1)
    ax.set_xlim([2.5, 4.0])
    ax.set_xlabel('Frequency (GHz)')
    ax.set_ylabel('Power (dB)')
    ax.set_title('Frequency Spectrum')
    ax.grid(True, alpha=0.3)
    
    # Single pulse detail
    ax = axes[1, 0]
    pulse_samples = int(np.ceil(radar.pulse_duration * 100e6))
    t_pulse = time[:pulse_samples] * 1e9
    ax.plot(t_pulse, signal[:pulse_samples].real, 'b-', linewidth=1, label='I (Real)')
    ax.plot(t_pulse, signal[:pulse_samples].imag, 'r-', linewidth=1, label='Q (Imag)')
    ax.set_xlabel('Time (ns)')
    ax.set_ylabel('Amplitude')
    ax.set_title('First Pulse (I/Q Components)')
    ax.grid(True, alpha=0.3)
    ax.legend()
    
    # Autocorrelation (range sidelobes)
    ax = axes[1, 1]
    autocorr = np.abs(np.correlate(signal[:pulse_samples], signal[:pulse_samples], mode='full'))
    autocorr_db = 20*np.log10(autocorr/np.max(autocorr) + 1e-10)
    lags = (np.arange(len(autocorr)) - len(autocorr)//2) * 3/100e6 * 1000  # Range in m
    ax.plot(lags, autocorr_db, 'b-', linewidth=1.5)
    ax.set_xlabel('Range (m)')
    ax.set_ylabel('Sidelobe Level (dB)')
    ax.set_title('Pulse Autocorrelation (Range Resolution)')
    ax.set_xlim([-500, 500])
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('/tmp/example_basic_radar.png', dpi=150, bbox_inches='tight')
    plt.show()
    
    print("\n✓ Example complete. Plot saved to /tmp/example_basic_radar.png")


if __name__ == '__main__':
    example_basic_radar()
