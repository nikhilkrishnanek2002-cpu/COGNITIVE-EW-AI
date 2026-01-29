"""
Realistic Noise and Clutter Models for Radar Signals
======================================================

PHYSICAL MODELS:

1. RECEIVER NOISE (Thermal/Johnson Noise):
   - Power spectral density: N0 = k_B * T * F
     * k_B = Boltzmann constant (1.38e-23 J/K)
     * T = Effective noise temperature (K)
     * F = Noise figure (linear)
   - Gaussian, white across receiver bandwidth
   - Typical SNR_min ≈ 10-15 dB for detection

2. CLUTTER:
   - Radar Cross Section (RCS): σ = reflected power / incident power
     * Point target: σ_point (1-100 m² for fighter jet)
     * Distributed clutter: σ_clutter per unit area
     * RCS frequency dependent: σ ∝ f^4 at optical region (Rayleigh)
   
   - Clutter Power: P_clutter = P_transmitted * σ_clutter * Range_illuminated / Range²
   - Clutter-to-Noise Ratio (CNR): determines CFAR thresholds
   
   - Rain Clutter: σ_rain ≈ 10^(-30 to -20) per unit volume
   - Sea Clutter: σ_sea ≈ 10^(-20 to -10) per unit area (grazing angle dependent)
   - Chaff (RFI): Deliberate reflectors, σ_chaff >> σ_target

3. MULTIPATH/COHERENT INTERFERENCE:
   - Ground bounce, building reflections
   - Phase coherent: creates constructive/destructive interference
   - Typically affects low grazing angles (<5°)

4. DOPPLER EFFECTS:
   - Velocity-induced frequency shift: Δf = 2*v*f/c
   - Moving clutter generates Doppler smear
   - MTI (Moving Target Indicator) exploits this difference
"""

import numpy as np
from typing import Tuple, Optional
from dataclasses import dataclass
import warnings


@dataclass
class NoiseParameters:
    """
    Thermal noise parameters for realistic receiver modeling.
    
    Attributes:
        noise_figure_db (float): System noise figure in dB (4-8 typical)
        receiver_bandwidth (float): Receiver IF bandwidth in Hz
        reference_temp (float): Reference temperature in Kelvin (typically 290 K)
    """
    noise_figure_db: float = 6.0
    receiver_bandwidth: float = 2e6  # 2 MHz typical
    reference_temp: float = 290.0
    
    @property
    def noise_figure_linear(self) -> float:
        return 10 ** (self.noise_figure_db / 10)
    
    @property
    def noise_power_watts(self) -> float:
        """
        Thermal noise power: N = k_B * T * F * B
        
        k_B = Boltzmann constant
        T = Reference temperature
        F = Noise figure (linear)
        B = Bandwidth
        """
        k_b = 1.38e-23  # Boltzmann constant
        return k_b * self.reference_temp * self.noise_figure_linear * self.receiver_bandwidth
    
    @property
    def noise_power_dbm(self) -> float:
        return 10 * np.log10(self.noise_power_watts * 1000)


@dataclass
class ClutterParameters:
    """
    Radar clutter model parameters.
    
    Attributes:
        rcs_per_m2 (float): RCS per unit area (m²/m²) for distributed clutter
        clutter_altitude (float): Altitude of clutter (m)
        clutter_range (float): Range to clutter (m)
        doppler_bandwidth_hz (float): Clutter Doppler bandwidth in Hz
        correlation_time_us (float): Clutter correlation time in microseconds
    """
    rcs_per_m2: float = 1e-3  # Typical sea clutter, grazing angle > 5°
    clutter_altitude: float = 0.0  # Sea level
    clutter_range: float = 50e3  # 50 km
    doppler_bandwidth_hz: float = 100.0  # Hz, depends on radar velocity and wind
    correlation_time_us: float = 10.0


class ThermalNoiseGenerator:
    """
    Generate realistic Gaussian thermal noise.
    
    Physical basis:
    - White Gaussian noise across receiver bandwidth
    - Power determined by noise figure and system parameters
    - Voltage amplitude: V = sqrt(2 * P_noise * Z) where Z = 50 Ohms
    """
    
    def __init__(self, params: NoiseParameters):
        self.params = params
        # Convert thermal noise power to voltage RMS in 50-ohm system
        self._noise_voltage_rms = np.sqrt(2 * self.params.noise_power_watts * 50)
    
    def generate(self, num_samples: int, seed: Optional[int] = None) -> np.ndarray:
        """
        Generate complex Gaussian noise.
        
        Args:
            num_samples: Number of samples
            seed: Random seed for reproducibility
        
        Returns:
            Complex Gaussian noise (I + jQ components)
        """
        if seed is not None:
            np.random.seed(seed)
        
        # Generate I and Q channels independently (circular Gaussian)
        i_channel = np.random.normal(0, self._noise_voltage_rms / np.sqrt(2), num_samples)
        q_channel = np.random.normal(0, self._noise_voltage_rms / np.sqrt(2), num_samples)
        
        return i_channel + 1j * q_channel
    
    def get_snr_calculation(self, signal_power_w: float) -> float:
        """Calculate SNR in dB for given signal power."""
        snr_linear = signal_power_w / self.params.noise_power_watts
        return 10 * np.log10(snr_linear)


class ClutterGenerator:
    """
    Generate distributed clutter with realistic spatial and Doppler structure.
    
    Physical model:
    - Clutter power distributed across resolution cells
    - Spatial correlation based on clutter extent
    - Doppler correlation based on wind/motion
    """
    
    def __init__(self, params: ClutterParameters, sampling_rate: float = 1e9):
        self.params = params
        self.sampling_rate = sampling_rate
    
    def rayleigh_faded_clutter(self, num_samples: int, 
                               correlation_length: Optional[int] = None,
                               seed: Optional[int] = None) -> np.ndarray:
        """
        Generate Rayleigh-distributed clutter with spatial correlation.
        
        Physical interpretation:
        - Rayleigh envelope: many independent scatterers (Gaussian components)
        - Realistic for sea clutter, rain, vegetation
        - Correlation length: ~λ/2 (resolution cell size)
        
        Args:
            num_samples: Number of samples
            correlation_length: Correlation length in samples (~wavelength/2)
            seed: Random seed
        
        Returns:
            Complex clutter signal
        """
        if seed is not None:
            np.random.seed(seed)
        
        if correlation_length is None:
            # Assume X-band (10 GHz), wavelength ~3 cm, resolution cell ~15 m
            correlation_length = 50  # samples
        
        # Generate uncorrelated Gaussian components
        num_scatterers = 20
        clutter = np.zeros(num_samples, dtype=complex)
        
        for _ in range(num_scatterers):
            # Generate complex exponentials for each scatterer
            phase = np.random.uniform(0, 2*np.pi, num_samples)
            amplitude = np.random.exponential(1.0, num_samples)
            clutter += amplitude * np.exp(1j * phase)
        
        # Normalize by number of scatterers
        clutter /= np.sqrt(num_scatterers)
        
        # Apply spatial correlation via low-pass filtering
        from scipy import signal
        b, a = signal.butter(2, 0.1)  # Low-pass filter
        clutter_real = signal.lfilter(b, a, np.real(clutter))
        clutter_imag = signal.lfilter(b, a, np.imag(clutter))
        clutter = clutter_real + 1j * clutter_imag
        
        return clutter / np.sqrt(np.mean(np.abs(clutter)**2))
    
    def log_normal_rcs_clutter(self, num_samples: int,
                               mean_rcs_db: float = -10.0,
                               std_dev_db: float = 3.0,
                               seed: Optional[int] = None) -> np.ndarray:
        """
        Generate log-normal distributed clutter (more realistic for sea/land clutter).
        
        Physical interpretation:
        - Sea clutter RCS follows log-normal distribution
        - Mean RCS depends on grazing angle, wind speed, frequency
        - Speckle statistics: μ = 0.12-0.25 (average per cell)
        
        Args:
            num_samples: Number of samples
            mean_rcs_db: Mean RCS in dB
            std_dev_db: Standard deviation in dB
            seed: Random seed
        
        Returns:
            Complex clutter signal
        """
        if seed is not None:
            np.random.seed(seed)
        
        # Generate log-normal envelope
        log_normal_env = np.random.lognormal(mean_rcs_db, std_dev_db, num_samples)
        
        # Generate random phases
        phase = np.random.uniform(0, 2*np.pi, num_samples)
        
        # Combine to form complex clutter
        clutter = log_normal_env * np.exp(1j * phase)
        
        return clutter / np.sqrt(np.mean(np.abs(clutter)**2))
    
    def coherent_multipath_clutter(self, primary_signal: np.ndarray,
                                    reflection_delay_samples: int,
                                    reflection_amplitude: float,
                                    phase_shift: float) -> np.ndarray:
        """
        Generate coherent multipath/ground bounce clutter.
        
        Physical interpretation:
        - Signal reflects off ground, building, etc.
        - Introduces time-delayed, phase-shifted copy
        - Frequency independent (coherent path)
        - Causes fading nulls when primary + reflection cancel
        
        Args:
            primary_signal: Original radar signal
            reflection_delay_samples: Delay of reflected path
            reflection_amplitude: Relative amplitude (0-1)
            phase_shift: Additional phase shift in radians
        
        Returns:
            Signal + multipath clutter
        """
        clutter = np.zeros_like(primary_signal)
        
        # Shift and scale primary signal
        reflected = np.zeros_like(primary_signal)
        if reflection_delay_samples < len(primary_signal):
            reflected[reflection_delay_samples:] = primary_signal[:-reflection_delay_samples]
        
        # Apply amplitude and phase
        reflected *= reflection_amplitude * np.exp(1j * phase_shift)
        
        return primary_signal + reflected
    
    def doppler_modulation(self, signal: np.ndarray, time_vector: np.ndarray,
                          velocity_mps: float, carrier_freq: float) -> np.ndarray:
        """
        Apply Doppler shift to clutter.
        
        Physical interpretation:
        - Moving clutter exhibits frequency shift: Δf = 2*v*f/c
        - v = velocity (m/s)
        - f = carrier frequency (Hz)
        - c = speed of light (m/s)
        
        Args:
            signal: Input signal
            time_vector: Time vector
            velocity_mps: Radial velocity (m/s)
            carrier_freq: Carrier frequency (Hz)
        
        Returns:
            Doppler-shifted signal
        """
        c = 3e8
        doppler_shift = 2 * velocity_mps * carrier_freq / c
        
        # Apply frequency shift via phase modulation
        phase_mod = np.exp(1j * 2 * np.pi * doppler_shift * time_vector)
        
        return signal * phase_mod


class RFIGenerator:
    """Generate Intentional RF Interference (RFID, comms, electronic warfare)."""
    
    @staticmethod
    def cw_jammer(duration: float, carrier_freq: float, sampling_rate: float,
                 power_dbm: float = 0.0) -> np.ndarray:
        """
        Continuous Wave (CW) jammer.
        
        Physical interpretation:
        - Unmodulated carrier
        - Simplest jammer to generate
        - Effective power across entire receiver bandwidth
        """
        num_samples = int(duration * sampling_rate)
        t = np.arange(num_samples) / sampling_rate
        
        power_watts = 10 ** (power_dbm / 10) / 1000
        amplitude = np.sqrt(2 * power_watts * 50)
        
        signal = amplitude * np.exp(1j * 2 * np.pi * carrier_freq * t)
        return signal
    
    @staticmethod
    def chirp_jammer(duration: float, carrier_freq: float, bandwidth: float,
                    sampling_rate: float, power_dbm: float = 0.0) -> np.ndarray:
        """
        Swept frequency (chirp) jammer.
        
        Physical interpretation:
        - Frequency sweep covers wide bandwidth
        - Effective against narrowband radars
        - More sophisticated jamming technique
        """
        num_samples = int(duration * sampling_rate)
        t = np.arange(num_samples) / sampling_rate
        
        power_watts = 10 ** (power_dbm / 10) / 1000
        amplitude = np.sqrt(2 * power_watts * 50)
        
        # Linear frequency sweep
        sweep_rate = bandwidth / duration
        phase = 2 * np.pi * (carrier_freq * t + 0.5 * sweep_rate * t**2)
        
        signal = amplitude * np.exp(1j * phase)
        return signal
    
    @staticmethod
    def pulsed_jammer(duration: float, carrier_freq: float, pri: float,
                     pulse_duration: float, sampling_rate: float,
                     power_dbm: float = 0.0) -> np.ndarray:
        """
        Pulsed jammer synchronized with target radar.
        
        Physical interpretation:
        - Jams at target radar's PRF
        - Coherent or incoherent pulse trains
        - Highly effective against pulse radars
        """
        num_samples = int(duration * sampling_rate)
        t = np.arange(num_samples) / sampling_rate
        
        power_watts = 10 ** (power_dbm / 10) / 1000
        amplitude = np.sqrt(2 * power_watts * 50)
        
        # Create pulse modulation
        pulse_mod = np.where(np.mod(t, pri) < pulse_duration, 1.0, 0.0)
        
        # Carrier
        carrier = np.exp(1j * 2 * np.pi * carrier_freq * t)
        
        signal = amplitude * pulse_mod * carrier
        return signal
