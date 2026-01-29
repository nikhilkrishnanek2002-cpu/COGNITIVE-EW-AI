"""
Enemy Radar Pulse Generator
============================
Realistic pulse radar signal generation with physical parameter modeling.

KEY PHYSICAL PARAMETERS:
- PRI (Pulse Repetition Interval): Time between pulse transmissions (microseconds)
  * Typical: 100-1000 µs for modern radars
  * Lower PRI = higher PRF = better range resolution but shorter unambiguous range
  
- PRF (Pulse Repetition Frequency): 1/PRI, typically 1-10 kHz
  * Nyquist criterion: PRF ≥ 2*max_doppler_shift for proper velocity measurement
  
- Pulse Duration (τ): 0.1-2 µs for typical surveillance radars
  * Range resolution = c*τ/2 (speed of light * pulse duration / 2)
  * Shorter pulses better range resolution but lower energy per pulse
  
- Duty Cycle: τ * PRF = (pulse duration * pulse repetition frequency)
  * Typical 1-10%, peak power can be 10-100x higher than average
  
- Carrier Frequency: 1-40 GHz depending on radar type
  * L-band: 1-2 GHz (long-range surveillance)
  * S-band: 2-4 GHz (3D search/track)
  * C-band: 4-8 GHz (weather, tracking)
  * X-band: 8-12 GHz (fire control, precise tracking)
  * Ku-band: 12-18 GHz (airborne)
  
- Bandwidth: Related to pulse duration by time-bandwidth product
  * Minimum bandwidth ≈ 1/τ (for rectangular pulse)
  * Actual bandwidth depends on modulation (LFM, PSK, etc.)
"""

import numpy as np
from typing import Tuple, Dict, Optional
from dataclasses import dataclass
from enum import Enum


class RadarBand(Enum):
    """Standard radar frequency bands."""
    L_BAND = (1.0e9, 2.0e9)      # Long-range surveillance
    S_BAND = (2.0e9, 4.0e9)      # 3D search and track
    C_BAND = (4.0e9, 8.0e9)      # Weather, air traffic control
    X_BAND = (8.0e9, 12.0e9)     # Fire control, precise tracking
    KU_BAND = (12.0e9, 18.0e9)   # Airborne, high precision


@dataclass
class RadarParameters:
    """
    Physical radar parameters with realistic constraints.
    
    Attributes:
        carrier_freq (float): Center frequency in Hz
        pulse_duration (float): Pulse width in seconds (0.1-2 µs)
        pri (float): Pulse Repetition Interval in seconds
        peak_power (float): Peak transmitted power in watts (0.1-10 MW typical)
        tx_gain (float): Transmit antenna gain in dBi
        rx_gain (float): Receive antenna gain in dBi
        tx_antenna_noise_temp (float): Transmitter noise temperature (K)
        rx_antenna_noise_temp (float): Receiver noise temperature (K)
        system_noise_figure (float): System noise figure in dB (4-8 dB typical)
    """
    # Frequency domain
    carrier_freq: float = 10e9  # X-band default
    
    # Pulse characteristics
    pulse_duration: float = 1.0e-6  # 1 microsecond
    pri: float = 100e-6  # 100 microsecond = 10 kHz PRF
    
    # Power and gains
    peak_power: float = 1e6  # 1 Megawatt
    tx_gain: float = 35.0  # dBi
    rx_gain: float = 35.0  # dBi
    
    # Noise parameters
    tx_antenna_noise_temp: float = 300.0  # Room temperature (K)
    rx_antenna_noise_temp: float = 290.0  # ~Room temperature (K)
    system_noise_figure: float = 6.0  # dB
    
    @property
    def prf(self) -> float:
        """Pulse Repetition Frequency (Hz) = 1/PRI"""
        return 1.0 / self.pri
    
    @property
    def duty_cycle(self) -> float:
        """Duty cycle = pulse_duration * PRF (typical 1-10%)"""
        return self.pulse_duration * self.prf
    
    @property
    def range_resolution(self) -> float:
        """Range resolution in meters = c * pulse_duration / 2"""
        c = 3e8  # Speed of light
        return (c * self.pulse_duration) / 2
    
    @property
    def max_unambiguous_range(self) -> float:
        """Maximum unambiguous range = c * PRI / 2"""
        c = 3e8
        return (c * self.pri) / 2
    
    @property
    def average_power(self) -> float:
        """Average power = peak_power * duty_cycle"""
        return self.peak_power * self.duty_cycle
    
    @property
    def wavelength(self) -> float:
        """Wavelength = c / frequency"""
        c = 3e8
        return c / self.carrier_freq
    
    def validate(self) -> bool:
        """Validate parameters are physically realistic."""
        checks = []
        
        # Duty cycle constraint
        if self.duty_cycle > 0.5:
            raise ValueError(f"Duty cycle {self.duty_cycle:.1%} exceeds 50% maximum")
        
        # Pulse duration constraint
        if self.pulse_duration < 0.01e-6 or self.pulse_duration > 10e-6:
            print(f"Warning: Pulse duration {self.pulse_duration*1e6:.2f} µs outside typical range")
        
        # PRI constraint (typically PRF 1-10 kHz)
        if self.prf < 1000 or self.prf > 100e3:
            print(f"Warning: PRF {self.prf/1000:.1f} kHz outside typical range")
        
        # Power constraints
        if self.peak_power < 100 or self.peak_power > 100e6:
            print(f"Warning: Peak power {self.peak_power:.2e} W outside typical range")
        
        return True


class PulseRadar:
    """
    Generates realistic pulse radar signals with proper signal chain modeling.
    
    Signal chain:
    1. Pulse envelope generation
    2. Frequency modulation (carrier modulation or LFM)
    3. Pulse train generation at PRI intervals
    4. Optional filtering and windowing
    """
    
    def __init__(self, params: RadarParameters, sampling_rate: float = 1e9):
        """
        Initialize pulse radar generator.
        
        Args:
            params: RadarParameters object with radar configuration
            sampling_rate: ADC sampling rate in Hz (typically 1-10 GHz for X-band)
        """
        self.params = params
        self.sampling_rate = sampling_rate
        self.samples_per_pulse = int(np.ceil(self.params.pulse_duration * self.sampling_rate))
        self.samples_per_pri = int(np.ceil(self.params.pri * self.sampling_rate))
        
        # Precompute carrier phase
        self._t_pulse = np.arange(self.samples_per_pulse) / self.sampling_rate
        self._carrier_phase = 2 * np.pi * self.params.carrier_freq * self._t_pulse
        
        # Precompute amplitude scaling (square root of peak power for voltage normalization)
        self._amplitude = np.sqrt(2 * self.params.peak_power * 50)  # Assuming 50-ohm system
    
    def rectangular_pulse(self) -> np.ndarray:
        """
        Generate rectangular (unmodulated) pulse.
        
        Physical interpretation:
        - Simplest pulse shape
        - High range sidelobe levels (-13 dB)
        - Used for basic surveillance radars
        """
        pulse = np.ones(self.samples_per_pulse)
        return pulse
    
    def hamming_windowed_pulse(self) -> np.ndarray:
        """
        Generate Hamming-windowed pulse.
        
        Physical interpretation:
        - Reduced sidelobe levels (-43 dB)
        - Broader main lobe than rectangular
        - Tradeoff: better clutter suppression vs. worse range resolution
        """
        window = np.hamming(self.samples_per_pulse)
        return window
    
    def hann_windowed_pulse(self) -> np.ndarray:
        """
        Generate Hann (Hanning) windowed pulse.
        
        Physical interpretation:
        - Even lower sidelobe levels (-32 dB)
        - Broader main lobe
        - Good balance for fire-control radars
        """
        window = np.hann(self.samples_per_pulse)
        return window
    
    def lfm_chirp_pulse(self, bandwidth: Optional[float] = None) -> np.ndarray:
        """
        Generate Linear Frequency Modulation (LFM) chirp pulse.
        
        Physical interpretation:
        - Bandwidth-Time product: B*τ ≥ 1/τ (minimum Heisenberg limit)
        - Modern radars use B*τ = 100-500 for pulse compression
        - Allows high range resolution with long pulse duration
        - Reduces peak power requirement
        
        Args:
            bandwidth: Chirp bandwidth in Hz. If None, uses 1/pulse_duration
        
        Returns:
            Complex LFM chirp signal
        """
        if bandwidth is None:
            bandwidth = 1 / self.params.pulse_duration
        
        # LFM modulation: frequency sweep from -BW/2 to +BW/2 over pulse duration
        t = self._t_pulse
        instantaneous_freq = (bandwidth / self.params.pulse_duration) * t
        phase = 2 * np.pi * instantaneous_freq * t / 2
        
        # Include carrier
        lfm_signal = np.exp(1j * (self._carrier_phase + phase))
        
        # Apply Hamming window for sidelobe control
        window = np.hamming(self.samples_per_pulse)
        return lfm_signal * window
    
    def generate_pulse_train(self, num_pulses: int, envelope_func=None) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate train of radar pulses.
        
        Args:
            num_pulses: Number of pulses in the burst
            envelope_func: Function to generate pulse envelope. 
                         If None, uses rectangular pulse.
        
        Returns:
            (signal, time_vector): Complex baseband signal and time vector
        """
        if envelope_func is None:
            envelope_func = self.rectangular_pulse
        
        # Total samples needed
        total_samples = num_pulses * self.samples_per_pri
        signal = np.zeros(total_samples, dtype=complex)
        
        # Get pulse envelope (unmodulated)
        envelope = envelope_func()
        
        # Place pulses at PRI intervals
        for i in range(num_pulses):
            start_idx = i * self.samples_per_pri
            end_idx = start_idx + self.samples_per_pulse
            
            # Modulate envelope with carrier
            modulated = envelope * np.exp(1j * self._carrier_phase)
            signal[start_idx:end_idx] = modulated * self._amplitude
        
        # Time vector
        time_vector = np.arange(total_samples) / self.sampling_rate
        
        return signal, time_vector
    
    def add_frequency_modulation(self, signal: np.ndarray, time_vector: np.ndarray,
                                phase_offset: float = 0.0) -> np.ndarray:
        """
        Apply phase modulation to signal (for PSK, FSK encoding).
        
        Physical interpretation:
        - Phase modulation increases bandwidth
        - Improves clutter decorrelation
        - Enables pulse compression with matched filtering
        
        Args:
            signal: Input signal
            time_vector: Time vector
            phase_offset: Additional phase offset in radians
        
        Returns:
            Phase-modulated signal
        """
        phase_mod = np.exp(1j * (2 * np.pi * self.params.carrier_freq * time_vector + phase_offset))
        return signal * phase_mod
    
    def get_transmit_characteristics(self) -> Dict[str, float]:
        """Return key transmit characteristics for documentation."""
        return {
            'carrier_freq_GHz': self.params.carrier_freq / 1e9,
            'wavelength_cm': self.params.wavelength * 100,
            'pulse_duration_us': self.params.pulse_duration * 1e6,
            'pri_us': self.params.pri * 1e6,
            'prf_kHz': self.params.prf / 1000,
            'duty_cycle_%': self.params.duty_cycle * 100,
            'range_resolution_m': self.params.range_resolution,
            'max_unambiguous_range_km': self.params.max_unambiguous_range / 1000,
            'peak_power_W': self.params.peak_power,
            'average_power_W': self.params.average_power,
        }
