"""
Example 3: Physical Parameter Effects on Radar Performance
===========================================================
Demonstrates how key radar parameters affect detection, resolution, and range.
"""

import sys
sys.path.insert(0, '/home/nikhil/PycharmProjects/COGNITIVE EW-AI/radar_simulator')

import numpy as np
import matplotlib.pyplot as plt
from pulse_radar import RadarParameters, PulseRadar, RadarBand

def example_parameter_effects():
    """Demonstrate physical effects of radar parameters."""
    
    print("\n" + "="*80)
    print("EXAMPLE 3: RADAR PARAMETER EFFECTS")
    print("="*80)
    
    # Create comparison radars
    radars = {
        'Short Pulse (High Range Res)': RadarParameters(
            carrier_freq=10e9,
            pulse_duration=0.5e-6,   # Short: 0.5 µs
            pri=100e-6,
            peak_power=1e6,
        ),
        'Long Pulse (Low Range Res)': RadarParameters(
            carrier_freq=10e9,
            pulse_duration=2.0e-6,   # Long: 2 µs
            pri=100e-6,
            peak_power=1e6,
        ),
        'High PRF (Fast Update)': RadarParameters(
            carrier_freq=10e9,
            pulse_duration=0.5e-6,
            pri=50e-6,   # Short PRI: 20 kHz PRF
            peak_power=1e6,
        ),
        'Low PRF (Long Range)': RadarParameters(
            carrier_freq=10e9,
            pulse_duration=0.5e-6,
            pri=400e-6,  # Long PRI: 2.5 kHz PRF
            peak_power=1e6,
        ),
        'S-Band (Long Range)': RadarParameters(
            carrier_freq=3e9,   # S-band
            pulse_duration=1e-6,
            pri=300e-6,
            peak_power=5e6,     # More power at lower frequency
        ),
        'Ku-Band (High Res)': RadarParameters(
            carrier_freq=15e9,  # Ku-band
            pulse_duration=0.3e-6,
            pri=50e-6,
            peak_power=0.5e6,   # Less power at higher frequency
        ),
    }
    
    print("\n\" Parameter Comparison Table:\")\n    print(f\"{'Radar Type':<30} {'Frequency':<15} {'Pulse Dur.':<15} {'PRI':<15} {'Range Res.':<15} {'Max Range':<15}\")\n    print(\"-\" * 105)\n    \n    for name, radar in radars.items():\n        print(f\"{name:<30} {radar.carrier_freq/1e9:>6.1f} GHz     {radar.pulse_duration*1e6:>6.2f} µs    \"\n              f\"{radar.pri*1e6:>6.1f} µs    {radar.range_resolution:>8.1f} m      {radar.max_unambiguous_range/1000:>8.1f} km\")\n    \n    # Plotting effects\n    fig = plt.figure(figsize=(16, 12))\n    \n    # 1. Pulse Duration vs Range Resolution\n    ax1 = plt.subplot(2, 3, 1)\n    pulse_durations = np.logspace(-7, -5, 50)  # 0.1 to 10 µs\n    range_res = 3e8 * pulse_durations / 2  # c * τ / 2\n    ax1.loglog(pulse_durations*1e6, range_res, 'b-', linewidth=2.5)\n    for name, radar in list(radars.items())[:4]:\n        ax1.scatter(radar.pulse_duration*1e6, radar.range_resolution, s=100, alpha=0.7)\n    ax1.set_xlabel('Pulse Duration (µs)', fontsize=11)\n    ax1.set_ylabel('Range Resolution (m)', fontsize=11)\n    ax1.set_title('Range Resolution vs Pulse Duration', fontsize=12, fontweight='bold')\n    ax1.grid(True, alpha=0.3, which='both')\n    \n    # 2. PRI vs Unambiguous Range\n    ax2 = plt.subplot(2, 3, 2)\n    pris = np.logspace(-5, -3, 50)  # 10 to 1000 µs\n    unamb_range = 3e8 * pris / 2 / 1000  # Convert to km\n    ax2.loglog(pris*1e6, unamb_range, 'g-', linewidth=2.5)\n    for name, radar in radars.items():\n        ax2.scatter(radar.pri*1e6, radar.max_unambiguous_range/1000, s=100, alpha=0.7)\n    ax2.set_xlabel('PRI (µs)', fontsize=11)\n    ax2.set_ylabel('Max Unambiguous Range (km)', fontsize=11)\n    ax2.set_title('Unambiguous Range vs PRI', fontsize=12, fontweight='bold')\n    ax2.grid(True, alpha=0.3, which='both')\n    \n    # 3. Frequency vs Wavelength\n    ax3 = plt.subplot(2, 3, 3)\n    freqs = np.logspace(9, 10.5, 50)  # 1 to 30 GHz\n    wavelengths = 3e8 / freqs * 100  # Convert to cm\n    ax3.loglog(freqs/1e9, wavelengths, 'r-', linewidth=2.5)\n    for name, radar in radars.items():\n        ax3.scatter(radar.carrier_freq/1e9, radar.wavelength*100, s=100, alpha=0.7)\n    ax3.set_xlabel('Frequency (GHz)', fontsize=11)\n    ax3.set_ylabel('Wavelength (cm)', fontsize=11)\n    ax3.set_title('Wavelength vs Frequency', fontsize=12, fontweight='bold')\n    ax3.grid(True, alpha=0.3, which='both')\n    ax3.set_xlim([1, 20])\n    \n    # 4. Duty Cycle comparison\n    ax4 = plt.subplot(2, 3, 4)\n    names = list(radars.keys())\n    duty_cycles = [radars[name].duty_cycle*100 for name in names]\n    colors = ['blue' if dc < 5 else 'orange' if dc < 10 else 'red' for dc in duty_cycles]\n    ax4.bar(range(len(names)), duty_cycles, color=colors, edgecolor='black', alpha=0.7)\n    ax4.set_xticks(range(len(names)))\n    ax4.set_xticklabels(names, rotation=45, ha='right', fontsize=9)\n    ax4.set_ylabel('Duty Cycle (%)', fontsize=11)\n    ax4.set_title('Duty Cycle Comparison', fontsize=12, fontweight='bold')\n    ax4.grid(True, alpha=0.3, axis='y')\n    \n    # 5. Average Power vs Peak Power\n    ax5 = plt.subplot(2, 3, 5)\n    peak_powers = [radars[name].peak_power/1e6 for name in names]\n    avg_powers = [radars[name].average_power/1e3 for name in names]\n    \n    x = np.arange(len(names))\n    width = 0.35\n    ax5.bar(x - width/2, peak_powers, width, label='Peak Power', alpha=0.7, edgecolor='black')\n    ax5_twin = ax5.twinx()\n    ax5_twin.bar(x + width/2, avg_powers, width, label='Avg Power', alpha=0.7, \n                color='orange', edgecolor='black')\n    ax5.set_ylabel('Peak Power (MW)', fontsize=11)\n    ax5_twin.set_ylabel('Average Power (kW)', fontsize=11)\n    ax5.set_xticks(x)\n    ax5.set_xticklabels(names, rotation=45, ha='right', fontsize=9)\n    ax5.set_title('Peak vs Average Power', fontsize=12, fontweight='bold')\n    ax5.grid(True, alpha=0.3, axis='y')\n    \n    # 6. PRF and range tradeoff\n    ax6 = plt.subplot(2, 3, 6)\n    prfs = np.array([radars[name].prf/1000 for name in names])\n    max_ranges = np.array([radars[name].max_unambiguous_range/1000 for name in names])\n    \n    scatter = ax6.scatter(prfs, max_ranges, s=150, c=range(len(names)), cmap='viridis', \n                         alpha=0.7, edgecolor='black', linewidth=2)\n    \n    for i, name in enumerate(names):\n        ax6.annotate(name.split('(')[0].strip(), (prfs[i], max_ranges[i]), \n                    fontsize=8, ha='center', va='bottom')\n    \n    ax6.set_xlabel('PRF (kHz)', fontsize=11)\n    ax6.set_ylabel('Max Unambiguous Range (km)', fontsize=11)\n    ax6.set_title('PRF vs Max Range Trade-off', fontsize=12, fontweight='bold')\n    ax6.grid(True, alpha=0.3)\n    ax6.set_xscale('log')\n    \n    plt.tight_layout()\n    plt.savefig('/tmp/example_parameter_effects.png', dpi=150, bbox_inches='tight')\n    plt.show()\n    \n    print(\"\\n\" + \"=\"*80)\n    print(\"KEY PHYSICAL INSIGHTS\")\n    print(\"=\"*80)\n    \n    insights = [\n        \"\\n1. PULSE DURATION (τ):\",\n        \"   Range Resolution = c·τ/2 = 150·τ(µs) meters\",\n        \"   Shorter pulse → Better range resolution but less energy\",\n        \"   Tradeoff: Must increase power or number of pulses\",\n        \"\",\n        \"2. PRI (Pulse Repetition Interval):\",\n        \"   Unambiguous Range = c·PRI/2 = 150·PRI(µs) km\",\n        \"   Longer PRI → Longer range but slower scan rate\",\n        \"   Must balance: Coverage vs. update rate\",\n        \"\",\n        \"3. FREQUENCY SELECTION:\",\n        \"   Wavelength = c/f determines antenna size\",\n        \"   Higher frequency → Smaller wavelength → Smaller antenna\",\n        \"   But: Higher attenuation in rain, more path loss\",\n        \"   L-band: Long range, large antenna\",\n        \"   X-band: Fire control, compact system\",\n        \"   Ku-band: Precise tracking, minimal antenna\",\n        \"\",\n        \"4. DUTY CYCLE = τ × PRF:\",\n        \"   Peak power can be 10-100× average power\",\n        \"   Limited by: Transmitter thermal capacity\",\n        \"   Typical: 1-10% for radar (vs. 100% for continuous)\",\n        \"\",\n        \"5. DETECTION RANGE EQUATION:\",\n        \"   Received Power ∝ P_tx × f² × σ / R⁴\",\n        \"   Doubling range requires 16× more power\",\n        \"   Higher frequency has 6 dB range advantage (per octave)\",\n        \"   But range loss: ~1 dB per decade of frequency increase\",\n    ]\n    \n    for line in insights:\n        print(line)\n    \n    print(f\"\\n✓ Comparison plot saved to /tmp/example_parameter_effects.png\")\n\n\nif __name__ == '__main__':\n    example_parameter_effects()
