"""
Frequency Agile and PRI-Agile Radar Simulation
===============================================

PHYSICAL BASIS FOR AGILITY:

1. FREQUENCY AGILITY (Frequency Hopping):
   - Modern radars change carrier frequency between pulses
   - Purpose: Avoid jamming, spectrum coexistence, clutter avoidance
   - Hopping pattern: pseudo-random or structured
   - Dwell time: Time on each frequency (typically 1-100 pulses)
   
   - Anti-jamming benefit: Jammer must cover wider spectrum or miss pulses
   - Correlation loss: Target echoes may not correlate across large frequency hops
   - Coherence loss: Phase continuity breaks when frequency changes
   
2. PRI VARIATION (Staggered/Dithered PRI):
   - Changing pulse repetition interval between pulses
   - Purpose: Avoid synchronization with unwanted signals
   - Patterns:
     * Jittered PRI: Random variation (5-10% typical)
     * Staggered PRI: Sequential PRIs from a set
     * Dwell-and-switch: Multiple pulses per mode, then switch
   
   - Ambiguity function impact: Extends Doppler blind zones
   - Anti-clutter: Disrupts clutter coherence across CPI
   - CPI (Coherent Processing Interval): Collection time for integration

3. CPI STRUCTURE:
   - CPI = Time to collect sufficient energy for detection
   - Longer CPI: Better integration gain (√N improvement) but less agility
   - Shorter CPI: More agility but reduced integration gain
   - Typical CPI: 10-500 pulses depending on radar type
"""

import numpy as np
from typing import List, Tuple, Optional, Callable
from dataclasses import dataclass
from enum import Enum


class FrequencyHoppingPattern(Enum):
    """Standard frequency hopping patterns."""
    RANDOM = "random"
    SEQUENTIAL = "sequential"
    PSEUDO_RANDOM = "pseudo_random"
    CHIRP_SWEEP = "chirp_sweep"


class PRIPattern(Enum):
    """PRI variation patterns."""
    CONSTANT = "constant"
    JITTERED = "jittered"
    STAGGERED = "staggered"
    DITHERED = "dithered"


@dataclass
class AgileRadarParameters:
    """
    Parameters for frequency and PRI agile radar.
    
    Attributes:
        base_frequency (float): Center frequency in Hz
        frequency_band_hz (float): Available frequency band (Hz)
        num_frequency_bins (int): Number of discrete frequencies
        dwell_time_pulses (int): Pulses per frequency before hop
        
        base_pri (float): Nominal PRI in seconds
        pri_variation_percent (float): PRI jitter as % of base (0-50%)
        
        num_pulses (int): Total pulses in CPI
        hopping_pattern (FrequencyHoppingPattern): Frequency hopping algorithm
        pri_pattern (PRIPattern): PRI variation algorithm
    """
    base_frequency: float = 10e9
    frequency_band_hz: float = 500e6  # 500 MHz band
    num_frequency_bins: int = 16  # Typical modern radar
    dwell_time_pulses: int = 4  # Pulses per frequency
    
    base_pri: float = 100e-6
    pri_variation_percent: float = 10.0  # ±5% variation
    
    num_pulses: int = 64  # CPI length
    hopping_pattern: FrequencyHoppingPattern = FrequencyHoppingPattern.PSEUDO_RANDOM
    pri_pattern: PRIPattern = PRIPattern.JITTERED


class FrequencyAgilityController:
    """
    Manages frequency hopping patterns for agile radar.
    """
    
    def __init__(self, params: AgileRadarParameters):
        self.params = params
        
        # Generate frequency bins
        freq_start = params.base_frequency - params.frequency_band_hz / 2
        freq_end = params.base_frequency + params.frequency_band_hz / 2
        self.frequency_bins = np.linspace(freq_start, freq_end, params.num_frequency_bins)
        
        # Hop sequence
        self.hop_sequence = self._generate_hop_sequence()
    
    def _generate_hop_sequence(self) -> np.ndarray:
        """Generate frequency hop sequence based on pattern."""
        num_hops = (self.params.num_pulses - 1) // self.params.dwell_time_pulses + 1
        
        if self.params.hopping_pattern == FrequencyHoppingPattern.RANDOM:
            # Random frequency selection (may repeat)
            hops = np.random.choice(self.frequency_bins, size=num_hops)
        
        elif self.params.hopping_pattern == FrequencyHoppingPattern.SEQUENTIAL:
            # Sequential through frequency band
            hops = np.tile(self.frequency_bins, 
                          (num_hops // len(self.frequency_bins)) + 1)[:num_hops]
        
        elif self.params.hopping_pattern == FrequencyHoppingPattern.PSEUDO_RANDOM:
            # Pseudo-random (deterministic but appears random)
            # Use linear congruential generator for reproducibility
            indices = np.zeros(num_hops, dtype=int)
            seed = 42
            for i in range(num_hops):
                seed = (1103515245 * seed + 12345) % (2**31)
                indices[i] = (seed // 65536) % len(self.frequency_bins)
            hops = self.frequency_bins[indices]
        
        elif self.params.hopping_pattern == FrequencyHoppingPattern.CHIRP_SWEEP:
            # Sweep across band in controlled manner
            hops = np.linspace(self.frequency_bins[0], self.frequency_bins[-1], num_hops)
        
        return hops
    
    def get_frequencies(self) -> np.ndarray:
        """
        Get frequency for each pulse.
        
        Returns:
            Array of length num_pulses with carrier frequency for each pulse
        """
        frequencies = np.zeros(self.params.num_pulses)
        
        for pulse_idx in range(self.params.num_pulses):
            hop_idx = pulse_idx // self.params.dwell_time_pulses
            hop_idx = min(hop_idx, len(self.hop_sequence) - 1)
            frequencies[pulse_idx] = self.hop_sequence[hop_idx]
        
        return frequencies
    
    def get_bandwidth_utilization(self) -> Tuple[float, float]:
        """
        Analyze frequency usage.
        
        Returns:
            (min_freq, max_freq) in Hz
        """
        return np.min(self.hop_sequence), np.max(self.hop_sequence)


class PRIAgilityController:
    """
    Manages PRI variation patterns for agile radar.
    
    Physical motivation:
    - Constant PRI allows jammer synchronization
    - Varying PRI breaks correlation, disrupts clutter coherence
    - Tradeoff: Processing complexity increases
    """
    
    def __init__(self, params: AgileRadarParameters):
        self.params = params
        self.pri_sequence = self._generate_pri_sequence()
    
    def _generate_pri_sequence(self) -> np.ndarray:
        """Generate PRI sequence based on variation pattern."""
        
        if self.params.pri_pattern == PRIPattern.CONSTANT:
            pri_seq = np.full(self.params.num_pulses, self.params.base_pri)
        
        elif self.params.pri_pattern == PRIPattern.JITTERED:
            # Random jitter around base PRI
            jitter_range = self.params.base_pri * self.params.pri_variation_percent / 100
            jitter = np.random.uniform(-jitter_range/2, jitter_range/2, 
                                      self.params.num_pulses)
            pri_seq = self.params.base_pri + jitter
        
        elif self.params.pri_pattern == PRIPattern.STAGGERED:
            # Use 2-3 discrete PRI values in pattern
            pri_values = [self.params.base_pri * (1 - self.params.pri_variation_percent/100),
                         self.params.base_pri,
                         self.params.base_pri * (1 + self.params.pri_variation_percent/100)]
            pri_seq = np.tile(pri_values, 
                            (self.params.num_pulses // len(pri_values)) + 1)[:self.params.num_pulses]
        
        elif self.params.pri_pattern == PRIPattern.DITHERED:
            # Triangular wave dither (smoother than jitter)
            t = np.arange(self.params.num_pulses) / self.params.num_pulses
            dither_range = self.params.base_pri * self.params.pri_variation_percent / 100
            dither = 2 * dither_range * np.abs(2 * (t - np.floor(t + 0.5))) - dither_range
            pri_seq = self.params.base_pri + dither
        
        return pri_seq
    
    def get_pris(self) -> np.ndarray:
        """Return PRI for each pulse in CPI."""
        return self.pri_sequence
    
    def get_pulse_times(self) -> np.ndarray:
        """
        Calculate actual transmission time for each pulse.
        
        Returns:
            Array of absolute pulse transmission times
        """
        pulse_times = np.zeros(self.params.num_pulses)
        pulse_times[0] = 0
        for i in range(1, self.params.num_pulses):
            pulse_times[i] = pulse_times[i-1] + self.pri_sequence[i-1]
        return pulse_times
    
    def get_prfs(self) -> np.ndarray:
        """Return PRF (1/PRI) for each pulse."""
        return 1.0 / self.pri_sequence
    
    def get_cpi_duration(self) -> float:
        """Calculate total CPI duration in seconds."""
        return np.sum(self.pri_sequence)
    
    def get_doppler_resolution(self) -> float:
        """
        Calculate Doppler resolution over CPI.
        
        Physical basis: Δf_doppler = 1 / CPI_duration
        Shorter CPI → worse Doppler resolution
        """
        return 1.0 / self.get_cpi_duration()


class AgileRadarSimulator:
    """
    Complete simulator for frequency and PRI agile radar.
    """
    
    def __init__(self, radar_params, agile_params: AgileRadarParameters):
        """
        Initialize agile radar simulator.
        
        Args:
            radar_params: RadarParameters (from pulse_radar.py)
            agile_params: AgileRadarParameters
        """
        self.radar_params = radar_params
        self.agile_params = agile_params
        
        self.freq_controller = FrequencyAgilityController(agile_params)
        self.pri_controller = PRIAgilityController(agile_params)
        
        self.frequencies = self.freq_controller.get_frequencies()
        self.pris = self.pri_controller.get_pris()
        self.pulse_times = self.pri_controller.get_pulse_times()
    
    def get_signal_sequence(self, pulse_generator_fn: Callable) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate full signal sequence with frequency and PRI agility.
        
        Args:
            pulse_generator_fn: Function that takes carrier frequency and returns complex pulse
        
        Returns:
            (signal, time_vector): Concatenated pulses with proper timing
        """
        signals = []
        time_vectors = []
        
        t_absolute = 0
        
        for pulse_idx in range(self.agile_params.num_pulses):
            # Get parameters for this pulse
            freq = self.frequencies[pulse_idx]
            pri = self.pris[pulse_idx]
            
            # Generate pulse at this frequency
            pulse = pulse_generator_fn(freq)
            
            # Calculate time vector for this pulse
            pulse_duration = self.radar_params.pulse_duration
            num_samples = int(np.ceil(pulse_duration * 1e9))  # 1 GHz sampling
            t_pulse = np.arange(num_samples) / 1e9 + t_absolute
            
            signals.append(pulse)
            time_vectors.append(t_pulse)
            
            # Advance time by PRI
            t_absolute += pri
        
        # Concatenate with gaps between pulses
        full_signal = np.concatenate(signals)
        full_time = np.concatenate(time_vectors)
        
        return full_signal, full_time
    
    def get_agility_report(self) -> dict:
        """Generate comprehensive report of agility parameters."""
        freq_min, freq_max = self.freq_controller.get_bandwidth_utilization()
        
        return {
            'frequency_hopping': {
                'pattern': self.agile_params.hopping_pattern.value,
                'min_freq_ghz': freq_min / 1e9,
                'max_freq_ghz': freq_max / 1e9,
                'bandwidth_mhz': (freq_max - freq_min) / 1e6,
                'dwell_time_pulses': self.agile_params.dwell_time_pulses,
                'num_frequency_bins': self.agile_params.num_frequency_bins,
            },
            'pri_agility': {
                'pattern': self.agile_params.pri_pattern.value,
                'base_pri_us': self.agile_params.base_pri * 1e6,
                'variation_percent': self.agile_params.pri_variation_percent,
                'min_pri_us': np.min(self.pris) * 1e6,
                'max_pri_us': np.max(self.pris) * 1e6,
                'mean_pri_us': np.mean(self.pris) * 1e6,
            },
            'cpi_characteristics': {
                'num_pulses': self.agile_params.num_pulses,
                'cpi_duration_ms': self.pri_controller.get_cpi_duration() * 1000,
                'doppler_resolution_hz': self.pri_controller.get_doppler_resolution(),
                'mean_prf_khz': np.mean(self.pri_controller.get_prfs()) / 1000,
            }
        }
