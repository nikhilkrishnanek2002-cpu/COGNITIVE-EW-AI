"""
Example: Real-Time Radar Identification
========================================

Demonstrates deploying the trained classifier for real-time ESM operations.
Shows how to:
1. Load trained model
2. Extract features from real signals
3. Classify radar type with confidence
4. Make EW/ECM decisions based on classification
"""

import numpy as np
from signal_analysis import (
    CarrierFrequencyEstimator,
    PRIExtractor,
    PulseWidthEstimator,
    ModulationDetector
)
from radar_classifier import (
    RadarClassifier,
    RadarFeatureVector,
    FailureCaseAnalyzer
)


def create_signal_from_parameters(carrier_freq_mhz: float, pri_us: float,
                                  pulse_width_us: float, duration_us: float,
                                  sampling_rate_mhz: float = 100.0,
                                  modulation: str = 'unmodulated',
                                  snr_db: float = 10.0) -> np.ndarray:
    """
    Create synthetic radar signal for testing.
    
    Args:
        carrier_freq_mhz: Carrier frequency in MHz
        pri_us: Pulse repetition interval in µs
        pulse_width_us: Pulse width in µs
        duration_us: Signal duration in µs
        sampling_rate_mhz: Sampling rate in MHz
        modulation: 'unmodulated', 'lfm', 'psk'
        snr_db: Signal-to-noise ratio in dB
    
    Returns:
        Complex baseband signal
    """
    fs = sampling_rate_mhz * 1e6
    duration_s = duration_us * 1e-6
    t = np.arange(int(fs * duration_s)) / fs
    
    # Create pulse train
    pri_s = pri_us * 1e-6
    pulse_duration_s = pulse_width_us * 1e-6
    
    signal = np.zeros_like(t, dtype=complex)
    
    pulse_idx = 0
    while pulse_idx * pri_s < duration_s:
        start_idx = int(pulse_idx * pri_s * fs)
        end_idx = int((pulse_idx * pri_s + pulse_duration_s) * fs)
        
        if end_idx <= len(t):
            # Modulation
            if modulation == 'lfm':
                # Linear frequency modulation (chirp)
                t_pulse = t[start_idx:end_idx]
                chirp_rate = 200e6 / pulse_duration_s  # 200 MHz chirp over pulse
                phase = 2 * np.pi * (
                    carrier_freq_mhz * 1e6 * t_pulse +
                    chirp_rate / 2 * t_pulse ** 2
                )
            elif modulation == 'psk':
                # Phase shift keying
                t_pulse = t[start_idx:end_idx]
                phase_shift = np.random.choice([0, np.pi])
                phase = 2 * np.pi * carrier_freq_mhz * 1e6 * t_pulse + phase_shift
            else:
                # Unmodulated
                t_pulse = t[start_idx:end_idx]
                phase = 2 * np.pi * carrier_freq_mhz * 1e6 * t_pulse
            
            signal[start_idx:end_idx] = np.exp(1j * phase)
        
        pulse_idx += 1
    
    # Add noise
    noise_power = 10 ** (-snr_db / 10)
    noise = np.random.normal(0, np.sqrt(noise_power / 2), len(signal)) + \
            1j * np.random.normal(0, np.sqrt(noise_power / 2), len(signal))
    signal = signal + noise
    
    return signal


def extract_features_from_signal(signal: np.ndarray,
                                  sampling_rate_mhz: float = 100.0) -> RadarFeatureVector:
    """
    Extract radar features from IQ signal.
    
    Args:
        signal: Complex baseband signal
        sampling_rate_mhz: Sampling rate in MHz
    
    Returns:
        RadarFeatureVector with all extracted features
    """
    fs_hz = sampling_rate_mhz * 1e6
    
    # Carrier frequency
    freq_est = CarrierFrequencyEstimator(signal, fs_hz)
    carrier_fft, carrier_conf, _ = freq_est.fft_method()
    carrier_welch, _, _ = freq_est.welch_method()
    carrier_std = np.abs(carrier_fft - carrier_welch)
    
    # PRI
    pri_est = PRIExtractor(signal, fs_hz)
    acf, lags, pri_mean = pri_est.envelope_autocorrelation()
    peaks, peak_vals, pri_mean2 = pri_est.peak_detection()
    
    if len(peaks) > 1:
        pri_vec = np.diff(peaks) * 1e6 / fs_hz
        pri_std = np.std(pri_vec)
        pri_cv = pri_std / pri_mean if pri_mean > 0 else 0
    else:
        pri_std = pri_mean * 0.1
        pri_cv = 0.1
    
    variation = pri_est.pri_variation_analysis()
    pri_jitter = min(variation['std_pri'] / variation['mean_pri'], 1.0) if variation['mean_pri'] > 0 else 0
    
    # Pulse width
    pw_est = PulseWidthEstimator(signal, fs_hz)
    pulse_width, envelope = pw_est.halfpower_width()
    pulse_width_std = pulse_width * 0.1
    
    # Modulation
    mod_det = ModulationDetector(signal, fs_hz)
    scores = mod_det.modulation_classification()
    
    # Get primary modulation
    modulation_types = ['unmodulated', 'am', 'fsk', 'lfm', 'psk']
    modulation_scores = [scores.get(mt, 0.0) for mt in modulation_types]
    primary_idx = np.argmax(modulation_scores)
    modulation_type = modulation_types[primary_idx]
    modulation_confidence = float(modulation_scores[primary_idx])
    
    # Chirp rate
    chirp_info = mod_det.chirp_detection()
    chirp_rate = chirp_info['chirp_rate'] if chirp_info['is_chirp'] else 0
    
    # Phase and amplitude variance
    inst_freq, inst_freq_times = mod_det.instantaneous_frequency()
    phase_variance = min(np.var(inst_freq) / (np.max(inst_freq) + 1e-10), 1.0)
    
    inst_amp, inst_amp_times = mod_det.instantaneous_amplitude()
    amplitude_variance = np.var(inst_amp) / (np.max(inst_amp) ** 2 + 1e-10)
    amplitude_variance = min(amplitude_variance, 1.0)
    
    # Frequency hops
    frequency_hops = 1
    
    # SNR estimation
    signal_power = np.mean(np.abs(signal) ** 2)
    snr_db = 10 * np.log10(signal_power / 0.1)  # Approximate
    snr_db = max(min(snr_db, 50), -10)
    
    return RadarFeatureVector(
        carrier_freq=carrier_fft / 1e6,  # Convert to MHz
        carrier_freq_std=carrier_std / 1e6,
        pri_mean=pri_mean * 1e6,  # Convert to µs
        pri_std=pri_std * 1e6,
        pri_cv=pri_cv,
        pulse_width_mean=pulse_width * 1e6,  # Convert to µs
        pulse_width_std=pulse_width_std * 1e6,
        modulation_type=modulation_type,
        modulation_confidence=modulation_confidence,
        chirp_rate=chirp_rate / 1e6,  # Convert to MHz/µs
        phase_variance=phase_variance,
        amplitude_variance=amplitude_variance,
        frequency_hop_count=frequency_hops,
        pri_jitter_detection=pri_jitter,
        signal_to_noise_ratio=snr_db
    )


def make_ew_decision(prediction: dict, radar_type: str) -> dict:
    """
    Make Electronic Warfare decision based on classification.
    
    Args:
        prediction: Classification result from RadarClassifier
        radar_type: Actual radar type (for comparison)
    
    Returns:
        EW action recommendation
    """
    primary = prediction['primary']
    confidence = prediction['confidence']
    accepted = prediction['accepted']
    
    # Decision logic
    if not accepted:
        action = "HOLD - Confidence too low, collect more data"
        priority = "LOW"
    elif confidence > 0.9:
        action = f"EXECUTE - High confidence {primary} identification"
        priority = "HIGH"
    elif confidence > 0.7:
        action = f"PREPARE - Good confidence {primary}, ready to execute"
        priority = "MEDIUM"
    else:
        action = f"MONITOR - Marginal confidence {primary}, continue assessment"
        priority = "LOW"
    
    # Specific countermeasures by radar type
    countermeasures = {
        'SEARCH': [
            'Wideband noise jamming',
            'Terrain masking',
            'ECM deceptive techniques'
        ],
        'FIRE_CONTROL': [
            'Anti-radiation missile (ARM)',
            'Speed/maneuver to break lock',
            'Chaff deployment'
        ],
        'TRACKING': [
            'Rapid maneuver to break track',
            'CW jamming on carrier',
            'Evasion maneuvers'
        ],
        'SAM_GUIDANCE': [
            'ARM targeting priority',
            'ECM on guidance frequency',
            'Evasion with flares'
        ],
        'AIRBORNE': [
            'Immediate evasive action',
            'All countermeasures ready',
            'Terrain masking'
        ],
        'UNKNOWN': [
            'Collect more signal data',
            'Passive tracking',
            'Prepare generic ECM'
        ]
    }
    
    return {
        'action': action,
        'priority': priority,
        'recommended_countermeasures': countermeasures.get(primary, countermeasures['UNKNOWN']),
        'confidence': confidence,
        'alternatives': prediction.get('alternatives', []),
        'correct': primary == radar_type
    }


def main():
    """Run real-time identification example."""
    
    print("=" * 90)
    print("REAL-TIME RADAR IDENTIFICATION - ESM OPERATIONS")
    print("=" * 90)
    
    # Load trained classifier
    print("\n[1] Loading trained classifier...")
    try:
        classifier = RadarClassifier.load(
            "/home/nikhil/PycharmProjects/COGNITIVE EW-AI/radar_simulator/radar_classifier_model.pkl"
        )
        print("✓ Classifier loaded successfully")
    except FileNotFoundError:
        print("✗ Model file not found. Run example_classifier_training.py first!")
        print("  Creating new classifier from scratch...")
        
        from training_data_generator import RadarTrainingDataGenerator
        from sklearn.model_selection import train_test_split
        
        generator = RadarTrainingDataGenerator()
        features, labels, _ = generator.generate_dataset(n_samples=200)
        X_train, X_test, y_train, y_test = train_test_split(
            features, labels, test_size=0.2, random_state=42
        )
        
        normalizer = RadarFeatureNormalizer()
        classifier = RadarClassifier()
        classifier.fit(X_train, y_train, normalizer=normalizer)
        classifier.save(
            "/home/nikhil/PycharmProjects/COGNITIVE EW-AI/radar_simulator/radar_classifier_model.pkl"
        )
        print("✓ New classifier trained and saved")
    
    # Test scenarios
    scenarios = [
        {
            'name': 'Search Radar',
            'type': 'SEARCH',
            'carrier_mhz': 3000,
            'pri_us': 200,
            'pulse_width_us': 2,
            'duration_us': 500,
            'modulation': 'unmodulated',
            'snr_db': 15
        },
        {
            'name': 'Fire Control Radar (LFM)',
            'type': 'FIRE_CONTROL',
            'carrier_mhz': 10000,
            'pri_us': 30,
            'pulse_width_us': 1,
            'duration_us': 500,
            'modulation': 'lfm',
            'snr_db': 12
        },
        {
            'name': 'Tracking Radar (PSK)',
            'type': 'TRACKING',
            'carrier_mhz': 15000,
            'pri_us': 100,
            'pulse_width_us': 0.5,
            'duration_us': 500,
            'modulation': 'psk',
            'snr_db': 18
        },
        {
            'name': 'SAM Guidance Radar',
            'type': 'SAM_GUIDANCE',
            'carrier_mhz': 9500,
            'pri_us': 50,
            'pulse_width_us': 1,
            'duration_us': 500,
            'modulation': 'lfm',
            'snr_db': 10
        },
        {
            'name': 'Airborne Search (Low SNR)',
            'type': 'AIRBORNE',
            'carrier_mhz': 8000,
            'pri_us': 75,
            'pulse_width_us': 0.8,
            'duration_us': 500,
            'modulation': 'lfm',
            'snr_db': 3
        }
    ]
    
    print("\n" + "=" * 90)
    print("TEST SCENARIOS")
    print("=" * 90)
    
    correct_count = 0
    
    for scenario_idx, scenario in enumerate(scenarios, 1):
        print(f"\n[SCENARIO {scenario_idx}] {scenario['name']}")
        print("-" * 90)
        
        # Generate signal
        print(f"Generating signal: {scenario['carrier_mhz']} MHz carrier, "
              f"{scenario['snr_db']} dB SNR...")
        
        signal = create_signal_from_parameters(
            carrier_freq_mhz=scenario['carrier_mhz'],
            pri_us=scenario['pri_us'],
            pulse_width_us=scenario['pulse_width_us'],
            duration_us=scenario['duration_us'],
            modulation=scenario['modulation'],
            snr_db=scenario['snr_db']
        )
        print(f"Signal created: {len(signal)} samples")
        
        # Extract features
        print(f"Extracting signal features...")
        try:
            features = extract_features_from_signal(signal, sampling_rate_mhz=100.0)
            print(f"✓ Features extracted:")
            print(f"  Carrier: {features.carrier_freq:.1f} MHz")
            print(f"  PRI: {features.pri_mean:.1f} µs")
            print(f"  Pulse width: {features.pulse_width_mean:.2f} µs")
            print(f"  Modulation: {features.modulation_type}")
            print(f"  SNR: {features.signal_to_noise_ratio:.1f} dB")
        except Exception as e:
            print(f"✗ Feature extraction failed: {str(e)}")
            continue
        
        # Classify radar
        print(f"Classifying radar type...")
        prediction = classifier.predict_single(features)
        
        print(f"✓ Classification result:")
        print(f"  Primary type: {prediction['primary']}")
        print(f"  Confidence: {prediction['confidence']:.4f} ({prediction['confidence']*100:.1f}%)")
        print(f"  Status: {'✓ ACCEPTED' if prediction['accepted'] else '✗ REJECTED'}")
        print(f"  Reasoning: {prediction['reasoning']}")
        
        if prediction['alternatives']:
            print(f"  Alternative hypotheses:")
            for alt_type, alt_prob in prediction['alternatives'][:2]:
                print(f"    - {alt_type}: {alt_prob:.4f}")
        
        # Make EW decision
        print(f"Making EW decision...")
        ew_decision = make_ew_decision(prediction, scenario['type'])
        
        print(f"✓ EW Decision:")
        print(f"  Action: {ew_decision['action']}")
        print(f"  Priority: {ew_decision['priority']}")
        print(f"  Recommended countermeasures:")
        for cm in ew_decision['recommended_countermeasures']:
            print(f"    • {cm}")
        
        # Accuracy
        correct = ew_decision['correct']
        print(f"  Accuracy: {'✓ CORRECT' if correct else '✗ INCORRECT'}")
        
        if correct:
            correct_count += 1
    
    # Summary
    print("\n" + "=" * 90)
    print("SUMMARY")
    print("=" * 90)
    print(f"Scenarios tested: {len(scenarios)}")
    print(f"Correct classifications: {correct_count}/{len(scenarios)} ({correct_count/len(scenarios)*100:.1f}%)")
    print(f"\n✓ Real-time identification system operational!")
    print("=" * 90)


if __name__ == '__main__':
    main()
