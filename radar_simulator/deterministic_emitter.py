import numpy as np
from pulse_radar import PulseRadar, RadarParameters
from signal_analysis import CarrierFrequencyEstimator, PRIExtractor, PulseWidthEstimator, ModulationDetector
from radar_classifier import RadarFeatureVector
from heartbeat import heartbeat

class DeterministicEmitterManager:
    """
    Manages a deterministic high-SNR radar emitter for ELINT verification.
    Guarantees valid physical input to the Signal Analysis pipeline.
    """
    def __init__(self, sampling_rate: float = 10e6): # 10 MHz for better resolution
        self.sampling_rate = sampling_rate
        
        # Fixed "Golden" Parameters (Baseband Equivalent)
        self.params = RadarParameters(
            carrier_freq=100.0e3, # 100 kHz
            pulse_duration=5.0e-6, # 5 microseconds
            pri=250.0e-6,        # 250 microseconds (4 kHz PRF)
            peak_power=1.0e6      # 1 MW
        )
        
        # Initialize physical generator
        self.generator = PulseRadar(self.params, sampling_rate=self.sampling_rate)
        
    def generate_and_analyze(self):
        """
        Generate a burst of pulses and analyze them to verify ELINT flow.
        """
        # 1. Generate Physical Signal (Minimal Noise)
        num_pulses = 10
        signal_data, _ = self.generator.generate_pulse_train(num_pulses)
        
        # Add very minimal noise (SNR ~ 60dB)
        noise = (np.random.randn(len(signal_data)) + 1j*np.random.randn(len(signal_data))) * 0.0001
        noisy_signal = signal_data + noise
        
        # 2. ELINT Analysis Pipeline
        # Carrier Frequency
        cf_est = CarrierFrequencyEstimator(noisy_signal, self.sampling_rate)
        cf, cf_conf, _ = cf_est.fft_method()
        
        # PRI 
        pri_ext = PRIExtractor(noisy_signal, self.sampling_rate)
        _, _, pri = pri_ext.envelope_autocorrelation()
        
        # Pulse Width
        pw_est = PulseWidthEstimator(noisy_signal, self.sampling_rate)
        pw, _ = pw_est.halfpower_width()
        
        # 3. Create Feature Vector and Validate
        feature_vector = RadarFeatureVector(
            carrier_freq=cf / 1e6,           # MHz
            carrier_freq_std=0.0,            # MHz
            pri_mean=pri * 1e6,              # µs
            pri_std=0.0,                     # µs
            pri_cv=0.0,
            pulse_width_mean=pw * 1e6,       # µs
            pulse_width_std=0.0,
            modulation_type='unmodulated',
            modulation_confidence=1.0,
            chirp_rate=0.0,
            phase_variance=0.0,
            amplitude_variance=0.0,
            frequency_hop_count=1,
            pri_jitter_detection=0.0,
            signal_to_noise_ratio=60.0       # High SNR
        )
        
        is_valid, errors = feature_vector.validate()
        
        if not is_valid:
            # Log warning as requested
            warning_msg = f"ESM_INVALID_FEATURES: {', '.join(errors)}"
            heartbeat.emit("ESM_PHYSICAL", "WARNING", {"errors": errors})
            print(f"⚠️ {warning_msg}")
            return None # Skip further processing for this tick
            
        # 4. Explicit Normalization (as requested)
        normalized_features = feature_vector.normalize()
        
        # 5. Report Results via Heartbeat
        heartbeat.emit("ESM_PHYSICAL", "REFERENCE_SIGNAL_DETECTED", {
            "freq_mhz": round(feature_vector.carrier_freq, 3),
            "pri_us": round(feature_vector.pri_mean, 2),
            "pw_us": round(feature_vector.pulse_width_mean, 2),
            "snr_est": "HIGH",
            "normalized_status": "READY"
        })
        
        return {
            "features": feature_vector,
            "normalized": normalized_features,
            "is_valid": True
        }

# Global instance
deterministic_emitter = DeterministicEmitterManager()
