"""
Radar Training Data Generator
=============================

Generates synthetic training dataset for radar classifier.
Creates realistic feature vectors for 5 radar types with variations.

Dataset covers:
- Search Radar: Long pulse, constant PRI, unmodulated
- Fire Control: Medium pulse, variable PRI, LFM modulation
- Tracking: Short pulse, high agility, PSK modulation
- SAM Guidance: Special PRI patterns, adaptive modulation
- Airborne: Complex multi-hop, variable everything

Each radar type generated with realistic SNR, agility, and modulation variations.
"""

import numpy as np
from typing import Tuple, List, Dict, Optional
from radar_classifier import RadarType, RadarFeatureVector


class RadarTrainingDataGenerator:
    """
    Generates synthetic training data for radar classification.
    
    Physical Parameters:
    ====================
    Each radar type has characteristic ranges:
    
    SEARCH RADAR:
    - Frequency: 1-15 GHz (L/S/C band)
    - Frequency stability: < 0.5% (non-agile)
    - PRI: 100-1000 µs (depends on range)
    - Pulse width: 1-10 µs (long range)
    - Modulation: Unmodulated or AM
    - Jitter: None (constant PRI)
    
    FIRE CONTROL:
    - Frequency: 8-20 GHz (X/Ku band)
    - Frequency agility: 5-20% (anti-jamming)
    - PRI: 5-100 µs (short range tracking)
    - Pulse width: 0.5-2 µs (good resolution)
    - Modulation: LFM 90% of time
    - Jitter: 1-5% (moderate ECCM)
    
    TRACKING:
    - Frequency: 10-35 GHz (X/Ku/Ka band)
    - Frequency precision: ±20 MHz (very stable)
    - PRI: 50-500 µs (micro-second timing)
    - Pulse width: 0.1-0.5 µs (excellent resolution)
    - Modulation: PSK/precision phase 80% of time
    - Jitter: < 0.1% (precision, not anti-jamming)
    
    SAM GUIDANCE:
    - Frequency: 5-18 GHz (often specific bands)
    - Frequency hopping: 3-10 discrete frequencies
    - PRI: Staggered (bimodal) patterns
    - Pulse width: Adaptive
    - Modulation: Chirp + phase coded
    - Agility: Very high (anti-jamming)
    
    AIRBORNE:
    - Frequency: Highly variable (500 MHz - 35 GHz)
    - Multiple simultaneous modes
    - Complex PRI patterns
    - Variable pulse width
    - Multiple modulations
    - Highest agility
    """
    
    def __init__(self, random_seed: int = 42):
        """Initialize generator."""
        self.random_seed = random_seed
        np.random.seed(random_seed)
    
    def generate_dataset(self, n_samples: int = 500,
                         radar_types: Optional[List[str]] = None,
                         snr_range: Tuple[float, float] = (0, 20)) -> Tuple[
                             np.ndarray, np.ndarray, List[RadarFeatureVector]]:
        """
        Generate complete training dataset.
        
        Args:
            n_samples: Total samples to generate (distributed equally)
            radar_types: List of radar types to generate
                         (default: all 5 types)
            snr_range: (min, max) SNR in dB for signals
        
        Returns:
            features: (N_samples, 15) feature matrix
            labels: (N_samples,) radar type labels
            feature_vectors: List of RadarFeatureVector objects
        """
        if radar_types is None:
            radar_types = ['SEARCH', 'FIRE_CONTROL', 'TRACKING', 'SAM_GUIDANCE', 'AIRBORNE']
        
        n_per_type = n_samples // len(radar_types)
        
        all_features = []
        all_labels = []
        all_vectors = []
        
        for radar_type in radar_types:
            features, vectors = self._generate_radar_type(
                n_per_type, radar_type, snr_range
            )
            
            all_features.append(features)
            all_labels.extend([radar_type] * n_per_type)
            all_vectors.extend(vectors)
        
        # Combine and shuffle
        features = np.vstack(all_features)
        labels = np.array(all_labels)
        
        # Shuffle
        idx = np.random.permutation(len(labels))
        features = features[idx]
        labels = labels[idx]
        all_vectors = [all_vectors[i] for i in idx]
        
        return features, labels, all_vectors
    
    def _generate_radar_type(self, n_samples: int, radar_type: str,
                             snr_range: Tuple[float, float]
                             ) -> Tuple[np.ndarray, List[RadarFeatureVector]]:
        """Generate samples for specific radar type."""
        
        if radar_type == 'SEARCH':
            return self._generate_search_radar(n_samples, snr_range)
        elif radar_type == 'FIRE_CONTROL':
            return self._generate_fire_control_radar(n_samples, snr_range)
        elif radar_type == 'TRACKING':
            return self._generate_tracking_radar(n_samples, snr_range)
        elif radar_type == 'SAM_GUIDANCE':
            return self._generate_sam_guidance(n_samples, snr_range)
        elif radar_type == 'AIRBORNE':
            return self._generate_airborne_radar(n_samples, snr_range)
        else:
            raise ValueError(f"Unknown radar type: {radar_type}")
    
    def _generate_search_radar(self, n_samples: int,
                               snr_range: Tuple[float, float]
                               ) -> Tuple[np.ndarray, List[RadarFeatureVector]]:
        """
        Generate search radar characteristics.
        Non-agile, long pulse, simple modulation.
        """
        features = []
        vectors = []
        
        for _ in range(n_samples):
            # Parameters
            carrier_freq = np.random.uniform(1000, 15000)  # MHz
            carrier_std = np.random.uniform(0, 50)  # Very stable
            
            pri_mean = np.random.uniform(100, 1000)  # µs
            pri_std = pri_mean * np.random.uniform(0.01, 0.05)  # Low jitter
            pri_cv = pri_std / pri_mean
            
            pulse_width = np.random.uniform(1, 10)  # Long pulse
            pulse_width_std = pulse_width * np.random.uniform(0.05, 0.15)
            
            modulation_type = np.random.choice(['unmodulated', 'am'], p=[0.7, 0.3])
            modulation_confidence = np.random.uniform(0.8, 1.0)
            
            chirp_rate = np.random.uniform(0, 10) if modulation_type == 'lfm' else 0
            phase_variance = np.random.uniform(0, 0.3)
            amplitude_variance = np.random.uniform(0.2, 0.6)
            
            frequency_hops = 1
            pri_jitter = 0.1
            snr = np.random.uniform(*snr_range)
            
            # Create vector
            vector = RadarFeatureVector(
                carrier_freq=carrier_freq,
                carrier_freq_std=carrier_std,
                pri_mean=pri_mean,
                pri_std=pri_std,
                pri_cv=pri_cv,
                pulse_width_mean=pulse_width,
                pulse_width_std=pulse_width_std,
                modulation_type=modulation_type,
                modulation_confidence=modulation_confidence,
                chirp_rate=chirp_rate,
                phase_variance=phase_variance,
                amplitude_variance=amplitude_variance,
                frequency_hop_count=frequency_hops,
                pri_jitter_detection=pri_jitter,
                signal_to_noise_ratio=snr
            )
            
            features.append(vector.to_vector())
            vectors.append(vector)
        
        return np.array(features), vectors
    
    def _generate_fire_control_radar(self, n_samples: int,
                                     snr_range: Tuple[float, float]
                                     ) -> Tuple[np.ndarray, List[RadarFeatureVector]]:
        """
        Generate fire control radar characteristics.
        Agile, medium pulse, LFM modulation.
        """
        features = []
        vectors = []
        
        for _ in range(n_samples):
            # Parameters
            carrier_freq = np.random.uniform(8000, 20000)  # MHz (X/Ku band)
            carrier_std = carrier_freq * np.random.uniform(0.05, 0.20)  # Agile
            
            pri_mean = np.random.uniform(5, 100)  # Short range
            pri_std = pri_mean * np.random.uniform(0.10, 0.30)  # Moderate jitter
            pri_cv = pri_std / pri_mean
            
            pulse_width = np.random.uniform(0.5, 2)  # Medium pulse
            pulse_width_std = pulse_width * np.random.uniform(0.05, 0.20)
            
            # High probability of LFM
            modulation_type = np.random.choice(
                ['lfm', 'psk', 'unmodulated'],
                p=[0.7, 0.2, 0.1]
            )
            modulation_confidence = np.random.uniform(0.75, 0.95)
            
            chirp_rate = np.random.uniform(20, 200) if modulation_type == 'lfm' else 0
            phase_variance = np.random.uniform(0.2, 0.7)
            amplitude_variance = np.random.uniform(0.4, 0.8)
            
            frequency_hops = np.random.randint(0, 5)
            pri_jitter = np.random.uniform(0.3, 0.8)
            snr = np.random.uniform(*snr_range)
            
            vector = RadarFeatureVector(
                carrier_freq=carrier_freq,
                carrier_freq_std=carrier_std,
                pri_mean=pri_mean,
                pri_std=pri_std,
                pri_cv=pri_cv,
                pulse_width_mean=pulse_width,
                pulse_width_std=pulse_width_std,
                modulation_type=modulation_type,
                modulation_confidence=modulation_confidence,
                chirp_rate=chirp_rate,
                phase_variance=phase_variance,
                amplitude_variance=amplitude_variance,
                frequency_hop_count=frequency_hops,
                pri_jitter_detection=pri_jitter,
                signal_to_noise_ratio=snr
            )
            
            features.append(vector.to_vector())
            vectors.append(vector)
        
        return np.array(features), vectors
    
    def _generate_tracking_radar(self, n_samples: int,
                                 snr_range: Tuple[float, float]
                                 ) -> Tuple[np.ndarray, List[RadarFeatureVector]]:
        """
        Generate tracking radar characteristics.
        Precise, short pulse, PSK modulation.
        """
        features = []
        vectors = []
        
        for _ in range(n_samples):
            # Parameters
            carrier_freq = np.random.uniform(10000, 35000)  # MHz (Ku/Ka band)
            carrier_std = np.random.uniform(0, 100)  # Very precise (not agile)
            
            pri_mean = np.random.uniform(50, 500)  # Micro-second timing
            pri_std = pri_mean * np.random.uniform(0.01, 0.05)  # Precise, not jittered
            pri_cv = pri_std / pri_mean
            
            pulse_width = np.random.uniform(0.1, 0.5)  # Very short
            pulse_width_std = pulse_width * np.random.uniform(0.05, 0.15)
            
            # High probability of PSK
            modulation_type = np.random.choice(
                ['psk', 'lfm', 'unmodulated'],
                p=[0.7, 0.2, 0.1]
            )
            modulation_confidence = np.random.uniform(0.80, 0.98)
            
            chirp_rate = np.random.uniform(10, 50) if modulation_type == 'lfm' else 0
            phase_variance = np.random.uniform(0.5, 0.95)
            amplitude_variance = np.random.uniform(0.3, 0.6)
            
            frequency_hops = 1
            pri_jitter = 0.05  # Very low (precision, not ECCM)
            snr = np.random.uniform(*snr_range)
            
            vector = RadarFeatureVector(
                carrier_freq=carrier_freq,
                carrier_freq_std=carrier_std,
                pri_mean=pri_mean,
                pri_std=pri_std,
                pri_cv=pri_cv,
                pulse_width_mean=pulse_width,
                pulse_width_std=pulse_width_std,
                modulation_type=modulation_type,
                modulation_confidence=modulation_confidence,
                chirp_rate=chirp_rate,
                phase_variance=phase_variance,
                amplitude_variance=amplitude_variance,
                frequency_hop_count=frequency_hops,
                pri_jitter_detection=pri_jitter,
                signal_to_noise_ratio=snr
            )
            
            features.append(vector.to_vector())
            vectors.append(vector)
        
        return np.array(features), vectors
    
    def _generate_sam_guidance(self, n_samples: int,
                               snr_range: Tuple[float, float]
                               ) -> Tuple[np.ndarray, List[RadarFeatureVector]]:
        """
        Generate SAM guidance radar characteristics.
        Staggered PRI, phase-coded pulses, adaptive modulation.
        """
        features = []
        vectors = []
        
        for _ in range(n_samples):
            # Parameters
            carrier_freq = np.random.uniform(5000, 18000)  # MHz
            carrier_std = carrier_freq * np.random.uniform(0.10, 0.30)  # Moderate agility
            
            # Staggered PRI (bimodal)
            pri1 = np.random.uniform(10, 50)
            pri2 = pri1 * np.random.uniform(1.2, 2.0)
            pri_mean = (pri1 + pri2) / 2
            pri_std = abs(pri1 - pri2) / 2  # Stagger width
            pri_cv = pri_std / pri_mean
            
            pulse_width = np.random.uniform(0.5, 2)  # Adaptive
            pulse_width_std = pulse_width * np.random.uniform(0.10, 0.30)
            
            # Mixed modulation (chirp + phase)
            modulation_type = np.random.choice(
                ['lfm', 'psk', 'fsk'],
                p=[0.5, 0.3, 0.2]
            )
            modulation_confidence = np.random.uniform(0.70, 0.90)
            
            chirp_rate = np.random.uniform(30, 150) if modulation_type == 'lfm' else 0
            phase_variance = np.random.uniform(0.4, 0.9)
            amplitude_variance = np.random.uniform(0.5, 0.85)
            
            frequency_hops = np.random.randint(3, 10)  # Multiple frequencies
            pri_jitter = np.random.uniform(0.5, 0.95)  # High (staggered)
            snr = np.random.uniform(*snr_range)
            
            vector = RadarFeatureVector(
                carrier_freq=carrier_freq,
                carrier_freq_std=carrier_std,
                pri_mean=pri_mean,
                pri_std=pri_std,
                pri_cv=pri_cv,
                pulse_width_mean=pulse_width,
                pulse_width_std=pulse_width_std,
                modulation_type=modulation_type,
                modulation_confidence=modulation_confidence,
                chirp_rate=chirp_rate,
                phase_variance=phase_variance,
                amplitude_variance=amplitude_variance,
                frequency_hop_count=frequency_hops,
                pri_jitter_detection=pri_jitter,
                signal_to_noise_ratio=snr
            )
            
            features.append(vector.to_vector())
            vectors.append(vector)
        
        return np.array(features), vectors
    
    def _generate_airborne_radar(self, n_samples: int,
                                 snr_range: Tuple[float, float]
                                 ) -> Tuple[np.ndarray, List[RadarFeatureVector]]:
        """
        Generate airborne radar characteristics.
        Complex multi-mode, high agility, variable everything.
        """
        features = []
        vectors = []
        
        for _ in range(n_samples):
            # Parameters
            carrier_freq = np.random.uniform(500, 35000)  # Very wide range
            carrier_std = carrier_freq * np.random.uniform(0.15, 0.40)  # High agility
            
            pri_mean = np.random.uniform(1, 500)  # Highly variable
            pri_std = pri_mean * np.random.uniform(0.10, 0.50)  # High variation
            pri_cv = pri_std / pri_mean
            
            pulse_width = np.random.uniform(0.1, 10)  # Adaptive
            pulse_width_std = pulse_width * np.random.uniform(0.10, 0.40)
            
            # All modulation types equally likely
            modulation_type = np.random.choice(
                ['unmodulated', 'am', 'fsk', 'lfm', 'psk'],
                p=[0.1, 0.1, 0.2, 0.3, 0.3]
            )
            modulation_confidence = np.random.uniform(0.60, 0.90)
            
            chirp_rate = np.random.uniform(10, 300) if modulation_type == 'lfm' else 0
            phase_variance = np.random.uniform(0.2, 1.0)
            amplitude_variance = np.random.uniform(0.3, 1.0)
            
            frequency_hops = np.random.randint(1, 20)  # Many hops
            pri_jitter = np.random.uniform(0.2, 1.0)  # Highly variable
            snr = np.random.uniform(*snr_range)
            
            vector = RadarFeatureVector(
                carrier_freq=carrier_freq,
                carrier_freq_std=carrier_std,
                pri_mean=pri_mean,
                pri_std=pri_std,
                pri_cv=pri_cv,
                pulse_width_mean=pulse_width,
                pulse_width_std=pulse_width_std,
                modulation_type=modulation_type,
                modulation_confidence=modulation_confidence,
                chirp_rate=chirp_rate,
                phase_variance=phase_variance,
                amplitude_variance=amplitude_variance,
                frequency_hop_count=frequency_hops,
                pri_jitter_detection=pri_jitter,
                signal_to_noise_ratio=snr
            )
            
            features.append(vector.to_vector())
            vectors.append(vector)
        
        return np.array(features), vectors
