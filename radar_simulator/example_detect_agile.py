"""
Example 2: Frequency Agile Radar Detection
===========================================
Demonstrates how to detect and characterize frequency-hopping radar signals.
Relevant for ESM (Electronic Support Measures) applications.
"""

import sys
sys.path.insert(0, '/home/nikhil/PycharmProjects/COGNITIVE EW-AI/radar_simulator')

import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
from pulse_radar import RadarParameters, PulseRadar
from agile_radar import AgileRadarParameters, AgileRadarSimulator, FrequencyHoppingPattern, PRIPattern
from noise_clutter import NoiseParameters, ThermalNoiseGenerator, ClutterGenerator, ClutterParameters

def example_detect_agile_radar():
    """Detect and analyze frequency-agile radar signal."""
    
    print("\n" + "="*80)
    print("EXAMPLE 2: FREQUENCY AGILE RADAR DETECTION (ESM)")
    print("="*80)
    
    # Define the enemy radar
    enemy_radar = RadarParameters(
        carrier_freq=10.5e9,  # X-band
        pulse_duration=0.6e-6,
        pri=100e-6,           # 10 kHz PRF
        peak_power=1.5e6,     # 1.5 MW
        tx_gain=38.0,
    )
    
    # Enemy's agility parameters (unknown to ESM)
    enemy_agile = AgileRadarParameters(
        base_frequency=10.5e9,
        frequency_band_hz=600e6,  # ±300 MHz (unknown to ESM)
        num_frequency_bins=20,
        dwell_time_pulses=6,
        base_pri=100e-6,
        pri_variation_percent=0.0,  # Constant PRF
        num_pulses=120,  # 12 ms CPI
        hopping_pattern=FrequencyHoppingPattern.PSEUDO_RANDOM,  # Unknown pattern
        pri_pattern=PRIPattern.CONSTANT,
    )
    
    # Create enemy simulator
    enemy_sim = AgileRadarSimulator(enemy_radar, enemy_agile)
    
    print("\nEnemy Radar Configuration (Unknown to ESM):")
    agility_report = enemy_sim.get_agility_report()
    print(f"  Frequency Range: {agility_report['frequency_hopping']['min_freq_ghz']:.3f} - "
          f"{agility_report['frequency_hopping']['max_freq_ghz']:.3f} GHz")
    print(f"  Bandwidth: {agility_report['frequency_hopping']['bandwidth_mhz']:.0f} MHz")
    print(f"  Number of Frequency Bins: {agility_report['frequency_hopping']['num_frequency_bins']}")
    print(f"  Dwell Time: {agility_report['frequency_hopping']['dwell_time_pulses']} pulses")
    print(f"  CPI Duration: {agility_report['cpi_characteristics']['cpi_duration_ms']:.1f} ms")
    
    # ESM Receiver generates synthetic received signal
    print("\n[ESM Receiver Processing...]")
    
    # Generate enemy's transmitted signal
    gen_enemy = PulseRadar(enemy_radar, sampling_rate=200e6)
    
    # Generate signal with frequency hopping
    num_hops = len(np.unique(enemy_sim.frequencies))
    signal_agile = np.zeros(int(enemy_sim.pri_controller.get_cpi_duration() * 200e6), dtype=complex)
    
    for pulse_idx in range(len(enemy_sim.frequencies)):
        freq = enemy_sim.frequencies[pulse_idx]
        pri = enemy_sim.pris[pulse_idx]
        
        # Generate pulse
        pulse_samples = int(np.ceil(enemy_radar.pulse_duration * 200e6))
        t_pulse = np.arange(pulse_samples) / 200e6
        
        carrier = np.exp(1j * 2 * np.pi * freq * t_pulse)
        envelope = np.hamming(pulse_samples)
        pulse = carrier * envelope * 500
        
        # Place in signal
        pri_samples = int(np.ceil(pri * 200e6))
        start_idx = pulse_idx * pri_samples
        end_idx = min(start_idx + pulse_samples, len(signal_agile))
        actual_len = end_idx - start_idx
        signal_agile[start_idx:end_idx] = pulse[:actual_len]
    
    # Add noise
    noise_gen = ThermalNoiseGenerator(NoiseParameters(
        noise_figure_db=7.0,
        receiver_bandwidth=10e6,  # Wide ESM receiver
    ))
    noise = noise_gen.generate(len(signal_agile), seed=42) * 100
    
    received = signal_agile + noise
    
    # ESM Analysis 1: Time-Frequency Spectrogram
    print("\n✓ Computing time-frequency spectrogram...")
    f, t_spec, Sxx = signal.spectrogram(received, fs=200e6, nperseg=1024, noverlap=512)
    
    # ESM Analysis 2: Peak frequency detection
    print("✓ Detecting frequency hops...")
    power_spec = np.mean(10*np.log10(Sxx + 1e-10), axis=0)
    
    freq_hops_detected = []
    for t_idx, t_val in enumerate(t_spec):
        # Find peak frequency in this time window
        power_this_time = 10*np.log10(Sxx[:, t_idx] + 1e-10)
        peak_freq_idx = np.argmax(power_this_time)
        peak_freq = f[peak_freq_idx]
        
        # Only record if strong signal
        if power_this_time[peak_freq_idx] > (np.mean(power_this_time) + 5):
            freq_hops_detected.append((t_val, peak_freq))
    
    # ESM Analysis 3: PRI estimation via pulse detection
    print("✓ Estimating PRI via pulse envelope correlation...")
    envelope = np.abs(signal_agile)
    
    # Simple pulse detection: find peaks
    threshold = np.mean(envelope) + 2*np.std(envelope)
    peaks = []
    for i in range(len(envelope)-1):
        if envelope[i] > threshold and envelope[i] > envelope[i-1] and envelope[i] > envelope[i+1]:
            peaks.append(i)
    
    # Estimate PRI from peak spacing
    if len(peaks) > 10:
        pri_samples = np.diff(peaks[1:100])  # Skip first, use first 100
        pri_estimated = np.median(pri_samples) / 200e6  # Convert to seconds
        print(f"  Estimated PRI: {pri_estimated*1e6:.1f} µs (actual: {enemy_radar.pri*1e6:.1f} µs)")
        print(f"  Estimated PRF: {1/pri_estimated/1000:.2f} kHz (actual: {enemy_radar.prf/1000:.2f} kHz)")
    
    # Plotting
    fig = plt.figure(figsize=(16, 12))\n    \n    # Spectrogram\n    ax1 = plt.subplot(3, 2, 1)\n    Sxx_db = 10*np.log10(Sxx + 1e-10)\n    im1 = ax1.pcolormesh(t_spec*1e3, f/1e9, Sxx_db, shading='auto', cmap='viridis', vmin=-30, vmax=10)\n    ax1.set_ylabel('Frequency (GHz)', fontsize=11)\n    ax1.set_title('ESM: Time-Frequency Spectrogram (Frequency Hops Visible)', fontsize=12, fontweight='bold')\n    plt.colorbar(im1, ax=ax1, label='Power (dB)')\n    \n    # Detected frequency hops\n    ax2 = plt.subplot(3, 2, 2)\n    if freq_hops_detected:\n        hops_t = [h[0] for h in freq_hops_detected]\n        hops_f = [h[1]/1e9 for h in freq_hops_detected]\n        ax2.scatter(hops_t*1e3, hops_f, c='r', s=50, marker='o', alpha=0.7, label='Detected')\n    ax2.scatter(enemy_sim.pulse_times*1e3, enemy_sim.frequencies/1e9, c='b', s=20, marker='.', alpha=0.3, label='Actual')\n    ax2.set_xlabel('Time (ms)', fontsize=11)\n    ax2.set_ylabel('Frequency (GHz)', fontsize=11)\n    ax2.set_title('Frequency Hop Detection Results', fontsize=12, fontweight='bold')\n    ax2.grid(True, alpha=0.3)\n    ax2.legend()\n    \n    # Pulse train (envelope)\n    ax3 = plt.subplot(3, 2, 3)\n    t_env = np.arange(len(envelope)) / 200e6 * 1000  # ms\n    ax3.plot(t_env, envelope, 'b-', linewidth=0.5, alpha=0.7)\n    ax3.axhline(threshold, color='r', linestyle='--', linewidth=2, label='Detection Threshold')\n    ax3.scatter([p/200e6*1000 for p in peaks[::10]], [envelope[p] for p in peaks[::10]], \n               color='r', s=20, marker='x', alpha=0.7, label='Detected Peaks')\n    ax3.set_xlabel('Time (ms)', fontsize=11)\n    ax3.set_ylabel('Envelope Amplitude', fontsize=11)\n    ax3.set_title('Pulse Envelope Detection', fontsize=12, fontweight='bold')\n    ax3.grid(True, alpha=0.3)\n    ax3.legend()\n    \n    # PRI histogram\n    ax4 = plt.subplot(3, 2, 4)\n    if len(pri_samples) > 0:\n        ax4.hist(pri_samples / 200e6 * 1e6, bins=30, edgecolor='black', alpha=0.7, color='steelblue')\n        ax4.axvline(enemy_radar.pri*1e6, color='r', linestyle='--', linewidth=2, label='Actual')\n        ax4.axvline(np.median(pri_samples)/200e6*1e6, color='g', linestyle='--', linewidth=2, label='Estimated')\n    ax4.set_xlabel('PRI (µs)', fontsize=11)\n    ax4.set_ylabel('Count', fontsize=11)\n    ax4.set_title('PRI Distribution (from Pulse Detection)', fontsize=12, fontweight='bold')\n    ax4.grid(True, alpha=0.3, axis='y')\n    ax4.legend()\n    \n    # Signal amplitude time series\n    ax5 = plt.subplot(3, 2, 5)\n    ax5.plot(t_env[:5000], np.abs(signal_agile[:int(5000*200e6/1000)]), 'b-', linewidth=0.5, alpha=0.7, label='Signal')\n    ax5.plot(t_env[:5000], np.abs(received[:int(5000*200e6/1000)]), 'r-', linewidth=0.5, alpha=0.7, label='Signal+Noise')\n    ax5.set_xlabel('Time (ms)', fontsize=11)\n    ax5.set_ylabel('Amplitude', fontsize=11)\n    ax5.set_title('Received Signal (with Noise)', fontsize=12, fontweight='bold')\n    ax5.grid(True, alpha=0.3)\n    ax5.legend()\n    \n    # Frequency bin usage\n    ax6 = plt.subplot(3, 2, 6)\n    unique_freqs, counts = np.unique(enemy_sim.frequencies, return_counts=True)\n    bin_centers_ghz = unique_freqs / 1e9\n    ax6.bar(bin_centers_ghz, counts, width=(unique_freqs[1]-unique_freqs[0])/1e9*0.8, \n           edgecolor='black', alpha=0.7, color='steelblue')\n    ax6.set_xlabel('Frequency (GHz)', fontsize=11)\n    ax6.set_ylabel('Pulses per Frequency Bin', fontsize=11)\n    ax6.set_title('Frequency Bin Usage Distribution', fontsize=12, fontweight='bold')\n    ax6.grid(True, alpha=0.3, axis='y')\n    \n    plt.tight_layout()\n    plt.savefig('/tmp/example_detect_agile.png', dpi=150, bbox_inches='tight')\n    plt.show()\n    \n    print(f\"\\n✓ Analysis complete.\")\n    print(f\"  Detected {len(peaks)} pulses\")\n    print(f\"  Detected {len(freq_hops_detected)} frequency observations\")\n    print(f\"  Unique frequencies observed: {len(np.unique([h[1] for h in freq_hops_detected])) if freq_hops_detected else 0}\")\n    print(f\"  Actual unique frequencies: {num_hops}\")\n    print(f\"\\n✓ Plot saved to /tmp/example_detect_agile.png\")\n\n\nif __name__ == '__main__':\n    example_detect_agile_radar()
