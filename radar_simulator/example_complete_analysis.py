"""
INTEGRATED EXAMPLE: Complete Radar Signal Analysis
===================================================

This example demonstrates the complete workflow:
1. Generate unknown radar signal (realistic scenario)
2. Extract all parameters (carrier, PRI, pulse width, modulation)
3. Classify radar based on extracted features
4. Generate identification report
"""

import numpy as np
import matplotlib.pyplot as plt
from pulse_radar import RadarParameters, PulseRadar
from noise_clutter import NoiseParameters, ThermalNoiseGenerator
from signal_analysis import (
    CarrierFrequencyEstimator,
    PRIExtractor,
    PulseWidthEstimator,
    ModulationDetector
)


def generate_unknown_radar_signal(radar_type: str = 'air_defense') -> tuple:
    """
    Generate realistic radar signal for analysis.
    
    Args:
        radar_type: 'simple', 'agile', 'lfm', 'lpi'
    
    Returns:
        (signal, sampling_rate, ground_truth_parameters)
    """
    
    if radar_type == 'simple':
        # Non-agile search radar (easy target)
        print("Generating: Non-agile search radar")
        params = RadarParameters(
            carrier_freq=3e9,  # S-band
            pulse_duration=2e-6,
            pri=100e-6,
            peak_power=50e3
        )
        radar = PulseRadar(params)
        pulse_train = radar.generate_pulse_train(num_pulses=150)
        
        ground_truth = {
            'type': 'Non-agile Search Radar',
            'carrier_freq': 3e9,
            'pri_behavior': 'Constant',
            'pulse_width': 2e-6,
            'modulation': 'Unmodulated CW'
        }
    
    elif radar_type == 'agile':
        # Frequency-hopping air defense radar
        print("Generating: Frequency-agile air defense radar")
        params = RadarParameters(
            carrier_freq=10e9,  # X-band
            pulse_duration=0.5e-6,
            pri=50e-6,
        )
        radar = PulseRadar(params)
        
        # Build hopping signal
        hop_frequencies = np.array([9.7e9, 10.0e9, 10.3e9, 10.6e9])
        num_pulses_per_hop = 30
        signal_parts = []
        
        for freq in hop_frequencies:
            params_hop = RadarParameters(
                carrier_freq=freq,
                pulse_duration=params.pulse_duration,
                pri=params.pri,
            )
            radar_hop = PulseRadar(params_hop)
            signal_parts.append(radar_hop.generate_pulse_train(num_pulses_per_hop))
        
        pulse_train = np.concatenate(signal_parts)
        
        ground_truth = {
            'type': 'Air Defense Radar (Frequency Hopping)',
            'carrier_freq': np.mean(hop_frequencies),
            'pri_behavior': 'Constant',
            'pulse_width': 0.5e-6,
            'modulation': 'Unmodulated CW',
            'frequency_hopping': True,
            'hop_frequencies': hop_frequencies.tolist()
        }
    
    elif radar_type == 'lfm':
        # Fire control radar with LFM
        print("Generating: Fire control radar (LFM chirp)")
        params = RadarParameters(
            carrier_freq=10e9,  # X-band
            pulse_duration=1e-6,
            pri=50e-6,
        )
        radar = PulseRadar(params)
        pulse = radar.lfm_chirp_pulse(bandwidth=200e6)
        pulse_train = np.tile(pulse, 50)
        
        ground_truth = {
            'type': 'Fire Control Radar (LFM)',
            'carrier_freq': 10e9,
            'pri_behavior': 'Constant',
            'pulse_width': 1e-6,
            'modulation': 'LFM Chirp',
            'bandwidth': 200e6,
            'chirp_rate': 200e6 / 1e-6
        }
    
    else:  # 'lpi'
        # Low probability intercept radar
        print("Generating: Low probability intercept radar")
        params = RadarParameters(
            carrier_freq=9.5e9,
            pulse_duration=0.3e-6,
            pri=30e-6,
        )
        radar = PulseRadar(params)
        
        # Jittered PRIs
        num_pulses = 200
        pri_base = params.pri
        jitter = np.random.uniform(-0.1, 0.1, num_pulses)  # ±10% jitter
        
        pulse_train = np.concatenate([
            radar.generate_pulse_train(num_pulses=1)
            for _ in range(num_pulses)
        ])
        
        ground_truth = {
            'type': 'Low Probability Intercept (LPI) Radar',
            'carrier_freq': 9.5e9,
            'pri_behavior': 'Jittered ±10%',
            'pulse_width': 0.3e-6,
            'modulation': 'LFM Chirp',
        }
    
    # Add thermal noise (15 dB SNR)
    snr_db = 15
    signal_power = np.mean(np.abs(pulse_train)**2)
    noise_power = signal_power / (10**(snr_db/10))
    noise = np.sqrt(noise_power) * np.random.randn(len(pulse_train))
    signal = pulse_train + noise
    
    return signal, params.fs, ground_truth


def analyze_unknown_radar(signal: np.ndarray, fs: float) -> dict:
    """
    Complete analysis pipeline for unknown radar.
    
    Returns:
        Dictionary with extracted parameters and classification
    """
    
    print("\n" + "="*70)
    print("RADAR SIGNAL ANALYSIS - COMPLETE EXTRACTION")
    print("="*70)
    
    results = {}
    
    # ========================================================================
    # 1. CARRIER FREQUENCY EXTRACTION
    # ========================================================================
    print("\n[1] CARRIER FREQUENCY EXTRACTION")
    print("─" * 70)
    
    estimator = CarrierFrequencyEstimator(signal, fs)
    
    # Multiple methods
    fft_freq, fft_conf, _ = estimator.fft_method()
    welch_freq, welch_conf = estimator.welch_method()
    stft_freq, stft_freqs, stft_times, stft_sx = estimator.stft_method(nperseg=512)
    phase_freq, phase_coherence = estimator.phase_unwrapping_method()
    
    # Average estimates
    carrier_freq = np.mean([fft_freq, welch_freq, stft_freq, phase_freq])
    
    print(f"FFT Method:              {fft_freq/1e9:.4f} GHz (confidence: {fft_conf:.2f})")
    print(f"Welch Method:            {welch_freq/1e9:.4f} GHz (confidence: {welch_conf:.2f})")
    print(f"STFT Method:             {stft_freq/1e9:.4f} GHz")
    print(f"Phase Unwrapping:        {phase_freq/1e9:.4f} GHz (coherence: {phase_coherence:.4f})")
    print(f"\n→ BEST ESTIMATE:         {carrier_freq/1e9:.4f} GHz")
    
    # Check for frequency hopping (STFT variance)
    stft_peak_freqs = stft_freqs[np.argmax(np.abs(stft_sx), axis=0)]
    freq_stability = np.std(stft_peak_freqs) / np.mean(np.abs(stft_peak_freqs))
    
    if freq_stability > 0.001:
        print(f"✓ FREQUENCY HOPPING DETECTED (stability: {freq_stability:.6f})")
        num_channels = len(np.unique(np.round(stft_peak_freqs/1e8)*1e8))
        print(f"  Estimated channels: {num_channels}")
    else:
        print(f"✓ STABLE CARRIER (non-agile radar)")
    
    results['carrier_freq'] = carrier_freq
    results['frequency_hopping'] = freq_stability > 0.001
    results['freq_stability'] = freq_stability
    
    # ========================================================================
    # 2. PRI EXTRACTION
    # ========================================================================
    print("\n[2] PRI EXTRACTION (Pulse Repetition Interval)")
    print("─" * 70)
    
    pri_extractor = PRIExtractor(signal, fs)
    
    # Multiple methods
    autocorr, lags, pri_autocorr = pri_extractor.envelope_autocorrelation()
    peak_times, _, pri_peaks = pri_extractor.peak_detection()
    freqs_peri, power_peri, pri_periodogram = pri_extractor.periodogram_method()
    
    pri_estimate = pri_autocorr if pri_autocorr > 0 else pri_peaks
    
    print(f"Autocorrelation Method:  {pri_autocorr*1e6:.2f} µs")
    print(f"Peak Detection:          {pri_peaks*1e6:.2f} µs")
    if pri_periodogram > 0:
        print(f"Periodogram Method:      {pri_periodogram*1e6:.2f} µs (PRF: {1/pri_periodogram/1e3:.2f} kHz)")
    
    print(f"\n→ BEST ESTIMATE:         {pri_estimate*1e6:.2f} µs")
    
    # PRI variation analysis
    var_stats = pri_extractor.pri_variation_analysis()
    print(f"\nPRI Variation Analysis:")
    print(f"  Mean:                  {var_stats['mean_pri']*1e6:.2f} µs")
    print(f"  Std Dev:               {var_stats['std_pri']*1e9:.2f} ns")
    print(f"  Coefficient of Var:    {var_stats['coefficient_of_variation']:.6f}")
    
    if var_stats['is_jittered']:
        print(f"  ✓ PRI JITTER DETECTED (anti-jamming ECCM)")
    elif var_stats['is_staggered']:
        print(f"  ✓ STAGGERED PRI DETECTED (anti-clutter)")
    else:
        print(f"  ✓ CONSTANT PRI (no variation)")
    
    results['pri'] = pri_estimate
    results['pri_variation'] = var_stats
    
    # ========================================================================
    # 3. PULSE WIDTH MEASUREMENT
    # ========================================================================
    print("\n[3] PULSE WIDTH MEASUREMENT")
    print("─" * 70)
    
    width_estimator = PulseWidthEstimator(signal, fs)
    
    # Multiple methods
    pw_halfpower, envelope = width_estimator.halfpower_width()
    pw_energy, _ = width_estimator.energy_centroid_width()
    pw_wavelet, coeffs, scales = width_estimator.wavelet_edge_detection()
    
    pulse_width = pw_halfpower if pw_halfpower > 0 else pw_energy
    
    print(f"Half-Power (-3dB):       {pw_halfpower*1e6:.2f} µs")
    print(f"Energy Centroid (90%):   {pw_energy*1e6:.2f} µs")
    print(f"Wavelet Detection:       {pw_wavelet*1e6:.2f} µs")
    
    print(f"\n→ BEST ESTIMATE:         {pulse_width*1e6:.2f} µs")
    
    # Calculate range resolution
    c = 3e8  # Speed of light
    range_resolution = (c * pulse_width) / 2
    
    print(f"Range Resolution:        {range_resolution:.1f} meters")
    
    results['pulse_width'] = pulse_width
    results['range_resolution'] = range_resolution
    
    # ========================================================================
    # 4. MODULATION DETECTION
    # ========================================================================
    print("\n[4] MODULATION CLASSIFICATION")
    print("─" * 70)
    
    mod_detector = ModulationDetector(signal, fs)
    
    # Detect chirp
    is_chirp, chirp_rate, linearity = mod_detector.chirp_detection()
    
    # Detect PSK
    is_psk, jump_mags, psk_conf = mod_detector.phase_shift_detection()
    
    # Full classification
    scores = mod_detector.modulation_classification()
    
    print("Modulation Confidence Scores:")
    for mod_type, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        bar = "█" * int(score * 40)
        print(f"  {mod_type:15s}: {bar:40s} {score:.3f}")
    
    # Determine primary modulation
    primary_mod = max(scores.items(), key=lambda x: x[1])[0]
    
    if is_chirp:
        print(f"\n✓ LFM CHIRP DETECTED (rate: {chirp_rate/1e9:.2f} GHz/sec, linearity: {linearity:.3f})")
        primary_mod = 'lfm'
    elif is_psk:
        print(f"\n✓ PSK MODULATION DETECTED (confidence: {psk_conf:.3f})")
        primary_mod = 'psk'
    
    print(f"\n→ PRIMARY MODULATION:    {primary_mod.upper()}")
    
    results['modulation'] = primary_mod
    results['modulation_scores'] = scores
    
    # ========================================================================
    # 5. RADAR CLASSIFICATION
    # ========================================================================
    print("\n[5] RADAR TYPE CLASSIFICATION")
    print("─" * 70)
    
    classification = classify_radar(results)
    
    print(f"Radar Type:              {classification['type']}")
    print(f"Confidence:              {classification['confidence']:.1%}")
    print(f"\nCharacteristics:")
    for char in classification['characteristics']:
        print(f"  • {char}")
    
    print(f"\nCapabilities:")
    for cap in classification['capabilities']:
        print(f"  ✓ {cap}")
    
    results['classification'] = classification
    
    return results


def classify_radar(features: dict) -> dict:
    """
    Classify radar type based on extracted features.
    """
    
    # Decision logic
    is_hopping = features['frequency_hopping']
    is_jittered = features['pri_variation'].get('is_jittered', False)
    is_staggered = features['pri_variation'].get('is_staggered', False)
    modulation = features['modulation']
    pulse_width = features['pulse_width']
    
    classification = {}
    
    if is_hopping and is_jittered and modulation == 'lfm':
        classification = {
            'type': 'MODERN AIR DEFENSE RADAR (Anti-Jamming, Pulse Compression)',
            'confidence': 0.95,
            'characteristics': [
                'Frequency hopping for jamming resistance',
                'PRI jitter for anti-jamming',
                'LFM chirp for range resolution',
                'Typical: S/C/X-band',
            ],
            'capabilities': [
                'Resistant to narrow-band jamming',
                'Good range/Doppler resolution',
                'Target tracking with clutter rejection',
            ]
        }
    
    elif is_hopping and not is_jittered and modulation == 'unmodulated':
        classification = {
            'type': 'FREQUENCY-AGILE RADAR (Moderate ECCM)',
            'confidence': 0.85,
            'characteristics': [
                'Frequency hopping to multiple channels',
                'Simple unmodulated pulses',
                'Constant PRI',
                'Typical: Air defense or fire control',
            ],
            'capabilities': [
                'Resistant to fixed-frequency jamming',
                'Adequate anti-jamming capability',
            ]
        }
    
    elif modulation == 'lfm' and pulse_width < 1e-6:
        classification = {
            'type': 'FIRE CONTROL RADAR (LFM Pulse Compression)',
            'confidence': 0.90,
            'characteristics': [
                'Ultra-short pulses for high resolution',
                'LFM chirp modulation',
                'Excellent range resolution',
                'Typical: Air defense or SAM guidance',
            ],
            'capabilities': [
                'Exceptional range/Doppler resolution',
                'Precision target tracking',
                'Missile guidance capability',
            ]
        }
    
    elif not is_hopping and not is_jittered and modulation == 'unmodulated':
        classification = {
            'type': 'SIMPLE NON-AGILE RADAR (Vulnerable)',
            'confidence': 0.85,
            'characteristics': [
                'Single fixed frequency',
                'Constant PRI (no variation)',
                'Simple unmodulated CW pulses',
                'Typical: Early warning, gap-filler',
            ],
            'capabilities': [
                'Long-range search capability',
                'Simple, reliable operation',
            ]
        }
    
    else:
        classification = {
            'type': 'UNKNOWN RADAR TYPE',
            'confidence': 0.50,
            'characteristics': [
                f'Frequency hopping: {is_hopping}',
                f'PRI jitter: {is_jittered}',
                f'Modulation: {modulation}',
                f'Pulse width: {features["pulse_width"]*1e6:.2f} µs',
            ],
            'capabilities': [
                'Analysis inconclusive',
            ]
        }
    
    return classification


def plot_analysis_results(signal: np.ndarray, fs: float, results: dict):
    """
    Create comprehensive visualization of analysis.
    """
    
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)
    
    # Time-domain signal
    ax1 = fig.add_subplot(gs[0, 0])
    t = np.arange(len(signal[:5000])) / fs
    ax1.plot(t*1e6, np.real(signal[:5000]))
    ax1.set_xlabel('Time (µs)')
    ax1.set_ylabel('Amplitude')
    ax1.set_title('Signal - Time Domain')
    ax1.grid()
    
    # Spectrogram
    ax2 = fig.add_subplot(gs[0, 1])
    from scipy import signal as sp_signal
    f, t_spec, Sxx = sp_signal.spectrogram(signal, fs=fs, nperseg=512)
    ax2.pcolormesh(t_spec*1e6, f/1e9, 10*np.log10(Sxx + 1e-10), shading='auto', cmap='jet')
    ax2.set_ylabel('Frequency (GHz)')
    ax2.set_xlabel('Time (µs)')
    ax2.set_title('STFT Spectrogram')
    
    # Autocorrelation
    ax3 = fig.add_subplot(gs[1, 0])
    pri_extractor = PRIExtractor(signal, fs)
    autocorr, lags, pri = pri_extractor.envelope_autocorrelation()
    ax3.plot(lags*1e6, autocorr)
    ax3.axvline(pri*1e6, color='r', linestyle='--', label=f'PRI={pri*1e6:.1f}µs')
    ax3.set_xlabel('Lag (µs)')
    ax3.set_ylabel('Autocorrelation')
    ax3.set_title('PRI Detection - Autocorrelation')
    ax3.legend()
    ax3.grid()
    
    # Instantaneous frequency
    ax4 = fig.add_subplot(gs[1, 1])
    mod_detector = ModulationDetector(signal, fs)
    times_f, inst_freqs = mod_detector.instantaneous_frequency()
    ax4.plot(times_f[:5000]*1e6, inst_freqs[:5000]/1e9)
    ax4.set_xlabel('Time (µs)')
    ax4.set_ylabel('Frequency (GHz)')
    ax4.set_title('Instantaneous Frequency - Modulation Detection')
    ax4.grid()
    
    # Modulation scores
    ax5 = fig.add_subplot(gs[2, :])
    mod_scores = results['modulation_scores']
    mods = list(mod_scores.keys())
    scores = list(mod_scores.values())
    colors = ['green' if s > 0.3 else 'orange' if s > 0.1 else 'red' for s in scores]
    bars = ax5.barh(mods, scores, color=colors, alpha=0.7)
    ax5.set_xlabel('Confidence Score')
    ax5.set_title('Modulation Classification Scores')
    ax5.set_xlim([0, 1])
    
    for i, (bar, score) in enumerate(zip(bars, scores)):
        ax5.text(score + 0.02, i, f'{score:.3f}', va='center')
    
    plt.suptitle(f"Radar Signal Analysis - {results['classification']['type']}", 
                 fontsize=14, fontweight='bold')
    
    plt.savefig('/tmp/radar_analysis_complete.png', dpi=100, bbox_inches='tight')
    print(f"\nComprehensive analysis plot saved to: /tmp/radar_analysis_complete.png")


if __name__ == "__main__":
    
    print("\n" + "="*70)
    print("INTEGRATED RADAR SIGNAL ANALYSIS - DEMONSTRATION")
    print("="*70)
    
    # Test all radar types
    radar_types = ['simple', 'agile', 'lfm', 'lpi']
    
    for radar_type in radar_types:
        
        # Generate signal
        signal, fs, ground_truth = generate_unknown_radar_signal(radar_type)
        
        # Analyze
        results = analyze_unknown_radar(signal, fs)
        
        # Plot
        plot_analysis_results(signal, fs, results)
        
        # Compare with ground truth
        print("\n" + "─"*70)
        print("COMPARISON WITH GROUND TRUTH")
        print("─"*70)
        print(f"Ground truth type: {ground_truth['type']}")
        print(f"Detected type:     {results['classification']['type']}")
        print(f"Expected carrier:  {ground_truth.get('carrier_freq', 'N/A')/1e9:.4f} GHz")
        print(f"Detected carrier:  {results['carrier_freq']/1e9:.4f} GHz")
        print()
