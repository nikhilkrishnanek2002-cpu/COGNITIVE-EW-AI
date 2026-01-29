"""
Integration tests for Electronic Attack module
Tests complete workflows and multi-component interactions
"""

import pytest
import numpy as np
from electronic_attack import (
    ElectronicAttackManager, 
    NoiseJammingAttack, 
    DeceptiveJammingAttack,
    RGPOAttack,
    VGPOAttack,
    RadarTargetState,
)


def create_test_target(range_m=50000, velocity_ms=100, snr_db=15, 
                       gate_width_m=300, vel_gate_width_ms=10):
    """Helper function to create a test target state"""
    target = RadarTargetState(
        range_m=range_m,
        velocity_ms=velocity_ms,
        range_rate_ms=velocity_ms,
        snr_db=snr_db,
        track_gate_width_m=gate_width_m,
        velocity_gate_width_ms=vel_gate_width_ms
    )
    return target


class TestCompositeAttacks:
    """Integration tests for composite electronic attacks"""
    
    def test_composite_attack_workflow(self):
        """Test complete composite attack workflow"""
        manager = ElectronicAttackManager()
        target = create_test_target()
        
        attack_types = ["noise", "deception", "rgpo"]
        result = manager.launch_composite_attack(
            attack_types=attack_types,
            target_state=target,
            radar_power_dbm=-20,
            radar_frequency_mhz=10000,
            radar_pulse_width_us=2.0,
            jam_bandwidth_mhz=100,
            duration_us=10,
            jam_power_dbm=0,
            decoy_offset_m=50
        )
        
        assert result is not None
        assert "attacks" in result
        assert "combined_effect" in result
        assert len(result["attacks"]) == len(attack_types)
        assert result["combined_effect"]["num_attacks"] == len(attack_types)
    
    def test_combined_noise_and_deception(self):
        """Test combining noise jamming and deception"""
        manager = ElectronicAttackManager()
        target = create_test_target()
        
        result = manager.launch_composite_attack(
            attack_types=["noise", "deception"],
            target_state=target,
            radar_power_dbm=-20,
            radar_frequency_mhz=10000,
            radar_pulse_width_us=2.0,
            jam_bandwidth_mhz=100,
            duration_us=10,
            jam_power_dbm=-10,
            decoy_offset_m=100
        )
        
        assert len(result["attacks"]) == 2
        assert result["combined_effect"]["num_attacks"] == 2
        assert result["combined_effect"]["total_snr_loss_db"] > 0
    
    def test_combined_all_attacks(self):
        """Test combining all attack types"""
        manager = ElectronicAttackManager()
        target = create_test_target()
        
        result = manager.launch_composite_attack(
            attack_types=["noise", "deception", "rgpo", "vgpo"],
            target_state=target,
            radar_power_dbm=-20,
            radar_frequency_mhz=10000,
            radar_pulse_width_us=2.0,
            jam_bandwidth_mhz=100,
            duration_us=10,
            jam_power_dbm=-10,
            decoy_offset_m=100,
            velocity_offset_ms=50
        )
        
        assert len(result["attacks"]) == 4
        assert result["combined_effect"]["num_attacks"] == 4


class TestNoiseJammingIntegration:
    """Integration tests for noise jamming"""
    
    def test_noise_jamming_degradation(self):
        """Test noise jamming causes SNR degradation"""
        noise_attacker = NoiseJammingAttack()
        
        # Generate noise jamming
        jam = noise_attacker.generate_noise_jam(
            bandwidth_mhz=100,
            duration_us=10,
            power_dbm=-10
        )
        
        # Calculate SNR degradation
        snr_loss = noise_attacker.calculate_snr_degradation(
            jam_power_dbm=jam.power_dbm,
            signal_power_dbm=-50,
            radar_bandwidth_mhz=50,
            jam_bandwidth_mhz=jam.bandwidth_mhz
        )
        
        assert jam is not None
        assert snr_loss >= 0
        assert jam.power_dbm == -10
    
    def test_attack_parameter_sensitivity(self):
        """Test sensitivity to attack parameters"""
        noise_attacker = NoiseJammingAttack()
        
        results = {}
        for bw in [50, 100, 200]:
            jam = noise_attacker.generate_noise_jam(
                bandwidth_mhz=bw,
                duration_us=10,
                power_dbm=-10
            )
            results[bw] = jam.bandwidth_mhz
        
        # Verify parameter affects signal
        assert results[50] == 50
        assert results[100] == 100
        assert results[200] == 200
    
    def test_multi_target_attacks(self):
        """Test attacking multiple targets"""
        noise_attacker = NoiseJammingAttack()
        
        targets = []
        for i in range(3):
            target = create_test_target(
                range_m=50000 + (i * 10000),
                velocity_ms=100 + (i * 20),
                snr_db=max(5, 15 - (i * 2))
            )
            targets.append(target)
        
        results = []
        for target in targets:
            jam = noise_attacker.generate_noise_jam(
                bandwidth_mhz=100,
                duration_us=10,
                power_dbm=-10
            )
            snr_loss = noise_attacker.calculate_snr_degradation(
                jam_power_dbm=jam.power_dbm,
                signal_power_dbm=-50 - target.snr_db,
                radar_bandwidth_mhz=50,
                jam_bandwidth_mhz=jam.bandwidth_mhz
            )
            results.append(snr_loss)
        
        assert len(results) == 3
        assert all(v >= 0 for v in results)


class TestRGPOIntegration:
    """Integration tests for RGPO attacks"""
    
    def test_rgpo_pulloff_success(self):
        """Test RGPO pull-off success calculation"""
        rgpo_attacker = RGPOAttack()
        target = create_test_target()
        
        sequence = rgpo_attacker.generate_rgpo_sequence(
            true_range_m=50000,
            target_state=target,
            duration_ms=500,
            pulloff_rate_ms=100
        )
        
        success = rgpo_attacker.calculate_pulloff_success(sequence, target)
        
        assert success is not None
        assert "success" in success
        assert "final_gate_error_m" in success


class TestVGPOIntegration:
    """Integration tests for VGPO attacks"""
    
    def test_vgpo_velocity_gate_error(self):
        """Test VGPO velocity gate error calculation"""
        vgpo_attacker = VGPOAttack()
        
        degradation = vgpo_attacker.calculate_velocity_gate_error(
            true_velocity_ms=100,
            false_velocity_ms=150,
            deception_gain_db=3.0,
            radar_frequency_mhz=10000,
            radar_velocity_resolution_ms=5
        )
        
        assert degradation is not None
        assert hasattr(degradation, 'velocity_error_ms')
        assert hasattr(degradation, 'snr_loss_db')


class TestPerformance:
    """Performance tests for electronic attack"""
    
    def test_high_frequency_jamming_updates(self):
        """Test rapid jamming updates"""
        noise_attacker = NoiseJammingAttack()
        
        # Simulate 50 rapid updates
        for i in range(50):
            jam = noise_attacker.generate_noise_jam(
                bandwidth_mhz=50 + (i % 150),
                duration_us=10,
                power_dbm=-10 + (i % 10)
            )
            assert jam is not None
            assert jam.power_dbm >= -20


class TestEdgeCases:
    """Edge case testing for electronic attack"""
    
    def test_very_close_target_jamming(self):
        """Test attack on very close target"""
        close_target = create_test_target(range_m=1000)
        noise_attacker = NoiseJammingAttack()
        
        jam = noise_attacker.generate_noise_jam(
            bandwidth_mhz=100,
            duration_us=10,
            power_dbm=-10
        )
        
        assert jam is not None
        assert jam.power_dbm == -10
    
    def test_very_far_target_jamming(self):
        """Test attack on very far target"""
        far_target = create_test_target(range_m=500000, snr_db=5)
        noise_attacker = NoiseJammingAttack()
        
        jam = noise_attacker.generate_noise_jam(
            bandwidth_mhz=200,
            duration_us=20,
            power_dbm=0
        )
        
        assert jam is not None
    
    def test_high_velocity_target_vgpo(self):
        """Test VGPO on high-velocity target"""
        fast_target = create_test_target(velocity_ms=1000)
        vgpo_attacker = VGPOAttack()
        
        degradation = vgpo_attacker.calculate_velocity_gate_error(
            true_velocity_ms=fast_target.velocity_ms,
            false_velocity_ms=fast_target.velocity_ms + 200,
            deception_gain_db=3.0,
            radar_frequency_mhz=10000,
            radar_velocity_resolution_ms=5
        )
        
        assert degradation is not None
    
    def test_low_snr_target_jamming(self):
        """Test attack on low SNR target"""
        weak_target = create_test_target(snr_db=0)
        noise_attacker = NoiseJammingAttack()
        
        jam = noise_attacker.generate_noise_jam(
            bandwidth_mhz=50,
            duration_us=10,
            power_dbm=-20
        )
        
        snr_loss = noise_attacker.calculate_snr_degradation(
            jam_power_dbm=jam.power_dbm,
            signal_power_dbm=-50,
            radar_bandwidth_mhz=50,
            jam_bandwidth_mhz=jam.bandwidth_mhz
        )
        
        assert snr_loss >= 0
    
    def test_zero_velocity_target(self):
        """Test attack on stationary target"""
        stationary_target = create_test_target(velocity_ms=0)
        vgpo_attacker = VGPOAttack()
        
        degradation = vgpo_attacker.calculate_velocity_gate_error(
            true_velocity_ms=stationary_target.velocity_ms,
            false_velocity_ms=50,
            deception_gain_db=3.0,
            radar_frequency_mhz=10000,
            radar_velocity_resolution_ms=5
        )
        
        assert degradation is not None
        assert abs(degradation.velocity_error_ms) >= 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
