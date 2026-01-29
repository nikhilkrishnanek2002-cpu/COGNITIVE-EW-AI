"""
Example: Electronic Attack Demonstrations
==========================================

Shows how to use each electronic attack technique to degrade radar tracking.

Scenarios:
1. Noise Jamming: Degradation vs J/S ratio
2. Deceptive Jamming: Single false target
3. Deceptive Swarm: Multiple false targets
4. RGPO Attack: Range gate pull-off timeline
5. VGPO Attack: Velocity deception
6. DRFM Replay: Record and playback attack
"""

import numpy as np
import matplotlib.pyplot as plt
from electronic_attack import (
    NoiseJammingAttack,
    DeceptiveJammingAttack,
    RGPOAttack,
    VGPOAttack,
    DRFMAttack,
    ElectronicAttackManager,
    RadarTargetState,
    TrackingDegradation,
    JammingSignal
)


# ============================================================================
# SCENARIO 1: NOISE JAMMING EFFECTIVENESS
# ============================================================================

def scenario_noise_jamming():
    """
    Demonstrate noise jamming SNR degradation vs J/S ratio.
    
    Shows:
    - How jamming power affects SNR
    - Bandwidth spreading loss
    - Realistic degradation curves
    """
    print("\n" + "="*70)
    print("SCENARIO 1: NOISE JAMMING")
    print("="*70)
    
    jammer = NoiseJammingAttack(sample_rate_mhz=1000)
    
    # Radar parameters
    radar_signal_power_dbm = -40  # Received signal power
    radar_bandwidth_mhz = 50      # Radar bandwidth
    
    # Jamming sweep
    jam_powers = np.arange(-20, 20, 5)  # J/S ratio in dB
    jam_bandwidths = [50, 100, 200]     # Different jam bandwidths
    
    print(f"\nRadar Signal Power: {radar_signal_power_dbm} dBm")
    print(f"Radar Bandwidth: {radar_bandwidth_mhz} MHz")
    print(f"\nJamming Effectiveness (SNR Loss in dB):")
    print("-" * 70)
    
    results = {}
    
    for jam_bw in jam_bandwidths:
        snr_losses = []
        
        for jam_power_dbm in jam_powers:
            # Jamming power at receiver = signal power + J/S ratio
            jam_received_dbm = radar_signal_power_dbm + jam_power_dbm
            
            snr_loss = jammer.calculate_snr_degradation(
                jam_power_dbm=jam_received_dbm,
                signal_power_dbm=radar_signal_power_dbm,
                radar_bandwidth_mhz=radar_bandwidth_mhz,
                jam_bandwidth_mhz=jam_bw
            )
            snr_losses.append(snr_loss)
        
        results[f"J/S {jam_bw} MHz"] = snr_losses
        
        print(f"\nJam Bandwidth: {jam_bw} MHz")
        for j_s, loss in zip(jam_powers, snr_losses):
            print(f"  J/S ratio +{j_s:2d} dB → SNR Loss {loss:6.2f} dB")
    
    # Generate noise jam signal
    print("\n" + "-" * 70)
    print("Generated Noise Jamming Signal:")
    jam_signal = jammer.generate_noise_jam(
        bandwidth_mhz=100,
        duration_us=10,
        power_dbm=-10
    )
    print(f"  Bandwidth: {jam_signal.bandwidth_mhz} MHz")
    print(f"  Power: {jam_signal.power_dbm} dBm")
    print(f"  Magnitude: {jam_signal.get_magnitude_db():.2f} dB")
    print(f"  Samples: {len(jam_signal.iq_samples)}")
    
    # Interpretation
    print("\n" + "-" * 70)
    print("INTERPRETATION:")
    print("  • Wider jamming bandwidth → less spreading loss → more effective")
    print("  • J/S +10 dB with 100 MHz jam → ~4 dB SNR loss (spreading effect)")
    print("  • Narrowband radar less affected by wideband jamming (spreading gain)")
    print("  • Countermeasure: Increase radar bandwidth → reduces jam effectiveness")
    
    return results


# ============================================================================
# SCENARIO 2: DECEPTIVE JAMMING - SINGLE FALSE TARGET
# ============================================================================

def scenario_deceptive_single():
    """
    Single false target at different range.
    
    Shows:
    - How false returns confuse radar
    - Range confusion probability
    - Deception effectiveness
    """
    print("\n" + "="*70)
    print("SCENARIO 2: DECEPTIVE JAMMING - SINGLE FALSE TARGET")
    print("="*70)
    
    jammer = DeceptiveJammingAttack(sample_rate_mhz=1000)
    
    # Radar parameters
    true_range_m = 50000         # True target at 50 km
    radar_pulse_width_us = 2.0   # 2 microsecond pulse
    radar_power_dbm = 50         # Transmit power
    
    # False target offsets
    range_offsets_m = [0, 500, 1000, 2000, 5000, 10000]
    
    print(f"\nTrue Target Range: {true_range_m/1000:.1f} km")
    print(f"Radar Pulse Width: {radar_pulse_width_us} µs")
    print(f"Radar Range Resolution: {(3e8 * radar_pulse_width_us * 1e-6 / 2):.1f} m")
    print("\n" + "-" * 70)
    print("False Target Generated at Different Ranges:")
    print("-" * 70)
    
    deception_gain_db = 3.0  # False target 3 dB stronger
    
    for offset in range_offsets_m:
        false_range = true_range_m + offset
        
        # Generate false target
        false_target = jammer.generate_false_target(
            true_range_m=true_range_m,
            deceptive_range_m=false_range,
            radar_pulse_width_us=radar_pulse_width_us,
            radar_power_dbm=radar_power_dbm,
            deception_gain_db=deception_gain_db
        )
        
        # Calculate confusion
        confusion = jammer.calculate_tracking_confusion(
            true_range_m=true_range_m,
            decoy_ranges_m=[false_range],
            radar_range_resolution_m=150  # 150m resolution
        )
        
        print(f"\nFalse Target at +{offset:5d} m ({false_range/1000:.1f} km)")
        print(f"  Range Offset: {offset} m")
        print(f"  Confusion Level: {confusion['confusion_level']:.2f}")
        print(f"  Confusion Probability: {confusion['confusion_probability']*100:.1f}%")
        print(f"  Deception Power: {false_target.power_dbm:.2f} dBm")
    
    # Interpretation
    print("\n" + "-" * 70)
    print("INTERPRETATION:")
    print("  • Within 1 range resolution cell → high confusion (radar can't resolve)")
    print("  • 3 dB deception gain → false target appears as strong as true target")
    print("  • Radar must decide which is true using other information")
    print("  • Multiple pulses help radar detect deception (different gates)")


# ============================================================================
# SCENARIO 3: DECEPTIVE SWARM
# ============================================================================

def scenario_deceptive_swarm():
    """
    Multiple false targets surrounding true target.
    
    Shows:
    - Swarm deception effectiveness
    - Confusion level vs number of decoys
    - Radar swamping
    """
    print("\n" + "="*70)
    print("SCENARIO 3: DECEPTIVE JAMMING - SWARM")
    print("="*70)
    
    jammer = DeceptiveJammingAttack(sample_rate_mhz=1000)
    
    # Parameters
    true_range_m = 50000
    radar_pulse_width_us = 2.0
    radar_power_dbm = 50
    radar_resolution_m = 150
    
    print(f"\nTrue Target: {true_range_m/1000:.1f} km")
    print(f"Swarm Deception Around True Target")
    print("-" * 70)
    
    # Test different swarm sizes
    swarm_sizes = [3, 5, 10, 20]
    swarm_radius_m = 2000  # ±2 km around true target
    
    for num_decoys in swarm_sizes:
        # Generate swarm
        decoys = jammer.generate_false_target_swarm(
            true_range_m=true_range_m,
            num_decoys=num_decoys,
            swarm_radius_m=swarm_radius_m,
            radar_pulse_width_us=radar_pulse_width_us,
            radar_power_dbm=radar_power_dbm,
            deception_gain_db=2.0
        )
        
        # Get decoy ranges
        decoy_ranges = [true_range_m + (swarm_radius_m * np.cos(2*np.pi*i/num_decoys))
                        for i in range(num_decoys)]
        
        # Calculate confusion
        confusion = jammer.calculate_tracking_confusion(
            true_range_m=true_range_m,
            decoy_ranges_m=decoy_ranges,
            radar_range_resolution_m=radar_resolution_m
        )
        
        print(f"\nSwarm with {num_decoys:2d} Decoys (±{swarm_radius_m/1000:.1f} km):")
        print(f"  Confusion Level: {confusion['confusion_level']:.2f}")
        print(f"  Decoys in Cell: {confusion['decoys_in_resolution_cell']}")
        print(f"  Confusion Prob: {confusion['confusion_probability']*100:.1f}%")
        print(f"  Effect: Radar tracks {'first decoy' if num_decoys > 0 else 'true target'}")
    
    print("\n" + "-" * 70)
    print("INTERPRETATION:")
    print("  • Large swarms force radar to make tracking decision")
    print("  • ~10 decoys → 100% confusion at single resolution cell")
    print("  • Radar mode determines response (single vs multiple track mode)")


# ============================================================================
# SCENARIO 4: RGPO ATTACK (Range Gate Pull-Off)
# ============================================================================

def scenario_rgpo():
    """
    Range gate pull-off attack.
    
    Shows:
    - Gate error over time
    - Lock loss timeline
    - Pulloff success
    """
    print("\n" + "="*70)
    print("SCENARIO 4: RANGE GATE PULL-OFF (RGPO)")
    print("="*70)
    
    attacker = RGPOAttack(sample_rate_mhz=1000)
    
    # Define target state
    target_state = RadarTargetState(
        range_m=50000,
        velocity_ms=100,
        range_rate_ms=100,
        snr_db=15,
        track_gate_width_m=300,
        velocity_gate_width_ms=10
    )
    
    print(f"\nInitial Tracking State:")
    print(f"  Range: {target_state.range_m/1000:.1f} km")
    print(f"  Velocity: {target_state.velocity_ms} m/s")
    print(f"  Gate Width: ±{target_state.track_gate_width_m/2} m")
    print(f"  SNR: {target_state.snr_db} dB")
    print(f"\nRGPO Attack: False target gradually pulled away from true target")
    print("-" * 70)
    
    # Generate RGPO sequence
    sequence = attacker.generate_rgpo_sequence(
        true_range_m=target_state.range_m,
        target_state=target_state,
        duration_ms=500,
        pulloff_rate_ms=100,
        initial_offset_m=50,
        deception_gain_db=3.0
    )
    
    # Analyze pulloff success
    success = attacker.calculate_pulloff_success(
        sequence=sequence,
        target_state=target_state,
        lock_threshold_m=150  # Lock lost at 150m error
    )
    
    print(f"\nRGPO Sequence (first 20 samples at 1 kHz = first 20 ms):")
    print(f"{'Time (ms)':>10} {'Decoy Range (km)':>18} {'Gate Error (m)':>16}")
    print("-" * 70)
    
    for i, (t_ms, decoy_range, gate_error) in enumerate(sequence[:20]):
        print(f"{t_ms:10.1f} {decoy_range/1000:18.3f} {gate_error:16.1f}")
    
    print("\n" + "-" * 70)
    print("PULLOFF ANALYSIS:")
    print(f"  Attack Success: {success['success']}")
    print(f"  Pulloff Time: {success['pulloff_time_ms']:.1f} ms" if success['pulloff_time_ms'] else "  Pulloff Time: Lock maintained")
    print(f"  Max Gate Error: {success['max_gate_error_m']:.1f} m")
    print(f"  Final Gate Error: {success['final_gate_error_m']:.1f} m")
    print(f"  Lock Loss Probability: {success['gate_lost_probability']*100:.1f}%")
    
    print("\n" + "-" * 70)
    print("INTERPRETATION:")
    print("  • Decoy range increases at 100 m/s (DRFM rate)")
    print("  • Gate error grows as radar tries to center on decoy")
    print("  • Lock lost after ~200-300 ms depending on deception gain")
    print("  • Re-acquisition requires 100-500 ms (system-dependent)")


# ============================================================================
# SCENARIO 5: VGPO ATTACK (Velocity Gate Pull-Off)
# ============================================================================

def scenario_vgpo():
    """
    Velocity gate pull-off attack.
    
    Shows:
    - Velocity tracking degradation
    - Different false velocities
    - Tracking state effects
    """
    print("\n" + "="*70)
    print("SCENARIO 5: VELOCITY GATE PULL-OFF (VGPO)")
    print("="*70)
    
    attacker = VGPOAttack(sample_rate_mhz=1000)
    
    # Radar parameters
    radar_frequency_mhz = 10000  # 10 GHz
    radar_velocity_resolution_ms = 5  # 5 m/s resolution
    true_velocity_ms = 100
    
    print(f"\nRadar Parameters:")
    print(f"  Frequency: {radar_frequency_mhz} MHz")
    print(f"  Velocity Resolution: {radar_velocity_resolution_ms} m/s")
    print(f"  True Target Velocity: {true_velocity_ms} m/s")
    print(f"\nVGPO Attack: False return at different velocity")
    print("-" * 70)
    
    # Test different velocity deceptions
    velocity_offsets = [0, 10, 25, 50, 100, 150]
    
    print(f"\n{'False Velocity (m/s)':>20} {'Velocity Error':>15} {'Tracking State':>15} {'Slip Prob':>10}")
    print("-" * 70)
    
    for offset in velocity_offsets:
        false_velocity = true_velocity_ms + offset
        
        degrad = attacker.calculate_velocity_gate_error(
            true_velocity_ms=true_velocity_ms,
            false_velocity_ms=false_velocity,
            deception_gain_db=3.0,
            radar_frequency_mhz=radar_frequency_mhz,
            radar_velocity_resolution_ms=radar_velocity_resolution_ms
        )
        
        print(f"{false_velocity:20.0f} {degrad.velocity_error_ms:15.1f} {degrad.tracking_state:>15} {degrad.gate_slip_probability:10.1%}")
    
    # Generate false Doppler return
    print("\n" + "-" * 70)
    print("Generated False Doppler Return:")
    
    false_doppler = attacker.generate_false_doppler_return(
        true_velocity_ms=true_velocity_ms,
        false_velocity_ms=true_velocity_ms + 75,
        radar_frequency_mhz=radar_frequency_mhz,
        pulse_width_us=2.0,
        radar_power_dbm=50,
        deception_gain_db=3.0
    )
    
    print(f"  True Velocity: {true_velocity_ms} m/s")
    print(f"  False Velocity: {true_velocity_ms + 75} m/s")
    print(f"  Doppler Shift: {false_doppler.parameters['doppler_shift_hz']:.0f} Hz")
    print(f"  SNR Loss: ~{3 + 6} dB (deception gain + mismatch)")
    
    print("\n" + "-" * 70)
    print("INTERPRETATION:")
    print("  • 25 m/s offset = tracking 'slipping' (gate misaligned)")
    print("  • 50+ m/s offset = lock 'lost' (gate falls out)")
    print("  • Re-acquisition time: 100+ ms for closed-loop velocity filter")


# ============================================================================
# SCENARIO 6: DRFM RECORD AND REPLAY
# ============================================================================

def scenario_drfm():
    """
    Digital RF Memory attack.
    
    Shows:
    - Recording and playback
    - Range and velocity deception
    - Multiple replay returns
    """
    print("\n" + "="*70)
    print("SCENARIO 6: DRFM (DIGITAL RF MEMORY) ATTACK")
    print("="*70)
    
    drfm = DRFMAttack(sample_rate_mhz=1000)
    
    # Create synthetic radar pulse
    radar_pulse_width_us = 2.0
    num_samples = int((radar_pulse_width_us * 1e-6) * 1000 * 1e6)
    
    # Synthetic radar pulse (rectangular with modulation)
    pulse = np.ones(num_samples, dtype=np.complex64) * 0.5
    
    print(f"\nRecorded Radar Pulse:")
    print(f"  Pulse Width: {radar_pulse_width_us} µs")
    print(f"  Samples: {num_samples}")
    print(f"  RMS: {np.sqrt(np.mean(np.abs(pulse)**2)):.3f}")
    
    # Record the pulse
    recorded = drfm.record_radar_pulse(pulse, radar_pulse_width_us)
    print(f"  Recorded: {len(recorded)} samples (type: {recorded.dtype})")
    
    print("\n" + "-" * 70)
    print("DRFM Replay Options:")
    print("-" * 70)
    
    # 1. Range shift only (time delay)
    print(f"\n1. Range Shift Only (+1000 m):")
    range_replay = drfm.replay_with_range_shift(
        recorded_pulse=recorded,
        range_shift_m=1000,
        radar_frequency_mhz=10000,
        amplitude_scale=0.8
    )
    print(f"   Time Delay: {range_replay.parameters['time_delay_us']:.3f} µs")
    print(f"   Power: {range_replay.power_dbm:.2f} dBm")
    
    # 2. Doppler shift only (velocity deception)
    print(f"\n2. Velocity Shift Only (+50 m/s):")
    doppler_replay = drfm.replay_with_doppler_shift(
        recorded_pulse=recorded,
        velocity_shift_ms=50,
        radar_frequency_mhz=10000,
        amplitude_scale=0.8
    )
    print(f"   Doppler Shift: {doppler_replay.parameters['doppler_shift_hz']:.0f} Hz")
    print(f"   Power: {doppler_replay.power_dbm:.2f} dBm")
    
    # 3. Combined shift (range + velocity deception)
    print(f"\n3. Combined Shift (+1500 m, +75 m/s):")
    combined_replay = drfm.replay_with_combined_shift(
        recorded_pulse=recorded,
        range_shift_m=1500,
        velocity_shift_ms=75,
        radar_frequency_mhz=10000,
        amplitude_scale=0.7
    )
    print(f"   Range Shift: {combined_replay.parameters['range_shift_m']} m")
    print(f"   Velocity Shift: {combined_replay.parameters['velocity_shift_ms']} m/s")
    print(f"   Time Delay: {combined_replay.parameters['time_delay_us']:.3f} µs")
    print(f"   Doppler Shift: {combined_replay.parameters['doppler_shift_hz']:.0f} Hz")
    
    # 4. Multiple replays (swarm)
    print(f"\n4. Multiple Replays (Swarm of 5 returns):")
    replays = drfm.generate_multiple_replays(
        recorded_pulse=recorded,
        num_replays=5,
        range_spread_m=500,
        velocity_spread_ms=50,
        radar_frequency_mhz=10000,
        average_amplitude=0.7
    )
    
    print(f"   Generated {len(replays)} replay returns:")
    for i, replay in enumerate(replays):
        print(f"     Replay {i+1}: Range={replay.parameters['range_shift_m']:+7.0f}m, "
              f"Velocity={replay.parameters['velocity_shift_ms']:+6.0f}m/s, "
              f"Power={replay.power_dbm:.2f}dBm")
    
    print("\n" + "-" * 70)
    print("INTERPRETATION:")
    print("  • DRFM records actual radar pulse → perfect replica possible")
    print("  • Time delay = range shift (radar can't distinguish from real return)")
    print("  • Frequency shift = velocity deception (Doppler ambiguity)")
    print("  • Multiple replays → overwhelming radar with false targets")
    print("  • Very effective if radar doesn't have anti-DRFM measures")


# ============================================================================
# SCENARIO 7: COMPOSITE ATTACK (Multiple Techniques)
# ============================================================================

def scenario_composite_attack():
    """
    Launch multiple simultaneous attacks.
    
    Shows:
    - Combined effects
    - Attack synergy
    - Cumulative degradation
    """
    print("\n" + "="*70)
    print("SCENARIO 7: COMPOSITE ATTACK (Multiple Techniques)")
    print("="*70)
    
    manager = ElectronicAttackManager(sample_rate_mhz=1000)
    
    target_state = RadarTargetState(
        range_m=50000,
        velocity_ms=100,
        range_rate_ms=100,
        snr_db=15,
        track_gate_width_m=300,
        velocity_gate_width_ms=10
    )
    
    print(f"\nTarget State:")
    print(f"  Range: {target_state.range_m/1000:.1f} km")
    print(f"  Velocity: {target_state.velocity_ms} m/s")
    print(f"  SNR: {target_state.snr_db} dB")
    
    print(f"\nComposite Attack: Noise + Deception + RGPO + VGPO")
    print("-" * 70)
    
    # Launch composite attack
    results = manager.launch_composite_attack(
        attack_types=["noise", "deception", "rgpo", "vgpo"],
        target_state=target_state,
        radar_power_dbm=50,
        radar_frequency_mhz=10000,
        radar_pulse_width_us=2.0,
        jam_bandwidth_mhz=100,
        jam_power_dbm=-10,
        decoy_offset_m=500,
        deception_gain_db=3.0,
        duration_ms=500,
        pulloff_rate_ms=100,
        velocity_offset_ms=50,
        velocity_resolution_ms=5
    )
    
    print(f"\nAttacks Launched: {len(results['attacks'])}")
    for i, attack in enumerate(results['attacks'], 1):
        print(f"  {i}. {attack['type'].upper()}")
    
    combined = results['combined_effect']
    print(f"\nCombined Effects:")
    print(f"  Total SNR Loss: {combined['total_snr_loss_db']:.2f} dB")
    print(f"  Range Gate Error: {combined['total_range_error_m']:.1f} m")
    print(f"  Velocity Gate Error: {combined['total_velocity_error_ms']:.1f} m/s")
    print(f"  Attack Effectiveness: {combined['attack_effectiveness']*100:.1f}%")
    
    print("\n" + "-" * 70)
    print("INTERPRETATION:")
    print("  • SNR loss > 10 dB → radar likely loses track")
    print("  • Range error > gate width → range lock breaks")
    print("  • Velocity error > resolution → velocity lock breaks")
    print("  • Combined attacks → high probability of track loss")
    print("  • Time to re-acquisition: 200-1000 ms")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    print("\n")
    print("╔" + "="*68 + "╗")
    print("║" + " "*15 + "ELECTRONIC ATTACK DEMONSTRATIONS" + " "*21 + "║")
    print("║" + " "*18 + "Jamming Techniques & Radar Degradation" + " "*12 + "║")
    print("╚" + "="*68 + "╝")
    
    # Run all scenarios
    scenario_noise_jamming()
    scenario_deceptive_single()
    scenario_deceptive_swarm()
    scenario_rgpo()
    scenario_vgpo()
    scenario_drfm()
    scenario_composite_attack()
    
    print("\n" + "="*70)
    print("ALL SCENARIOS COMPLETE")
    print("="*70)
    print("\nKey Findings:")
    print("  • Noise jamming: Effective with J/S > 0 dB and wideband coverage")
    print("  • Deceptive: Works best inside radar range resolution cell")
    print("  • RGPO: Pulls tracking gate away in ~200-500 ms")
    print("  • VGPO: Pulls velocity gate away in ~100-300 ms")
    print("  • DRFM: Creates near-perfect replica of recorded pulse")
    print("  • Composite: Multiple attacks compound effectiveness")
    print("\nRadar Countermeasures:")
    print("  • Anti-jam processing (sidelobe suppression)")
    print("  • PRF randomization (defeats DRFM replay timing)")
    print("  • Frequency agility (harder to jam all bands)")
    print("  • Monopulse tracking (resistant to gate pull-off)")
    print("  • Multipath nulling (reduces false returns)")
    print("\n")
