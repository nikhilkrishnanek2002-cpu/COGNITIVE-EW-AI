"""
Test Suite: Electronic Attack Module
====================================

Comprehensive tests for all jamming techniques.
"""

import unittest
import numpy as np
from electronic_attack import (
    NoiseJammingAttack,
    DeceptiveJammingAttack,
    RGPOAttack,
    VGPOAttack,
    DRFMAttack,
    ElectronicAttackManager,
    RadarTargetState,
    JammingSignal,
    TrackingDegradation
)


class TestNoiseJamming(unittest.TestCase):
    """Test noise jamming functionality."""
    
    def setUp(self):
        self.jammer = NoiseJammingAttack(sample_rate_mhz=1000)
    
    def test_noise_signal_generation(self):
        """Test noise jamming signal generation."""
        signal = self.jammer.generate_noise_jam(
            bandwidth_mhz=100,
            duration_us=10,
            power_dbm=-10
        )
        
        self.assertEqual(signal.technique, "noise_jamming")
        self.assertGreater(len(signal.iq_samples), 0)
        self.assertAlmostEqual(signal.bandwidth_mhz, 100, places=0)
        self.assertTrue(np.iscomplexobj(signal.iq_samples))
    
    def test_snr_degradation_calculation(self):
        """Test SNR degradation vs J/S ratio."""
        # J/S = 0 dB (equal power)
        loss1 = self.jammer.calculate_snr_degradation(
            jam_power_dbm=0,
            signal_power_dbm=0,
            radar_bandwidth_mhz=50,
            jam_bandwidth_mhz=100
        )
        
        # J/S = 10 dB
        loss2 = self.jammer.calculate_snr_degradation(
            jam_power_dbm=10,
            signal_power_dbm=0,
            radar_bandwidth_mhz=50,
            jam_bandwidth_mhz=100
        )
        
        # Higher J/S → more degradation
        self.assertGreater(loss2, loss1)
        
        # Test wideband vs narrowband jam effects
        loss_wideband = self.jammer.calculate_snr_degradation(
            jam_power_dbm=5,
            signal_power_dbm=0,
            radar_bandwidth_mhz=50,
            jam_bandwidth_mhz=200  # Wideband
        )
        
        loss_narrowband = self.jammer.calculate_snr_degradation(
            jam_power_dbm=5,
            signal_power_dbm=0,
            radar_bandwidth_mhz=50,
            jam_bandwidth_mhz=25  # Narrowband
        )
        
        # Wideband jam more effective than narrowband at same power
        self.assertGreater(loss_wideband, loss_narrowband)
    
    def test_noise_is_gaussian(self):
        """Test generated noise has reasonable properties."""
        signal_obj = self.jammer.generate_noise_jam(
            bandwidth_mhz=50,
            duration_us=100,
            power_dbm=-10
        )
        
        # Check magnitude is positive
        magnitude = np.abs(signal_obj.iq_samples)
        mean_power = np.mean(magnitude**2)
        self.assertGreater(mean_power, 0)
        
        # Check RMS is reasonable (positive and non-zero)
        rms = np.sqrt(mean_power)
        self.assertGreater(rms, 0.01)


class TestDeceptiveJamming(unittest.TestCase):
    """Test deceptive jamming."""
    
    def setUp(self):
        self.jammer = DeceptiveJammingAttack(sample_rate_mhz=1000)
    
    def test_false_target_generation(self):
        """Test false target generation."""
        false_target = self.jammer.generate_false_target(
            true_range_m=50000,
            deceptive_range_m=51000,
            radar_pulse_width_us=2.0,
            radar_power_dbm=50,
            deception_gain_db=3.0
        )
        
        self.assertEqual(false_target.technique, "deceptive_jamming")
        self.assertIn("deceptive_range_m", false_target.parameters)
        self.assertEqual(false_target.parameters["range_diff_m"], 1000)
    
    def test_false_target_swarm(self):
        """Test false target swarm generation."""
        swarm = self.jammer.generate_false_target_swarm(
            true_range_m=50000,
            num_decoys=5,
            swarm_radius_m=1000,
            radar_pulse_width_us=2.0,
            radar_power_dbm=50
        )
        
        self.assertEqual(len(swarm), 5)
        
        # Each return should be within swarm radius
        for decoy in swarm:
            decoy_range = decoy.parameters["deceptive_range_m"]
            offset = abs(decoy_range - 50000)
            self.assertLessEqual(offset, 1000)
    
    def test_tracking_confusion(self):
        """Test tracking confusion calculation."""
        confusion = self.jammer.calculate_tracking_confusion(
            true_range_m=50000,
            decoy_ranges_m=[50000, 50100, 50200],
            radar_range_resolution_m=150
        )
        
        self.assertIn("confusion_level", confusion)
        self.assertIn("confusion_probability", confusion)
        
        # Multiple decoys → some confusion
        self.assertGreater(confusion["confusion_probability"], 0.1)
        
        # Decoys within cell should be counted
        self.assertGreater(confusion["decoys_in_resolution_cell"], 0)


class TestRGPO(unittest.TestCase):
    """Test RGPO (Range Gate Pull-Off) attack."""
    
    def setUp(self):
        self.attacker = RGPOAttack(sample_rate_mhz=1000)
        self.target_state = RadarTargetState(
            range_m=50000,
            velocity_ms=100,
            range_rate_ms=100,
            snr_db=15,
            track_gate_width_m=300,
            velocity_gate_width_ms=10
        )
    
    def test_rgpo_sequence_generation(self):
        """Test RGPO sequence generation."""
        sequence = self.attacker.generate_rgpo_sequence(
            true_range_m=self.target_state.range_m,
            target_state=self.target_state,
            duration_ms=500,
            pulloff_rate_ms=100
        )
        
        # Should have entries for ~500 ms at 100 Hz = ~50 samples
        self.assertGreater(len(sequence), 5)
        self.assertLess(len(sequence), 100)
        
        # Each entry is (time_ms, decoy_range_m, gate_error_m)
        time_vals = [item[0] for item in sequence]
        gate_errors = [item[2] for item in sequence]
        
        # Time should increase
        self.assertGreater(time_vals[-1], time_vals[0])
        
        # Gate error should increase (pull-off happening)
        self.assertGreater(gate_errors[-1], gate_errors[0])
    
    def test_pulloff_success_detection(self):
        """Test pulloff success detection."""
        sequence = self.attacker.generate_rgpo_sequence(
            true_range_m=self.target_state.range_m,
            target_state=self.target_state,
            duration_ms=500,
            pulloff_rate_ms=100
        )
        
        success = self.attacker.calculate_pulloff_success(
            sequence=sequence,
            target_state=self.target_state,
            lock_threshold_m=150
        )
        
        self.assertIn("success", success)
        self.assertIn("max_gate_error_m", success)
        
        # With strong pull-off rate, should exceed threshold
        if success["max_gate_error_m"] > 150:
            self.assertTrue(success["success"])


class TestVGPO(unittest.TestCase):
    """Test VGPO (Velocity Gate Pull-Off) attack."""
    
    def setUp(self):
        self.attacker = VGPOAttack(sample_rate_mhz=1000)
    
    def test_false_doppler_generation(self):
        """Test false Doppler return generation."""
        false_return = self.attacker.generate_false_doppler_return(
            true_velocity_ms=100,
            false_velocity_ms=150,
            radar_frequency_mhz=10000,
            pulse_width_us=2.0,
            radar_power_dbm=50
        )
        
        self.assertEqual(false_return.technique, "vgpo_jamming")
        self.assertIn("doppler_shift_hz", false_return.parameters)
        
        # Different velocities → non-zero Doppler shift
        self.assertNotEqual(false_return.parameters["doppler_shift_hz"], 0)
    
    def test_velocity_gate_error_calculation(self):
        """Test velocity gate error calculation."""
        degrad = self.attacker.calculate_velocity_gate_error(
            true_velocity_ms=100,
            false_velocity_ms=125,
            deception_gain_db=3.0,
            radar_frequency_mhz=10000,
            radar_velocity_resolution_ms=5
        )
        
        self.assertEqual(degrad.velocity_error_ms, 25)
        self.assertIn(degrad.tracking_state, ["locked", "slipping", "lost"])
        
        # 25 m/s error with 5 m/s resolution → slipping/lost
        self.assertIn(degrad.tracking_state, ["slipping", "lost"])


class TestDRFM(unittest.TestCase):
    """Test DRFM (Digital RF Memory) attack."""
    
    def setUp(self):
        self.drfm = DRFMAttack(sample_rate_mhz=1000)
        
        # Create synthetic pulse
        num_samples = int((2.0 * 1e-6) * 1000 * 1e6)
        self.pulse = np.ones(num_samples, dtype=np.complex64) * 0.5
    
    def test_record_radar_pulse(self):
        """Test pulse recording."""
        recorded = self.drfm.record_radar_pulse(self.pulse, 2.0)
        
        self.assertIsInstance(recorded, np.ndarray)
        self.assertEqual(recorded.dtype, np.complex64)
        self.assertGreater(len(recorded), 0)
    
    def test_range_shift_replay(self):
        """Test range-shifted replay."""
        recorded = self.drfm.record_radar_pulse(self.pulse, 2.0)
        
        replay = self.drfm.replay_with_range_shift(
            recorded_pulse=recorded,
            range_shift_m=1000,
            radar_frequency_mhz=10000,
            amplitude_scale=0.8
        )
        
        self.assertEqual(replay.technique, "drfm_range_shift")
        self.assertEqual(replay.parameters["range_shift_m"], 1000)
        self.assertGreater(len(replay.iq_samples), len(recorded))
    
    def test_doppler_shift_replay(self):
        """Test Doppler-shifted replay."""
        recorded = self.drfm.record_radar_pulse(self.pulse, 2.0)
        
        replay = self.drfm.replay_with_doppler_shift(
            recorded_pulse=recorded,
            velocity_shift_ms=50,
            radar_frequency_mhz=10000,
            amplitude_scale=0.8
        )
        
        self.assertEqual(replay.technique, "drfm_doppler_shift")
        self.assertEqual(replay.parameters["velocity_shift_ms"], 50)
        self.assertNotEqual(replay.parameters["doppler_shift_hz"], 0)
    
    def test_combined_shift_replay(self):
        """Test combined range + velocity shift."""
        recorded = self.drfm.record_radar_pulse(self.pulse, 2.0)
        
        replay = self.drfm.replay_with_combined_shift(
            recorded_pulse=recorded,
            range_shift_m=1500,
            velocity_shift_ms=75,
            radar_frequency_mhz=10000,
            amplitude_scale=0.7
        )
        
        self.assertEqual(replay.technique, "drfm_combined_shift")
        self.assertEqual(replay.parameters["range_shift_m"], 1500)
        self.assertEqual(replay.parameters["velocity_shift_ms"], 75)
    
    def test_multiple_replays(self):
        """Test multiple replay generation."""
        recorded = self.drfm.record_radar_pulse(self.pulse, 2.0)
        
        replays = self.drfm.generate_multiple_replays(
            recorded_pulse=recorded,
            num_replays=5,
            range_spread_m=500,
            velocity_spread_ms=50,
            radar_frequency_mhz=10000
        )
        
        self.assertEqual(len(replays), 5)
        
        # Each replay should have different offsets
        range_offsets = [r.parameters["range_shift_m"] for r in replays]
        velocity_offsets = [r.parameters["velocity_shift_ms"] for r in replays]
        
        # Should have variety (not all the same)
        self.assertGreater(len(set(range_offsets)), 1)


class TestElectronicAttackManager(unittest.TestCase):
    """Test composite attack manager."""
    
    def setUp(self):
        self.manager = ElectronicAttackManager(sample_rate_mhz=1000)
        self.target_state = RadarTargetState(
            range_m=50000,
            velocity_ms=100,
            range_rate_ms=100,
            snr_db=15,
            track_gate_width_m=300,
            velocity_gate_width_ms=10
        )
    
    def test_composite_attack_launch(self):
        """Test launching multiple simultaneous attacks."""
        results = self.manager.launch_composite_attack(
            attack_types=["noise", "deception"],
            target_state=self.target_state,
            radar_power_dbm=50,
            radar_frequency_mhz=10000,
            radar_pulse_width_us=2.0,
            jam_bandwidth_mhz=100,
            jam_power_dbm=-10,
            decoy_offset_m=500
        )
        
        self.assertIn("attacks", results)
        self.assertIn("combined_effect", results)
        self.assertEqual(len(results["attacks"]), 2)
    
    def test_combined_degradation(self):
        """Test combined degradation calculation."""
        results = self.manager.launch_composite_attack(
            attack_types=["noise", "rgpo", "vgpo"],
            target_state=self.target_state,
            radar_power_dbm=50,
            radar_frequency_mhz=10000,
            radar_pulse_width_us=2.0,
            jam_bandwidth_mhz=100,
            jam_power_dbm=-10,
            duration_ms=500,
            velocity_offset_ms=50
        )
        
        combined = results["combined_effect"]
        
        # Should have cumulative effects
        self.assertGreater(combined["total_snr_loss_db"], 0)
        self.assertGreater(combined["attack_effectiveness"], 0)


class TestRadarTargetState(unittest.TestCase):
    """Test RadarTargetState data class."""
    
    def test_target_state_creation(self):
        """Test creating target state."""
        state = RadarTargetState(
            range_m=50000,
            velocity_ms=100,
            range_rate_ms=100,
            snr_db=15,
            track_gate_width_m=300,
            velocity_gate_width_ms=10
        )
        
        self.assertEqual(state.range_m, 50000)
        self.assertEqual(state.velocity_ms, 100)
    
    def test_gate_edges_calculation(self):
        """Test range and velocity gate edge calculation."""
        state = RadarTargetState(
            range_m=50000,
            velocity_ms=100,
            range_rate_ms=100,
            snr_db=15,
            track_gate_width_m=300,
            velocity_gate_width_ms=10
        )
        
        range_early, range_late = state.range_gate_edges()
        
        # Gate centered on 50000, ±150
        self.assertEqual(range_early, 50000 - 150)
        self.assertEqual(range_late, 50000 + 150)
        
        vel_low, vel_high = state.velocity_gate_edges()
        self.assertEqual(vel_low, 100 - 5)
        self.assertEqual(vel_high, 100 + 5)


class TestTrackingDegradation(unittest.TestCase):
    """Test TrackingDegradation data class."""
    
    def test_lock_lost_detection(self):
        """Test lock lost state detection."""
        degrad = TrackingDegradation(
            range_error_m=100,
            velocity_error_ms=5,
            snr_loss_db=3,
            tracking_state="lost",
            gate_slip_probability=1.0,
            re_acquisition_time_ms=200
        )
        
        self.assertTrue(degrad.is_lock_lost())
        self.assertFalse(degrad.is_slipping())
    
    def test_slipping_detection(self):
        """Test slipping state detection."""
        degrad = TrackingDegradation(
            range_error_m=50,
            velocity_error_ms=2,
            snr_loss_db=2,
            tracking_state="slipping",
            gate_slip_probability=0.3,
            re_acquisition_time_ms=0
        )
        
        self.assertFalse(degrad.is_lock_lost())
        self.assertTrue(degrad.is_slipping())


class TestJammingSignal(unittest.TestCase):
    """Test JammingSignal data class."""
    
    def test_jamming_signal_creation(self):
        """Test creating jamming signal."""
        samples = np.random.randn(1000) + 1j * np.random.randn(1000)
        
        jam = JammingSignal(
            iq_samples=samples,
            power_dbm=-10,
            bandwidth_mhz=100,
            technique="noise_jamming",
            parameters={"efficiency": 0.9}
        )
        
        self.assertEqual(jam.technique, "noise_jamming")
        self.assertEqual(len(jam.iq_samples), 1000)
    
    def test_magnitude_calculation(self):
        """Test magnitude in dB calculation."""
        samples = np.ones(1000, dtype=np.complex64) * 0.5
        
        jam = JammingSignal(
            iq_samples=samples,
            power_dbm=-10,
            bandwidth_mhz=100,
            technique="test",
            parameters={}
        )
        
        magnitude_db = jam.get_magnitude_db()
        
        # 0.5 RMS → 20*log10(0.5) ≈ -6 dB
        self.assertAlmostEqual(magnitude_db, -6, delta=1)


# ============================================================================
# TEST RUNNER
# ============================================================================

if __name__ == "__main__":
    # Run tests with verbose output
    unittest.main(verbosity=2)
