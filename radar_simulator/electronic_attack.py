"""
Electronic Attack (EA) Module - Jamming Techniques
===================================================

Implements realistic electronic attack methods used in EW:
1. Noise Jamming - Covers radar with wideband noise
2. Deceptive Jamming - False radar returns to deceive tracking
3. RGPO/VGPO - Range/Velocity Gate Pull-Off (tracking gate manipulation)
4. DRFM - Digital RF Memory (signal recording + replay)

All techniques degrade radar tracking performance realistically.
"""

import numpy as np
from scipy import signal
from scipy.signal import windows
from dataclasses import dataclass
from typing import Tuple, Dict, List, Optional
import warnings
from heartbeat import heartbeat


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class JammingSignal:
    """Container for jamming signal and metadata."""
    iq_samples: np.ndarray  # Complex IQ samples
    power_dbm: float        # Signal power in dBm
    bandwidth_mhz: float    # Occupied bandwidth in MHz
    technique: str          # Jamming technique name
    parameters: Dict        # Technique-specific parameters
    
    def get_magnitude_db(self) -> float:
        """Get RMS magnitude in dB (relative to 1V)."""
        rms = np.sqrt(np.mean(np.abs(self.iq_samples)**2))
        return 20 * np.log10(rms + 1e-10)


@dataclass
class TrackingDegradation:
    """Quantifies radar tracking performance degradation."""
    range_error_m: float        # Range gate error in meters
    velocity_error_ms: float    # Velocity gate error in m/s
    snr_loss_db: float          # SNR loss in dB
    tracking_state: str         # "locked", "slipping", "lost"
    gate_slip_probability: float  # Probability tracking gate slips
    re_acquisition_time_ms: float  # Time to re-acquire if lock lost
    
    def is_lock_lost(self) -> bool:
        """Determine if radar loses lock."""
        return self.tracking_state == "lost"
    
    def is_slipping(self) -> bool:
        """Determine if tracking gate is slipping."""
        return self.tracking_state == "slipping"


@dataclass
class RadarTargetState:
    """Current radar target track state."""
    range_m: float              # Current range to target (meters)
    velocity_ms: float          # Current velocity (m/s)
    range_rate_ms: float        # Range rate (m/s) = closing velocity
    snr_db: float              # Signal-to-Noise Ratio (dB)
    track_gate_width_m: float  # Range tracking gate width (meters)
    velocity_gate_width_ms: float  # Velocity tracking gate width (m/s)
    
    def range_gate_edges(self) -> Tuple[float, float]:
        """Get range gate early/late edges (meters)."""
        half_width = self.track_gate_width_m / 2
        return (self.range_m - half_width, self.range_m + half_width)
    
    def velocity_gate_edges(self) -> Tuple[float, float]:
        """Get velocity gate edges (m/s)."""
        half_width = self.velocity_gate_width_ms / 2
        return (self.velocity_ms - half_width, self.velocity_ms + half_width)


# ============================================================================
# NOISE JAMMING
# ============================================================================

class NoiseJammingAttack:
    """
    Noise Jamming: Covers entire radar band with wideband thermal noise.
    
    Mechanism:
    - Transmit high-power broadband noise across radar's operating band
    - Raises receiver noise floor
    - Degrades SNR of radar returns
    - May cause range/velocity estimation errors
    
    Effectiveness depends on:
    - Jam-to-Signal Ratio (J/S) at receiver
    - Radar integration time
    - Pulse repetition frequency
    """
    
    def __init__(self, sample_rate_mhz: float = 1000.0):
        """
        Initialize noise jamming attack.
        
        Args:
            sample_rate_mhz: Sample rate in MHz
        """
        self.sample_rate_mhz = sample_rate_mhz
        self.sample_rate_hz = sample_rate_mhz * 1e6
    
    def generate_noise_jam(
        self,
        bandwidth_mhz: float,
        duration_us: float,
        power_dbm: float,
        jamming_efficiency: float = 0.9
    ) -> JammingSignal:
        """
        Generate noise jamming signal.
        
        Args:
            bandwidth_mhz: Jamming bandwidth in MHz
            duration_us: Signal duration in microseconds
            power_dbm: Jamming power in dBm
            jamming_efficiency: Efficiency factor (0.0-1.0)
            
        Returns:
            JammingSignal with noise samples
        """
        # Calculate number of samples
        num_samples = int((duration_us * 1e-6) * self.sample_rate_hz)
        
        # Generate complex Gaussian noise (white noise)
        noise = (
            np.random.randn(num_samples) + 
            1j * np.random.randn(num_samples)
        ) / np.sqrt(2)
        
        # Apply spectral shaping (if bandwidth < sample rate)
        if bandwidth_mhz < self.sample_rate_mhz:
            noise = self._shape_spectrum(noise, bandwidth_mhz)
        
        # Scale to desired power level
        target_rms = self._dbm_to_rms(power_dbm, 50)  # 50 ohm impedance
        current_rms = np.sqrt(np.mean(np.abs(noise)**2))
        noise = noise * (target_rms / (current_rms + 1e-10))
        
        # Apply jamming efficiency (some energy wasted as modulation sidebands)
        noise = noise * np.sqrt(jamming_efficiency)
        
        return JammingSignal(
            iq_samples=noise,
            power_dbm=power_dbm,
            bandwidth_mhz=bandwidth_mhz,
            technique="noise_jamming",
            parameters={
                "efficiency": jamming_efficiency,
                "spectral_shape": "gaussian"
            }
        )
    
    def calculate_snr_degradation(
        self,
        jam_power_dbm: float,
        signal_power_dbm: float,
        radar_bandwidth_mhz: float,
        jam_bandwidth_mhz: float
    ) -> float:
        """
        Calculate SNR degradation due to noise jamming.
        
        Formula: SNR_degraded = SNR_original - (J/S) - BW_loss
        where:
        - J/S = Jam-to-Signal ratio
        - BW_loss = 10*log10(jam_bandwidth / radar_bandwidth)
        
        Args:
            jam_power_dbm: Jamming power at receiver
            signal_power_dbm: Signal power at receiver
            radar_bandwidth_mhz: Radar receiver bandwidth
            jam_bandwidth_mhz: Jamming bandwidth
            
        Returns:
            SNR degradation in dB (positive = degradation)
        """
        js_ratio = jam_power_dbm - signal_power_dbm
        
        # Spreading loss: narrowband radar less affected by wideband jam
        if jam_bandwidth_mhz >= radar_bandwidth_mhz:
            bw_factor = 0  # Full jam power in band
        else:
            bw_factor = 10 * np.log10(radar_bandwidth_mhz / jam_bandwidth_mhz)
        
        degradation = js_ratio - bw_factor
        return max(0, degradation)
    
    def _shape_spectrum(self, noise: np.ndarray, bandwidth_mhz: float) -> np.ndarray:
        """Shape noise spectrum using windowing."""
        num_samples = len(noise)
        fft = np.fft.fft(noise)
        
        # Bandwidth in frequency bins (minimum 2 bins for DC symmetry)
        freq_bins = max(2, int((bandwidth_mhz / self.sample_rate_mhz) * num_samples))
        
        # Create rectangular spectrum mask
        mask = np.zeros(num_samples)
        half_bins = freq_bins // 2
        mask[:half_bins] = 1
        mask[-half_bins:] = 1
        
        fft_shaped = fft * mask
        return np.fft.ifft(fft_shaped)
    
    @staticmethod
    def _dbm_to_rms(power_dbm: float, impedance_ohm: float = 50.0) -> float:
        """Convert power in dBm to RMS voltage."""
        power_w = 10 ** ((power_dbm - 30) / 10)
        rms_v = np.sqrt(power_w * impedance_ohm)
        return rms_v


# ============================================================================
# DECEPTIVE JAMMING (False Targets)
# ============================================================================

class DeceptiveJammingAttack:
    """
    Deceptive Jamming: Transmit false radar returns to create decoys.
    
    Mechanism:
    - Receive radar pulses
    - Generate false returns at different ranges
    - Radar sees multiple targets
    - Forces radar to decide which is real
    - Can overwhelm tracking with clutter
    
    Effectiveness depends on:
    - Deception pattern (false target placement)
    - Deception gain (power of false returns)
    - Radar signal processing sophistication
    """
    
    def __init__(self, sample_rate_mhz: float = 1000.0):
        """
        Initialize deceptive jamming.
        
        Args:
            sample_rate_mhz: Sample rate in MHz
        """
        self.sample_rate_mhz = sample_rate_mhz
        self.sample_rate_hz = sample_rate_mhz * 1e6
        self.c = 3e8  # Speed of light (m/s)
    
    def generate_false_target(
        self,
        true_range_m: float,
        deceptive_range_m: float,
        radar_pulse_width_us: float,
        radar_power_dbm: float,
        deception_gain_db: float = 0.0,
        phase_modulation: Optional[np.ndarray] = None
    ) -> JammingSignal:
        """
        Generate false radar return at different range.
        
        Args:
            true_range_m: True target range (meters)
            deceptive_range_m: False target range (meters)
            radar_pulse_width_us: Radar pulse width (microseconds)
            radar_power_dbm: Radar transmit power (dBm)
            deception_gain_db: Deception gain relative to true return (dB)
            phase_modulation: Optional phase modulation (array)
            
        Returns:
            JammingSignal with false return
        """
        # Two-way radar equation gives received power proportional to 1/R^4
        true_attenuation = (true_range_m / 1000)**4  # Normalized
        decep_attenuation = (deceptive_range_m / 1000)**4
        
        # Deceptive return power
        natural_ratio = true_attenuation / decep_attenuation
        deception_power_ratio = 10 ** (deception_gain_db / 10) * natural_ratio
        
        # Create pulse-like signal
        num_samples = max(10, int((radar_pulse_width_us * 1e-6) * self.sample_rate_hz))
        
        # Rectangular pulse with raised cosine edges
        try:
            window = windows.tukey(num_samples, alpha=0.2)
        except Exception as e:
            print(f"⚠️ [EA] Tukey window failed, falling back to Hamming: {str(e)}")
            window = windows.hamming(num_samples)
        pulse = window * np.exp(1j * 2 * np.pi * np.random.rand())
        
        # Apply phase modulation if provided
        if phase_modulation is not None:
            phase = phase_modulation[:num_samples]
            pulse = pulse * np.exp(1j * phase)
        
        # Scale for deceptive return power
        deceptive_rms = np.sqrt(deception_power_ratio)
        pulse = pulse * deceptive_rms
        
        # Calculate delay between true and deceptive ranges
        range_diff = deceptive_range_m - true_range_m
        time_delay_us = (2 * range_diff / self.c) * 1e6
        
        return JammingSignal(
            iq_samples=pulse,
            power_dbm=radar_power_dbm - 10*np.log10(decep_attenuation),
            bandwidth_mhz=1.0 / (radar_pulse_width_us * 1e-6) / 1e6,
            technique="deceptive_jamming",
            parameters={
                "true_range_m": true_range_m,
                "deceptive_range_m": deceptive_range_m,
                "range_diff_m": range_diff,
                "time_delay_us": time_delay_us,
                "deception_gain_db": deception_gain_db
            }
        )
    
    def generate_false_target_swarm(
        self,
        true_range_m: float,
        num_decoys: int,
        swarm_radius_m: float,
        radar_pulse_width_us: float,
        radar_power_dbm: float,
        deception_gain_db: float = 0.0
    ) -> List[JammingSignal]:
        """
        Generate multiple false targets (swarm deception).
        
        Args:
            true_range_m: True target range
            num_decoys: Number of false targets
            swarm_radius_m: Swarm extends ±swarm_radius around true range
            radar_pulse_width_us: Radar pulse width
            radar_power_dbm: Radar power
            deception_gain_db: Deception gain
            
        Returns:
            List of JammingSignals
        """
        decoys = []
        
        # Space decoys evenly around true range
        decoy_ranges = np.linspace(
            true_range_m - swarm_radius_m,
            true_range_m + swarm_radius_m,
            num_decoys + 2
        )[1:-1]  # Exclude endpoints
        
        for decoy_range in decoy_ranges:
            decoy = self.generate_false_target(
                true_range_m=true_range_m,
                deceptive_range_m=decoy_range,
                radar_pulse_width_us=radar_pulse_width_us,
                radar_power_dbm=radar_power_dbm,
                deception_gain_db=deception_gain_db
            )
            decoys.append(decoy)
        
        return decoys
    
    def calculate_tracking_confusion(
        self,
        true_range_m: float,
        decoy_ranges_m: List[float],
        radar_range_resolution_m: float
    ) -> Dict[str, float]:
        """
        Calculate radar's difficulty in distinguishing true target from decoys.
        
        Args:
            true_range_m: True target range
            decoy_ranges_m: List of decoy ranges
            radar_range_resolution_m: Radar range resolution
            
        Returns:
            Dict with confusion metrics
        """
        # Count how many decoys within resolution cell of true target
        confusion_level = 0
        decoys_in_cell = 0
        
        for decoy_range in decoy_ranges_m:
            range_diff = abs(decoy_range - true_range_m)
            if range_diff < radar_range_resolution_m:
                decoys_in_cell += 1
                confusion_level += 1.0 / (1 + range_diff / radar_range_resolution_m)
        
        # Confusion probability: (decoys in cell) / (total decoys)  
        confusion_prob = decoys_in_cell / max(1.0, len(decoy_ranges_m)) * 0.8
        
        return {
            "confusion_level": confusion_level,
            "decoys_in_resolution_cell": decoys_in_cell,
            "confusion_probability": min(1.0, confusion_prob),
            "total_decoys": len(decoy_ranges_m)
        }


# ============================================================================
# RANGE GATE PULL-OFF (RGPO)
# ============================================================================

class RGPOAttack:
    """
    Range Gate Pull-Off: Gradually move false return outside tracking gate.
    
    Mechanism:
    - Transmit false returns slightly offset from true target range
    - Gradually increase offset (pull off)
    - Radar tries to center gate on strongest return
    - True target falls out of gate
    - Tracking gate "pulled off" from true target
    
    Timeline:
    1. Gate initially locks on both true + decoy
    2. Decoy power slightly greater than true return
    3. Radar gate centers on decoy
    4. Decoy offset increases gradually (ramp at ~100 m/s)
    5. Gate pulled away from true target
    6. Lock lost or switched to decoy
    """
    
    def __init__(self, sample_rate_mhz: float = 1000.0):
        """
        Initialize RGPO attack.
        
        Args:
            sample_rate_mhz: Sample rate in MHz
        """
        self.sample_rate_mhz = sample_rate_mhz
        self.sample_rate_hz = sample_rate_mhz * 1e6
        self.c = 3e8  # Speed of light
    
    def generate_rgpo_sequence(
        self,
        true_range_m: float,
        target_state: RadarTargetState,
        duration_ms: float,
        pulloff_rate_ms: float = 100.0,
        initial_offset_m: float = 10.0,
        deception_gain_db: float = 3.0
    ) -> List[Tuple[float, float, float]]:
        """
        Generate RGPO attack sequence over time.
        
        The false return gradually separates from the true target.
        
        Args:
            true_range_m: True target range (meters)
            target_state: Current radar tracking state
            duration_ms: Duration of attack (milliseconds)
            pulloff_rate_ms: Rate of range separation (m/s)
            initial_offset_m: Initial false return offset (meters)
            deception_gain_db: Deception return power (dB above true)
            
        Returns:
            List of (time_ms, decoy_range_m, gate_error_m) tuples
        """
        num_samples = max(10, int(duration_ms / 100))  # 100 Hz update rate
        
        sequence = []
        gate_position = true_range_m  # Initially locked on true target
        
        for t_idx in range(num_samples):
            t_ms = (t_idx * duration_ms) / num_samples
            
            # Decoy range pulls off at constant rate
            decoy_range = true_range_m + initial_offset_m + (pulloff_rate_ms * t_ms / 1000.0)
            
            # Radar tries to center gate on strongest return
            # With deception gain, gate pulled toward decoy
            # Convert dB gain to linear power ratio
            gain_linear = 10 ** (deception_gain_db / 10)
            
            pull_strength = 0.2  # How much gate moves per sample (tunable)
            target_position = (true_range_m + gain_linear * decoy_range) / (1 + gain_linear)
            
            gate_position = gate_position + pull_strength * (target_position - gate_position)
            gate_error = abs(gate_position - true_range_m)
            
            sequence.append((t_ms, decoy_range, gate_error))
        
        return sequence
    
    def calculate_pulloff_success(
        self,
        sequence: List[Tuple[float, float, float]],
        target_state: RadarTargetState,
        lock_threshold_m: float = 50.0
    ) -> Dict[str, float]:
        """
        Determine if RGPO attack successfully pulled off tracking gate.
        
        Args:
            sequence: RGPO sequence from generate_rgpo_sequence()
            target_state: Radar tracking state
            lock_threshold_m: Gate error beyond this = lock lost (meters)
            
        Returns:
            Dict with pulloff metrics
        """
        gate_errors = [item[2] for item in sequence]
        time_ms = [item[0] for item in sequence]
        
        # Find when gate error exceeds threshold
        pulloff_time_ms = None
        for t, error in zip(time_ms, gate_errors):
            if error > lock_threshold_m:
                pulloff_time_ms = t
                break
        
        success = pulloff_time_ms is not None
        
        return {
            "success": success,
            "pulloff_time_ms": pulloff_time_ms if success else None,
            "max_gate_error_m": max(gate_errors),
            "final_gate_error_m": gate_errors[-1],
            "gate_lost_probability": min(1.0, max(gate_errors) / (lock_threshold_m + 1))
        }


# ============================================================================
# VELOCITY GATE PULL-OFF (VGPO)
# ============================================================================

class VGPOAttack:
    """
    Velocity Gate Pull-Off: Deceive radar about target velocity.
    
    Mechanism:
    - Generate false return with different Doppler shift
    - Radar calculates velocity from Doppler
    - False return has velocity different from true target
    - Radar's velocity gate centers on false Doppler
    - True target falls out of velocity gate
    - Tracking gate "pulled off" in velocity domain
    
    Implementation:
    - Create false returns at shifted frequency
    - Frequency shift = (2 * target_velocity / c) * radar_frequency
    """
    
    def __init__(self, sample_rate_mhz: float = 1000.0):
        """
        Initialize VGPO attack.
        
        Args:
            sample_rate_mhz: Sample rate in MHz
        """
        self.sample_rate_mhz = sample_rate_mhz
        self.sample_rate_hz = sample_rate_mhz * 1e6
        self.c = 3e8
    
    def generate_false_doppler_return(
        self,
        true_velocity_ms: float,
        false_velocity_ms: float,
        radar_frequency_mhz: float,
        pulse_width_us: float,
        radar_power_dbm: float,
        deception_gain_db: float = 3.0
    ) -> JammingSignal:
        """
        Generate false return with different Doppler shift.
        
        Args:
            true_velocity_ms: True target velocity (m/s)
            false_velocity_ms: False target velocity (m/s)
            radar_frequency_mhz: Radar carrier frequency (MHz)
            pulse_width_us: Radar pulse width (µs)
            radar_power_dbm: Radar power (dBm)
            deception_gain_db: Deception gain (dB)
            
        Returns:
            JammingSignal with false Doppler return
        """
        # Calculate Doppler frequencies
        radar_freq_hz = radar_frequency_mhz * 1e6
        
        true_doppler_hz = (2 * true_velocity_ms / self.c) * radar_freq_hz
        false_doppler_hz = (2 * false_velocity_ms / self.c) * radar_freq_hz
        
        # Doppler shift = frequency difference
        doppler_shift_hz = false_doppler_hz - true_doppler_hz
        
        # Generate base pulse
        num_samples = max(10, int((pulse_width_us * 1e-6) * self.sample_rate_hz))
        
        # Rectangular pulse
        try:
            window = windows.tukey(num_samples, alpha=0.2)
        except Exception as e:
            print(f"⚠️ [EA] Tukey window failed in Doppler shift, falling back to Hamming: {str(e)}")
            window = windows.hamming(num_samples)
        pulse = window * np.exp(1j * 2 * np.pi * np.random.rand())
        
        # Apply Doppler shift (frequency modulation)
        t = np.arange(num_samples) / self.sample_rate_hz
        doppler_modulation = np.exp(1j * 2 * np.pi * doppler_shift_hz * t)
        pulse_shifted = pulse * doppler_modulation
        
        # Scale for deception gain
        deception_factor = 10 ** (deception_gain_db / 20)
        pulse_shifted = pulse_shifted * deception_factor
        
        return JammingSignal(
            iq_samples=pulse_shifted,
            power_dbm=radar_power_dbm - 30,  # Normalized
            bandwidth_mhz=1.0 / (pulse_width_us * 1e-6) / 1e6,
            technique="vgpo_jamming",
            parameters={
                "true_velocity_ms": true_velocity_ms,
                "false_velocity_ms": false_velocity_ms,
                "true_doppler_hz": true_doppler_hz,
                "false_doppler_hz": false_doppler_hz,
                "doppler_shift_hz": doppler_shift_hz,
                "deception_gain_db": deception_gain_db
            }
        )
    
    def calculate_velocity_gate_error(
        self,
        true_velocity_ms: float,
        false_velocity_ms: float,
        deception_gain_db: float,
        radar_frequency_mhz: float,
        radar_velocity_resolution_ms: float
    ) -> TrackingDegradation:
        """
        Calculate how VGPO affects radar velocity tracking.
        
        Args:
            true_velocity_ms: True target velocity
            false_velocity_ms: False target velocity
            deception_gain_db: Deception gain
            radar_frequency_mhz: Radar frequency
            radar_velocity_resolution_ms: Radar velocity resolution (m/s)
            
        Returns:
            TrackingDegradation with velocity errors
        """
        # Velocity error due to false Doppler
        velocity_error_ms = false_velocity_ms - true_velocity_ms
        
        # Determine tracking state
        if abs(velocity_error_ms) > 2 * radar_velocity_resolution_ms:
            tracking_state = "lost"
            gate_slip_prob = 1.0
        elif abs(velocity_error_ms) > radar_velocity_resolution_ms:
            tracking_state = "slipping"
            gate_slip_prob = abs(velocity_error_ms) / (2 * radar_velocity_resolution_ms)
        else:
            tracking_state = "locked"
            gate_slip_prob = 0.1 * abs(velocity_error_ms) / radar_velocity_resolution_ms
        
        # SNR degradation (from deception gain pulling gate off true target)
        snr_loss = deception_gain_db + 6  # 6 dB additional loss from mismatch
        
        return TrackingDegradation(
            range_error_m=0.0,
            velocity_error_ms=velocity_error_ms,
            snr_loss_db=snr_loss,
            tracking_state=tracking_state,
            gate_slip_probability=gate_slip_prob,
            re_acquisition_time_ms=100.0 if tracking_state == "lost" else 0.0
        )


# ============================================================================
# DIGITAL RF MEMORY (DRFM) - Replay Attack
# ============================================================================

class DRFMAttack:
    """
    DRFM (Digital RF Memory): Record and replay radar signals with modification.
    
    Mechanism:
    1. Intercept radar pulse
    2. Store in digital memory
    3. Replay with:
       - Time delay (range deception)
       - Frequency shift (velocity deception)
       - Amplitude adjustment
       - Repetition (multiple returns per pulse)
    
    Advantages:
    - No need for coherent receiver
    - Can modify signal characteristics
    - Creates multiple targets from one signal
    - Very effective against pulse radars
    """
    
    def __init__(self, sample_rate_mhz: float = 1000.0):
        """
        Initialize DRFM attack.
        
        Args:
            sample_rate_mhz: Sample rate in MHz
        """
        self.sample_rate_mhz = sample_rate_mhz
        self.sample_rate_hz = sample_rate_mhz * 1e6
        self.c = 3e8
    
    def record_radar_pulse(
        self,
        radar_signal: np.ndarray,
        pulse_width_us: float
    ) -> np.ndarray:
        """
        Record radar pulse into digital memory.
        
        Args:
            radar_signal: Complex IQ radar signal
            pulse_width_us: Pulse width in microseconds
            
        Returns:
            Recorded pulse samples
        """
        num_samples = int((pulse_width_us * 1e-6) * self.sample_rate_hz)
        
        # Store as complex float (reduced precision OK for replay)
        recorded = radar_signal[:num_samples].astype(np.complex64)
        
        return recorded
    
    def replay_with_range_shift(
        self,
        recorded_pulse: np.ndarray,
        range_shift_m: float,
        radar_frequency_mhz: float,
        amplitude_scale: float = 1.0
    ) -> JammingSignal:
        """
        Replay recorded pulse with range deception.
        
        Range deception implemented via time delay:
        delay = 2 * range_shift / c
        
        Args:
            recorded_pulse: Recorded pulse from record_radar_pulse()
            range_shift_m: Range offset in meters
            radar_frequency_mhz: Radar frequency for bandwidth calc
            amplitude_scale: Output amplitude scaling (1.0 = original power)
            
        Returns:
            JammingSignal with range-shifted replay
        """
        # Calculate time delay for range shift
        time_delay_us = (2 * range_shift_m / self.c) * 1e6
        time_delay_samples = int((time_delay_us * 1e-6) * self.sample_rate_hz)
        
        # Insert zeros for delay (time-shift the pulse)
        if time_delay_samples > 0:
            delayed_pulse = np.concatenate([
                np.zeros(time_delay_samples, dtype=np.complex64),
                recorded_pulse
            ])
        elif time_delay_samples < 0:
            delayed_pulse = recorded_pulse[-time_delay_samples:]
        else:
            delayed_pulse = recorded_pulse
        
        # Scale amplitude
        delayed_pulse = delayed_pulse * amplitude_scale
        
        pulse_width_us = len(recorded_pulse) / self.sample_rate_hz * 1e6
        
        return JammingSignal(
            iq_samples=delayed_pulse,
            power_dbm=-30 + 20*np.log10(amplitude_scale + 1e-10),
            bandwidth_mhz=1.0 / (pulse_width_us * 1e-6) / 1e6,
            technique="drfm_range_shift",
            parameters={
                "range_shift_m": range_shift_m,
                "time_delay_us": time_delay_us,
                "amplitude_scale": amplitude_scale
            }
        )
    
    def replay_with_doppler_shift(
        self,
        recorded_pulse: np.ndarray,
        velocity_shift_ms: float,
        radar_frequency_mhz: float,
        amplitude_scale: float = 1.0
    ) -> JammingSignal:
        """
        Replay recorded pulse with velocity deception.
        
        Velocity deception implemented via Doppler shift:
        freq_shift = (2 * velocity_shift / c) * radar_frequency
        
        Args:
            recorded_pulse: Recorded pulse
            velocity_shift_ms: Velocity offset in m/s
            radar_frequency_mhz: Radar frequency
            amplitude_scale: Output amplitude scaling
            
        Returns:
            JammingSignal with velocity-shifted replay
        """
        # Calculate Doppler shift frequency
        radar_freq_hz = radar_frequency_mhz * 1e6
        doppler_shift_hz = (2 * velocity_shift_ms / self.c) * radar_freq_hz
        
        # Apply frequency shift (multiply by complex exponential)
        t = np.arange(len(recorded_pulse)) / self.sample_rate_hz
        frequency_shift = np.exp(1j * 2 * np.pi * doppler_shift_hz * t)
        shifted_pulse = recorded_pulse * frequency_shift
        
        # Scale amplitude
        shifted_pulse = shifted_pulse * amplitude_scale
        
        pulse_width_us = len(recorded_pulse) / self.sample_rate_hz * 1e6
        
        return JammingSignal(
            iq_samples=shifted_pulse,
            power_dbm=-30 + 20*np.log10(amplitude_scale + 1e-10),
            bandwidth_mhz=1.0 / (pulse_width_us * 1e-6) / 1e6,
            technique="drfm_doppler_shift",
            parameters={
                "velocity_shift_ms": velocity_shift_ms,
                "doppler_shift_hz": doppler_shift_hz,
                "amplitude_scale": amplitude_scale
            }
        )
    
    def replay_with_combined_shift(
        self,
        recorded_pulse: np.ndarray,
        range_shift_m: float,
        velocity_shift_ms: float,
        radar_frequency_mhz: float,
        amplitude_scale: float = 1.0
    ) -> JammingSignal:
        """
        Replay with both range and velocity deception.
        
        Args:
            recorded_pulse: Recorded pulse
            range_shift_m: Range offset (meters)
            velocity_shift_ms: Velocity offset (m/s)
            radar_frequency_mhz: Radar frequency
            amplitude_scale: Output amplitude scaling
            
        Returns:
            JammingSignal with combined shift
        """
        # Apply range shift (time delay)
        time_delay_us = (2 * range_shift_m / self.c) * 1e6
        time_delay_samples = int((time_delay_us * 1e-6) * self.sample_rate_hz)
        
        if time_delay_samples > 0:
            shifted_pulse = np.concatenate([
                np.zeros(time_delay_samples, dtype=np.complex64),
                recorded_pulse
            ])
        else:
            shifted_pulse = recorded_pulse
        
        # Apply Doppler shift (frequency shift)
        radar_freq_hz = radar_frequency_mhz * 1e6
        doppler_shift_hz = (2 * velocity_shift_ms / self.c) * radar_freq_hz
        
        t = np.arange(len(shifted_pulse)) / self.sample_rate_hz
        frequency_shift = np.exp(1j * 2 * np.pi * doppler_shift_hz * t)
        shifted_pulse = shifted_pulse * frequency_shift
        
        # Scale amplitude
        shifted_pulse = shifted_pulse * amplitude_scale
        
        pulse_width_us = len(recorded_pulse) / self.sample_rate_hz * 1e6
        
        return JammingSignal(
            iq_samples=shifted_pulse,
            power_dbm=-30 + 20*np.log10(amplitude_scale + 1e-10),
            bandwidth_mhz=1.0 / (pulse_width_us * 1e-6) / 1e6,
            technique="drfm_combined_shift",
            parameters={
                "range_shift_m": range_shift_m,
                "velocity_shift_ms": velocity_shift_ms,
                "time_delay_us": time_delay_us,
                "doppler_shift_hz": doppler_shift_hz,
                "amplitude_scale": amplitude_scale
            }
        )
    
    def generate_multiple_replays(
        self,
        recorded_pulse: np.ndarray,
        num_replays: int,
        range_spread_m: float,
        velocity_spread_ms: float,
        radar_frequency_mhz: float,
        average_amplitude: float = 0.7
    ) -> List[JammingSignal]:
        """
        Generate multiple replay returns with random offsets (swarm).
        
        Args:
            recorded_pulse: Recorded pulse
            num_replays: Number of replays to generate
            range_spread_m: Range spread (±meters)
            velocity_spread_ms: Velocity spread (±m/s)
            radar_frequency_mhz: Radar frequency
            average_amplitude: Average amplitude (0.0-1.0)
            
        Returns:
            List of JammingSignals
        """
        replays = []
        
        for _ in range(num_replays):
            # Random range and velocity offsets
            range_offset = np.random.uniform(-range_spread_m, range_spread_m)
            velocity_offset = np.random.uniform(-velocity_spread_ms, velocity_spread_ms)
            
            # Amplitude with some variation (±30%)
            amplitude = average_amplitude * np.random.uniform(0.7, 1.3)
            
            replay = self.replay_with_combined_shift(
                recorded_pulse=recorded_pulse,
                range_shift_m=range_offset,
                velocity_shift_ms=velocity_offset,
                radar_frequency_mhz=radar_frequency_mhz,
                amplitude_scale=amplitude
            )
            replays.append(replay)
        
        return replays


# ============================================================================
# INTEGRATED ATTACK MANAGER
# ============================================================================

class ElectronicAttackManager:
    """
    Unified interface for launching electronic attacks.
    Coordinates multiple jamming techniques.
    """
    
    def __init__(self, sample_rate_mhz: float = 1000.0):
        """
        Initialize attack manager.
        
        Args:
            sample_rate_mhz: Sample rate in MHz
        """
        self.sample_rate_mhz = sample_rate_mhz
        
        self.noise_jammer = NoiseJammingAttack(sample_rate_mhz)
        self.deceptive_jammer = DeceptiveJammingAttack(sample_rate_mhz)
        self.rgpo_attacker = RGPOAttack(sample_rate_mhz)
        self.vgpo_attacker = VGPOAttack(sample_rate_mhz)
        self.drfm_attacker = DRFMAttack(sample_rate_mhz)
    
    def launch_composite_attack(
        self,
        attack_types: List[str],
        target_state: RadarTargetState,
        radar_power_dbm: float,
        radar_frequency_mhz: float,
        radar_pulse_width_us: float,
        **kwargs
    ) -> Dict[str, any]:
        """
        Launch multiple simultaneous attacks.
        
        Args:
            attack_types: List of attack types ('noise', 'deception', 'rgpo', 'vgpo', 'drfm')
            target_state: Current target tracking state
            radar_power_dbm: Radar transmit power
            radar_frequency_mhz: Radar frequency
            radar_pulse_width_us: Radar pulse width
            **kwargs: Attack-specific parameters
            
        Returns:
            Dict with results from each attack
        """
        # Emit heartbeat
        heartbeat.emit("ElectronicAttack", "JAMMING", {"techniques": attack_types})
        
        results = {
            "attacks": [],
            "combined_effect": None
        }
        
        total_snr_loss_db = 0
        total_range_error_m = 0
        total_velocity_error_ms = 0
        
        for attack_type in attack_types:
            if attack_type.lower() == "noise":
                jam = self.noise_jammer.generate_noise_jam(
                    bandwidth_mhz=kwargs.get("jam_bandwidth_mhz", 100),
                    duration_us=kwargs.get("duration_us", 10),
                    power_dbm=kwargs.get("jam_power_dbm", 0)
                )
                results["attacks"].append({
                    "type": "noise_jamming",
                    "jamming_signal": jam
                })
                
                snr_loss = self.noise_jammer.calculate_snr_degradation(
                    jam_power_dbm=jam.power_dbm,
                    signal_power_dbm=radar_power_dbm - 30,
                    radar_bandwidth_mhz=1/radar_pulse_width_us,
                    jam_bandwidth_mhz=jam.bandwidth_mhz
                )
                total_snr_loss_db += snr_loss
            
            elif attack_type.lower() == "deception":
                jam = self.deceptive_jammer.generate_false_target(
                    true_range_m=target_state.range_m,
                    deceptive_range_m=target_state.range_m + kwargs.get("decoy_offset_m", 50),
                    radar_pulse_width_us=radar_pulse_width_us,
                    radar_power_dbm=radar_power_dbm,
                    deception_gain_db=kwargs.get("deception_gain_db", 3.0)
                )
                results["attacks"].append({
                    "type": "deceptive_jamming",
                    "jamming_signal": jam
                })
                total_snr_loss_db += 2  # Confusion loss
            
            elif attack_type.lower() == "rgpo":
                sequence = self.rgpo_attacker.generate_rgpo_sequence(
                    true_range_m=target_state.range_m,
                    target_state=target_state,
                    duration_ms=kwargs.get("duration_ms", 500),
                    pulloff_rate_ms=kwargs.get("pulloff_rate_ms", 100)
                )
                success = self.rgpo_attacker.calculate_pulloff_success(sequence, target_state)
                results["attacks"].append({
                    "type": "rgpo",
                    "sequence": sequence,
                    "success": success
                })
                if success["success"]:
                    total_range_error_m += success["final_gate_error_m"]
            
            elif attack_type.lower() == "vgpo":
                degrad = self.vgpo_attacker.calculate_velocity_gate_error(
                    true_velocity_ms=target_state.velocity_ms,
                    false_velocity_ms=target_state.velocity_ms + kwargs.get("velocity_offset_ms", 50),
                    deception_gain_db=kwargs.get("deception_gain_db", 3.0),
                    radar_frequency_mhz=radar_frequency_mhz,
                    radar_velocity_resolution_ms=kwargs.get("velocity_resolution_ms", 5)
                )
                results["attacks"].append({
                    "type": "vgpo",
                    "degradation": degrad
                })
                total_velocity_error_ms += abs(degrad.velocity_error_ms)
                total_snr_loss_db += degrad.snr_loss_db
            
            elif attack_type.lower() == "drfm":
                # Would need actual radar signal for replay
                results["attacks"].append({
                    "type": "drfm",
                    "note": "DRFM requires recorded radar pulse"
                })
        
        # Calculate combined effect
        results["combined_effect"] = {
            "total_snr_loss_db": total_snr_loss_db,
            "total_range_error_m": total_range_error_m,
            "total_velocity_error_ms": total_velocity_error_ms,
            "num_attacks": len(attack_types),
            "attack_effectiveness": min(1.0, total_snr_loss_db / 10.0)
        }
        
        return results
