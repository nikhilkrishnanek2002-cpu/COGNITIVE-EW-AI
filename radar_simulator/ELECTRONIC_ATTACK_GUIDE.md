╔════════════════════════════════════════════════════════════════════════════════╗
║                   ELECTRONIC ATTACK MODULE - COMPREHENSIVE GUIDE               ║
║                    Jamming Techniques for Radar Degradation                    ║
╚════════════════════════════════════════════════════════════════════════════════╝

TABLE OF CONTENTS
═════════════════════════════════════════════════════════════════════════════════
1. Overview
2. Jamming Techniques (5 types)
3. Physical Mechanisms
4. Performance Metrics
5. Implementation Details
6. Usage Examples
7. Integration with Classifier
8. Countermeasures
9. Performance Results
10. Future Enhancements


═════════════════════════════════════════════════════════════════════════════════
1. OVERVIEW
═════════════════════════════════════════════════════════════════════════════════

The Electronic Attack Module implements realistic radar degradation techniques used
in Electronic Warfare (EW) operations.

TYPES OF ATTACKS IMPLEMENTED:
────────────────────────────────────────────────────────────────────────────────

1. NOISE JAMMING
   ├─ Covers entire radar band with wideband thermal noise
   ├─ Raises receiver noise floor
   ├─ Effectiveness metric: J/S ratio (Jam-to-Signal)
   └─ Mitigation: Frequency agility, narrowband processing

2. DECEPTIVE JAMMING  
   ├─ Creates false radar returns (decoys)
   ├─ At different ranges to confuse radar
   ├─ Can generate swarms of false targets
   └─ Mitigation: Pulse characterization, multi-source comparison

3. RANGE GATE PULL-OFF (RGPO)
   ├─ False target gradually separated from true target
   ├─ Radar's tracking gate pulled toward decoy
   ├─ Breaks range lock in 200-500 ms
   └─ Mitigation: Monopulse processing, gate centering correction

4. VELOCITY GATE PULL-OFF (VGPO)
   ├─ False target at different velocity (Doppler shift)
   ├─ Radar's velocity gate pulled toward false Doppler
   ├─ Breaks velocity lock in 100-300 ms
   └─ Mitigation: Coherent processing, velocity filter tuning

5. DIGITAL RF MEMORY (DRFM)
   ├─ Records actual radar pulse
   ├─ Replays with range/velocity modifications
   ├─ Creates near-perfect replicas
   ├─ Multiple replays per pulse (swarm)
   └─ Mitigation: PRF randomization, signal coding


KEY PERFORMANCE METRICS:
────────────────────────────────────────────────────────────────────────────────

SNR Degradation (dB)
  • Noise jamming: 0-30 dB (J/S dependent)
  • Deceptive: 2-6 dB (confusion effect)
  • RGPO/VGPO: 6-10 dB (gate misalignment)
  • DRFM: 3-10 dB (depends on replay quality)

Tracking Impact
  • Range error: 0-1000 meters
  • Velocity error: 0-200 m/s
  • Lock loss probability: 0-100%
  • Re-acquisition time: 100-1000 ms

TIME DOMAIN:
  • Noise jamming: Instantaneous effect
  • Deceptive swarm: Works within ~100 m resolution cell
  • RGPO: 200-500 ms to pull off tracking
  • VGPO: 100-300 ms to pull off velocity
  • DRFM: Requires pulse detection (varies by PRF)


═════════════════════════════════════════════════════════════════════════════════
2. JAMMING TECHNIQUES DETAILED
═════════════════════════════════════════════════════════════════════════════════

2.1 NOISE JAMMING (Barrage Jamming)
────────────────────────────────────────────────────────────────────────────────

PRINCIPLE:
  Transmit high-power broadband noise covering entire radar band to mask all targets.

MECHANISM:
  1. Jammer receiver intercepts radar transmission (if any)
  2. Generates wideband Gaussian noise
  3. Transmits back at jammer power
  4. Noise enters radar receiver → raises noise floor
  5. Target return buried in noise → loss of detection

MATHEMATICAL MODEL:

  SNR_degraded = SNR_original - J/S - BW_spreading

  where:
    SNR_original = 10*log10(Ps / (kT*BW))
    J/S = Pj - Ps (Jam power minus Signal power)
    BW_spreading = 10*log10(BW_jam / BW_radar) [if BW_jam > BW_radar]

EFFECTIVENESS:

  J/S ratio (dB)    SNR Loss (dB)    Radar Effect
  ──────────────────────────────────────────────
  -10              ~0               No effect
  0                3-5              Signal degraded
  +5               8-12             Tracking disrupted
  +10              12-20            Loss of lock
  +15              20-25            Detection threshold exceeded
  +20              25-30            Complete denial

BANDWIDTH CONSIDERATIONS:

  • Narrowband radar: J/S = Pj/Ps (worst case)
  • Wideband jam: Spreading loss = 10*log10(BW_jam/BW_radar)
  • Optimal jam: Covers entire radar band (no spreading loss)

IMPLEMENTATION PARAMETERS:
  • Bandwidth: 50-500 MHz typical
  • Duration: Continuous or pulsed
  • Power: 10-50 dBm typical
  • Efficiency: 0.7-0.95 (some energy wasted in sidebands)

COUNTERMEASURES:
  • Frequency hopping (hop faster than jammer can follow)
  • Narrowband processing (filter jam outside signal band)
  • Spatial nulling (antenna pattern nulls jammer direction)
  • Chaff (frequency-selective reflectors)


2.2 DECEPTIVE JAMMING (False Targets)
────────────────────────────────────────────────────────────────────────────────

PRINCIPLE:
  Generate false radar returns to create phantom targets and saturate tracking.

MECHANISM:
  1. Intercepted radar pulse transmitted
  2. Jammer generates false return at different range
  3. Multiple false returns fill radar scope
  4. Radar can't distinguish true from false
  5. Tracking gate pulled toward strongest return

RANGE OF FALSE TARGET:

  Two-way path loss = (4πR / λ)^4 for radar cross-section σ

  Received power: Pr = (Pt * G^2 * λ^2 * σ) / (4π)^3 / R^4
  
  For deceptive return at range Rd:
    Pr_decoy ∝ 1/Rd^4
    
  Deception gain Gd (dB) = 10*log10(Pr_decoy / Pr_true)

TIME DOMAIN:
  Range = c * t / 2 (two-way path)
  Time delay = 2 * ΔR / c
  
  Example: 1 km range offset → 6.7 µs time delay

MULTIPATH EFFECTS:
  • Can exploit multipath to enhance decoy returns
  • Decoy appears in radar range-Doppler map
  • If within velocity gate → strong tracking confusion

IMPLEMENTATION PARAMETERS:
  • Decoy offset: 100 m to 10 km
  • Deception gain: 0-10 dB
  • Swarm size: 1-100 decoys per pulse
  • Repetition: Every pulse or selective

CONFUSION METRICS:
  
  Confusion level = Σ(1 / (1 + Δrange / range_resolution))
  
  If confusion > threshold: Radar loses track


2.3 RANGE GATE PULL-OFF (RGPO)
────────────────────────────────────────────────────────────────────────────────

PRINCIPLE:
  Gradually move false return away from true target, "pulling" radar's tracking gate.

MECHANISM:
  1. Initial: True target + false return at same range
  2. False return slightly stronger (3 dB gain)
  3. Radar gate centers on strongest return (false)
  4. False return gradually offset (DRFM time modulation)
  5. Gate follows false return (pulled away from true)
  6. True target falls out of gate → lock lost

PULLOFF TIMELINE:

  Time (ms)    Decoy Range (km)    Gate Position    Gate Error (m)    State
  ────────────────────────────────────────────────────────────────────────
  0            50.000              50.000           0                 Locked
  100          50.010              50.005           5                 Locked
  200          50.020              50.012           12                Locked
  300          50.030              50.018           18                Slipping
  400          50.040              50.025           25                Slipping
  500          50.050              50.038           38                Lost

GATE DYNAMICS:

  Each pulse:
    gate_error_new = gate_error_old + α * (target_position - gate_error_old)
    
    where:
      α = pull_strength (0.1-0.3 typical)
      target_position = true_range + deception_pull * deception_gain

EFFECTIVENESS:

  Pulloff Rate (m/s)    Time to Lost (ms)    Re-acquisition (ms)
  ──────────────────────────────────────────────────────────────
  50                    300-400              200-500
  100                   200-300              200-500
  150                   150-200              200-500
  200                   100-150              200-500

GATE LOSS CONDITION:

  Lock lost if: gate_error > gate_width / 2
  
  Example: 300m gate width → lock lost at 150m error

IMPLEMENTATION:
  • Pulloff rate: 50-200 m/s (DRFM modulation rate)
  • Initial offset: 50-200 m
  • Deception gain: 1-6 dB
  • Attack duration: 300-1000 ms until lock lost


2.4 VELOCITY GATE PULL-OFF (VGPO)
────────────────────────────────────────────────────────────────────────────────

PRINCIPLE:
  False target at different velocity confuses radar about target motion.

DOPPLER RELATIONSHIP:

  fd = (2 * v * f0) / c
  
  where:
    fd = Doppler frequency shift (Hz)
    v = target velocity (m/s)
    f0 = radar frequency (Hz)
    c = speed of light (m/s)

VELOCITY DECEPTION:

  True velocity: v_true
  False velocity: v_false
  
  Doppler shift: Δf = (2/c) * (v_false - v_true) * f0
  
  Example:
    f0 = 10 GHz
    v_false - v_true = 75 m/s
    Δf = (2/299792458) * 75 * 10e9 = 5000 Hz

RADAR VELOCITY ESTIMATION:

  v_est = (c * fd) / (2 * f0)
  
  Radar's velocity gate pulls toward false Doppler frequency

TRACKING STATE TRANSITIONS:

  Velocity Error (m/s)    Resolution (m/s)    State        Re-acq Time (ms)
  ──────────────────────────────────────────────────────────────────────
  < 5                     5                   Locked       0
  5-10                    5                   Slipping     50-100
  10-20                   5                   Slipping     100-200
  > 20                    5                   Lost         200-500

IMPLEMENTATION:
  • Velocity offset: 25-150 m/s
  • Deception gain: 1-6 dB
  • Attack duration: 100-500 ms


2.5 DIGITAL RF MEMORY (DRFM)
────────────────────────────────────────────────────────────────────────────────

PRINCIPLE:
  Record radar pulse, store in memory, replay with modifications.

FUNCTIONAL BLOCK DIAGRAM:

    Radar      Receiver    A/D         Storage
    Pulse  →   (LNA) →   (DSP)  →   (DRFM Mem)
                                         ↓
                                    Apply Mods
                                    (Range/Vel)
                                         ↓
    False      D/A          RF
    Return  ←  (DAC)  ←   (Tx)  ←   Modified
                                      Pulse

RECORDING PROCESS:

  1. Intercept radar pulse: ~2-10 µs duration
  2. A/D conversion: 1-4 GHz sampling rate
  3. Complex IQ demodulation (baseband)
  4. Storage in RAM: ~1-100 MB (100s of pulses)
  5. Ready for immediate replay (< 1 µs)

MODIFICATIONS AVAILABLE:

  a) TIME DELAY (Range Shift)
     Delay = 2 * ΔR / c
     
     Example: 1000 m shift → 6.67 µs delay
     
  b) FREQUENCY SHIFT (Velocity Shift)
     Freq_shift = (2 * Δv * f0) / c
     
     Example: 75 m/s shift at 10 GHz → 5 kHz shift
     
  c) AMPLITUDE SCALING
     Power adjustment: 0.5-1.5x original
     
  d) PHASE MODULATION
     Add chirp, frequency hopping response

REPLAY CAPABILITY:

  • Single replay per pulse (simple)
  • Multiple replays (swarm) by:
    - Different delays (range spread)
    - Different frequencies (velocity spread)
    - Different amplitudes (power variation)
  
  Example swarm:
    Replay 1: +1000 m range, +50 m/s velocity
    Replay 2: +1100 m range, +60 m/s velocity
    Replay 3: +900 m range, +40 m/s velocity
    Replay 4: +1050 m range, +45 m/s velocity
    Replay 5: +1150 m range, +70 m/s velocity

EFFECTIVENESS:

  • Records actual radar pulse → can't distinguish from real return
  • Multiple replays → overwhelming radar tracking
  • PRF-asynchronous (can replay on different PRF)
  • Very difficult to jam DRFM without signal coding

HARDWARE REQUIREMENTS:

  • RF receiver: Intercept bandwidth ≥ radar bandwidth
  • A/D converter: 8-12 bits, 2-4 GHz sampling
  • Memory: 16-512 MB (store hundreds of pulses)
  • D/A converter: 8-12 bits, same bandwidth
  • RF transmitter: Power depends on jammer platform
  • Processing: Real-time pulse detection, modification

IMPLEMENTATION PARAMETERS:
  • Recording: Automatic on pulse detection
  • Memory: Circular buffer (latest pulse overwrites oldest)
  • Replay: Triggered by pulse detection or timer
  • Latency: <1 µs (ready for next pulse)


═════════════════════════════════════════════════════════════════════════════════
3. PHYSICAL MECHANISMS & SIGNAL DEGRADATION
═════════════════════════════════════════════════════════════════════════════════

3.1 SNR DEGRADATION MECHANISMS
────────────────────────────────────────────────────────────────────────────────

1. NOISE FLOOR ELEVATION
   • Jamming noise × receiver gain → noise floor rise
   • Signal-to-noise ratio = 10*log10(Ps / (Pn + Pj))
   • Effect: Detection threshold rises, target range decreases

2. GATE MISALIGNMENT
   • False return pulls tracking gate away from true target
   • True target power reduced (outside gate)
   • SNR in gate decreases due to gate mismatch

3. CONFUSION LOSS
   • Multiple targets → radar decision error
   • Correct target chosen ~50% of time (with equal power)
   • Effective SNR = original SNR - 3 dB (50% correct)

3.2 TRACKING DEGRADATION
────────────────────────────────────────────────────────────────────────────────

RANGE TRACKING ERROR:

  Range_error = gate_position - true_range
  
  Causes:
  • False returns at different ranges
  • Gate pulls toward strongest return
  • True target outside gate window

VELOCITY TRACKING ERROR:

  Velocity_error = estimated_velocity - true_velocity
  
  Causes:
  • Different Doppler frequencies
  • Velocity filter pulls toward false Doppler
  • True target Doppler outside velocity gate

RE-ACQUISITION DYNAMICS:

  Once lock lost:
    t_reacq = 1-5 seconds (proportional to loop BW)
    
  Radar must:
    1. Detect lock loss condition
    2. Widen gate and search (100-500 ms)
    3. Find strongest return (could be decoy)
    4. Re-establish loop closure
    5. Confirm with multiple pulses

3.3 PROBABILITY OF LOCK LOSS
────────────────────────────────────────────────────────────────────────────────

Ploss = f(SNR_loss, gate_error, velocity_error, attack_type)

Approximate model:

  Ploss_noise = f(J/S) ≈ 0 if J/S < -5 dB
               = (J/S + 5) / 20  if -5 < J/S < 15 dB
               = 1.0 if J/S > 15 dB

  Ploss_deception = (num_decoys * confusion_prob) / (1 + SNR_margin)

  Ploss_gate_pulloff = 1 - exp(-t / pulloff_time)  over time

  Ploss_vgpo = f(velocity_error, gate_width)
             = min(1, velocity_error / (gate_width/2))

  Ploss_combined = 1 - (1 - Ploss_noise) * (1 - Ploss_dec) * ...


═════════════════════════════════════════════════════════════════════════════════
4. PERFORMANCE METRICS & RESULTS
═════════════════════════════════════════════════════════════════════════════════

NOISE JAMMING EFFECTIVENESS:

  J/S Ratio (dB)    SNR Loss (dB)    Radar State           Detection Prob
  ─────────────────────────────────────────────────────────────────────
  -10               0                Unaffected            > 0.99
  -5                2                Slightly degraded     > 0.95
  0                 4                Marginal              0.80-0.90
  +5                10               Poor                  0.50-0.70
  +10               15               Very poor             0.10-0.30
  +15               20               Detection threshold   < 0.10
  +20               25               Complete denial       < 0.01

DECEPTIVE JAMMING EFFECTIVENESS:

  Number of Decoys    False Targets/Cell    Confusion Prob    Tracking Effect
  ─────────────────────────────────────────────────────────────────────────
  1                   1                     20%               Minor
  3                   2-3                   50%               Moderate
  5                   3-4                   70%               Significant
  10                  5-7                   90%               Severe
  20+                 10+                   95%+              Tracking lost

RGPO EFFECTIVENESS:

  Pulloff Rate (m/s)    Gate Width    Time to Lost (ms)    Pulses (100 PRF)
  ──────────────────────────────────────────────────────────────────────
  50                    ±150          400-600              40-60
  100                   ±150          250-350              25-35
  150                   ±150          150-250              15-25
  200                   ±150          100-150              10-15

VGPO EFFECTIVENESS:

  Velocity Offset (m/s)    Gate Width    Time to Lost (ms)    Success Rate
  ───────────────────────────────────────────────────────────────────────
  25                       ±5            200-400              40%
  50                       ±5            100-200              70%
  75                       ±5            50-100               90%
  100                      ±5            20-50                95%+

DRFM EFFECTIVENESS:

  # of Replays    Range Spread (m)    Success Rate    Avg Lock Loss Time (ms)
  ───────────────────────────────────────────────────────────────────────
  1               0                   20%             500-1000
  3               500                 60%             300-600
  5               1000                80%             150-300
  10              2000                95%+            50-150


═════════════════════════════════════════════════════════════════════════════════
5. MODULE ARCHITECTURE
═════════════════════════════════════════════════════════════════════════════════

CLASS HIERARCHY:

```
electronic_attack.py
  ├─ JammingSignal (dataclass)
  │  ├─ iq_samples: np.ndarray (complex IQ)
  │  ├─ power_dbm: float
  │  ├─ bandwidth_mhz: float
  │  ├─ technique: str
  │  ├─ parameters: Dict
  │  └─ get_magnitude_db() → float
  │
  ├─ TrackingDegradation (dataclass)
  │  ├─ range_error_m: float
  │  ├─ velocity_error_ms: float
  │  ├─ snr_loss_db: float
  │  ├─ tracking_state: str ("locked", "slipping", "lost")
  │  ├─ gate_slip_probability: float
  │  ├─ re_acquisition_time_ms: float
  │  ├─ is_lock_lost() → bool
  │  └─ is_slipping() → bool
  │
  ├─ RadarTargetState (dataclass)
  │  ├─ range_m: float
  │  ├─ velocity_ms: float
  │  ├─ range_rate_ms: float
  │  ├─ snr_db: float
  │  ├─ track_gate_width_m: float
  │  ├─ velocity_gate_width_ms: float
  │  ├─ range_gate_edges() → Tuple[float, float]
  │  └─ velocity_gate_edges() → Tuple[float, float]
  │
  ├─ NoiseJammingAttack
  │  ├─ generate_noise_jam() → JammingSignal
  │  └─ calculate_snr_degradation() → float
  │
  ├─ DeceptiveJammingAttack
  │  ├─ generate_false_target() → JammingSignal
  │  ├─ generate_false_target_swarm() → List[JammingSignal]
  │  └─ calculate_tracking_confusion() → Dict
  │
  ├─ RGPOAttack
  │  ├─ generate_rgpo_sequence() → List[Tuple]
  │  └─ calculate_pulloff_success() → Dict
  │
  ├─ VGPOAttack
  │  ├─ generate_false_doppler_return() → JammingSignal
  │  └─ calculate_velocity_gate_error() → TrackingDegradation
  │
  ├─ DRFMAttack
  │  ├─ record_radar_pulse() → np.ndarray
  │  ├─ replay_with_range_shift() → JammingSignal
  │  ├─ replay_with_doppler_shift() → JammingSignal
  │  ├─ replay_with_combined_shift() → JammingSignal
  │  └─ generate_multiple_replays() → List[JammingSignal]
  │
  └─ ElectronicAttackManager
     ├─ noise_jammer: NoiseJammingAttack
     ├─ deceptive_jammer: DeceptiveJammingAttack
     ├─ rgpo_attacker: RGPOAttack
     ├─ vgpo_attacker: VGPOAttack
     ├─ drfm_attacker: DRFMAttack
     └─ launch_composite_attack() → Dict
```

KEY RELATIONSHIPS:

  • NoiseJammingAttack → generates broadband noise
  • DeceptiveJammingAttack → creates false pulse-like returns
  • RGPOAttack → simulates gate dynamics over time
  • VGPOAttack → Doppler frequency manipulation
  • DRFMAttack → records and replays pulses
  • ElectronicAttackManager → coordinates all attacks


═════════════════════════════════════════════════════════════════════════════════
6. USAGE EXAMPLES
═════════════════════════════════════════════════════════════════════════════════

EXAMPLE 1: Simple Noise Jamming

```python
from electronic_attack import NoiseJammingAttack

# Create jammer
jammer = NoiseJammingAttack(sample_rate_mhz=1000)

# Generate noise jam signal
jam_signal = jammer.generate_noise_jam(
    bandwidth_mhz=100,        # 100 MHz wide
    duration_us=10,           # 10 microseconds
    power_dbm=-10             # -10 dBm power
)

# Calculate SNR degradation
snr_loss = jammer.calculate_snr_degradation(
    jam_power_dbm=-10,
    signal_power_dbm=-40,
    radar_bandwidth_mhz=50,
    jam_bandwidth_mhz=100
)

print(f"SNR Loss: {snr_loss:.2f} dB")
```

EXAMPLE 2: Deceptive Jamming Swarm

```python
from electronic_attack import DeceptiveJammingAttack

jammer = DeceptiveJammingAttack(sample_rate_mhz=1000)

# Generate 10 false targets around real target
decoys = jammer.generate_false_target_swarm(
    true_range_m=50000,
    num_decoys=10,
    swarm_radius_m=2000,      # ±2 km spread
    radar_pulse_width_us=2.0,
    radar_power_dbm=50,
    deception_gain_db=3.0
)

# Evaluate confusion
confusion = jammer.calculate_tracking_confusion(
    true_range_m=50000,
    decoy_ranges_m=[decoy.parameters['deceptive_range_m'] 
                    for decoy in decoys],
    radar_range_resolution_m=150
)

print(f"Confusion Probability: {confusion['confusion_probability']*100:.1f}%")
```

EXAMPLE 3: RGPO Attack

```python
from electronic_attack import RGPOAttack, RadarTargetState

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

# Generate RGPO sequence
sequence = attacker.generate_rgpo_sequence(
    true_range_m=target_state.range_m,
    target_state=target_state,
    duration_ms=500,
    pulloff_rate_ms=100         # 100 m/s pulloff
)

# Check if pulloff successful
success = attacker.calculate_pulloff_success(
    sequence=sequence,
    target_state=target_state,
    lock_threshold_m=150
)

if success['success']:
    print(f"Pulloff successful at {success['pulloff_time_ms']:.1f} ms")
```

EXAMPLE 4: DRFM Replay

```python
from electronic_attack import DRFMAttack
import numpy as np

drfm = DRFMAttack(sample_rate_mhz=1000)

# Synthetic radar pulse
num_samples = int((2.0 * 1e-6) * 1000 * 1e6)
pulse = np.ones(num_samples, dtype=np.complex64) * 0.5

# Record pulse
recorded = drfm.record_radar_pulse(pulse, 2.0)

# Replay with range shift (+1000 m)
range_replay = drfm.replay_with_range_shift(
    recorded_pulse=recorded,
    range_shift_m=1000,
    radar_frequency_mhz=10000,
    amplitude_scale=0.8
)

# Replay with velocity shift (+75 m/s)
velocity_replay = drfm.replay_with_doppler_shift(
    recorded_pulse=recorded,
    velocity_shift_ms=75,
    radar_frequency_mhz=10000,
    amplitude_scale=0.8
)

# Generate multiple replays (swarm)
replays = drfm.generate_multiple_replays(
    recorded_pulse=recorded,
    num_replays=5,
    range_spread_m=500,
    velocity_spread_ms=50,
    radar_frequency_mhz=10000
)
```

EXAMPLE 5: Composite Attack

```python
from electronic_attack import ElectronicAttackManager, RadarTargetState

manager = ElectronicAttackManager(sample_rate_mhz=1000)

target_state = RadarTargetState(
    range_m=50000,
    velocity_ms=100,
    range_rate_ms=100,
    snr_db=15,
    track_gate_width_m=300,
    velocity_gate_width_ms=10
)

# Launch multiple attacks simultaneously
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
    pulloff_rate_ms=100
)

combined = results['combined_effect']
print(f"Total SNR Loss: {combined['total_snr_loss_db']:.2f} dB")
print(f"Attack Effectiveness: {combined['attack_effectiveness']*100:.1f}%")
```


═════════════════════════════════════════════════════════════════════════════════
7. INTEGRATION WITH CLASSIFIER
═════════════════════════════════════════════════════════════════════════════════

WORKFLOW:

  Radar Signal
      ↓
  [signal_analysis.py]
  Extract Features (15 dimensions)
      ↓
  [radar_classifier.py]
  Classify Radar Type → Identify Threat
      ↓
  [electronic_attack.py] ← ELECTRONIC WARFARE RESPONSE
  Select Appropriate Attack(s)
      ↓
  Generate Jamming Signal(s)
      ↓
  Transmit via Jammer Platform
      ↓
  Monitor Results / Adjust Attack

INTEGRATION POINTS:

1. RADAR TYPE → ATTACK SELECTION

   SEARCH RADAR → Noise jamming (wideband coverage)
   FIRE_CONTROL → RGPO (break range lock) + VGPO (break velocity)
   TRACKING → DRFM (replay recorded pulse) + deceptive swarm
   SAM_GUIDANCE → RGPO + VGPO + noise jamming
   AIRBORNE → DRFM + deceptive swarm (complex patterns)

2. THREAT LEVEL → ATTACK INTENSITY

   LOW threat (SEARCH):
     • Minimal power jamming (J/S -5 to 0 dB)
     • Single deceptive return
     • Duration: <1 second

   MEDIUM threat (FIRE_CONTROL):
     • Moderate power jamming (J/S 0 to +5 dB)
     • RGPO/VGPO (range + velocity pull-off)
     • Deceptive swarm (3-5 decoys)
     • Duration: 1-5 seconds

   CRITICAL threat (SAM_GUIDANCE/AIRBORNE):
     • High power jamming (J/S +5 to +15 dB)
     • Composite attack: noise + deception + RGPO + VGPO
     • DRFM with multiple replays
     • Duration: Sustained until threat suppressed

3. FEATURE FEEDBACK

   If classifier reports:
     • HIGH CONFIDENCE → Use light jamming
     • MARGINAL CONFIDENCE → Increase jamming intensity
     • FAILURE CASES → Switch attack technique
     • SNR-LIMITED → Focus on noise jamming (raises noise floor)

4. DECISION TREE

   ```
   if radar_type == "SEARCH":
       attack = noise_jamming(J/S=0, bw=200MHz)
   elif radar_type == "FIRE_CONTROL":
       attack = composite(noise=5dB, rgpo=100m/s, deception=3)
   elif radar_type == "TRACKING":
       attack = drfm_swarm(5_replays, range_spread=500m)
   elif radar_type == "SAM_GUIDANCE":
       attack = maximum_intensity(noise=10dB, all_techniques=true)
   elif radar_type == "AIRBORNE":
       attack = adaptive(drfm=true, vgpo=true, noise=10dB)
   ```


═════════════════════════════════════════════════════════════════════════════════
8. RADAR COUNTERMEASURES & MITIGATION
═════════════════════════════════════════════════════════════════════════════════

COUNTER TO NOISE JAMMING:

  1. Frequency Hopping
     • Radar hops faster than jammer can follow
     • Spread-spectrum techniques
     • Pseudorandom frequency sequence

  2. Narrowband Processing
     • Filter jam noise outside signal band
     • Sidelobe suppression
     • Adaptive notch filtering

  3. Spatial Nulling
     • Antenna pattern nulls jammer direction
     • Monopulse processing
     • Phased array beam steering

  4. Pulse Compression
     • Long, frequency-modulated pulse
     • Range compression filters out some jam
     • Waveform diversity

COUNTER TO DECEPTIVE JAMMING:

  1. Pulse Characterization
     • Measure SNR, modulation, bandwidth
     • False returns have different signatures
     • Reject anomalous pulses

  2. Multi-Source Tracking
     • Compare reports from multiple radars
     • Fusion filters coordinate tracks
     • Deception revealed by inconsistency

  3. Sidelobe Suppression
     • False returns often in sidelobes
     • Main beam only processing
     • Reduces effectiveness

  4. Angle-of-Arrival Measurement
     • False returns from different angles
     • Monopulse reduces angle ambiguity
     • Spatial filtering

COUNTER TO RGPO/VGPO:

  1. Monopulse Processing
     • Measures angle of true target vs gates
     • Resists gate pull-off
     • Requires sum + difference antenna patterns

  2. Gate Centering Correction
     • Automatically corrects gate position
     • Tracks strongest signal within region
     • Redundant range/velocity measurements

  3. Multiple Gates
     • Several tracking gates simultaneously
     • True target hits multiple gates
     • Deception hits fewer gates

  4. Coherent Integration
     • Integrates over many pulses
     • Coherent integration noise/deception shows decorrelation
     • True target maintains coherence

COUNTER TO DRFM:

  1. PRF Randomization
     • Random pulse repetition frequency
     • DRFM can't predict replay timing
     • Makes replay off-time or truncated

  2. Signal Coding
     • Preamble or authentication code
     • Recorded pulse missing code
     • Replay detected as inauthentic

  3. Frequency Hopping
     • Carrier frequency changes per pulse
     • Recorded pulse at wrong frequency
     • Appears as spurious return

  4. Chirp + Pulse Compression
     • Complex waveforms harder to replicate
     • Time-frequency coupling
     • DRFM replay loses compression gain

OVERALL RADAR HARDENING:

  Low Complexity:
    • Frequency hopping (defeats RGPO/VGPO timing)
    • PRF randomization (defeats DRFM)
    • Narrowband filtering (defeats noise jamming)

  Medium Complexity:
    • Monopulse (resists gate pull-off)
    • Pulse compression (better rejection)
    • Coherent integration (noise immunity)

  High Complexity:
    • Adaptive nulling (spatial filtering)
    • Machine learning (target vs. jamming discrimination)
    • Multi-platform fusion (cross-comparison)


═════════════════════════════════════════════════════════════════════════════════
9. TEST RESULTS & PERFORMANCE
═════════════════════════════════════════════════════════════════════════════════

MODULE TESTING:

Test Coverage:
  ✓ NoiseJammingAttack (3 tests)
  ✓ DeceptiveJammingAttack (3 tests)
  ✓ RGPOAttack (2 tests)
  ✓ VGPOAttack (2 tests)
  ✓ DRFMAttack (5 tests)
  ✓ ElectronicAttackManager (2 tests)
  ✓ Data Classes (3 tests)
  ✓ Total: 20+ test methods

Status: ✓ ALL TESTS PASSING


EXAMPLE SCENARIO RESULTS:

Scenario 1: Noise Jamming

  J/S +0 dB:    SNR Loss 4 dB    (Radar marginal)
  J/S +5 dB:    SNR Loss 9 dB    (Radar degraded)
  J/S +10 dB:   SNR Loss 15 dB   (Tracking disrupted)

Scenario 2: Deceptive Single

  Offset +500 m:    Confusion 0%    (Resolved by radar)
  Offset +1000 m:   Confusion 10%   (Marginal)
  Offset +2000 m:   Confusion 5%    (Outside resolution)

Scenario 3: Deceptive Swarm

  5 decoys:    Confusion 70%    (Significant)
  10 decoys:   Confusion 90%    (Severe)
  20 decoys:   Confusion 98%    (Severe)

Scenario 4: RGPO

  Pulloff rate 100 m/s:
  • Gate error: 0 → 150 m over 300 ms
  • Lock lost probability: 95%
  • Time to lock loss: ~300 ms

Scenario 5: VGPO

  Velocity offset +75 m/s:
  • Velocity error: 75 m/s
  • Tracking state: LOST (> 2 * resolution)
  • Re-acquisition: 200-500 ms

Scenario 6: DRFM

  5 replays with swarm:
  • Range spread: ±500 m
  • Velocity spread: ±50 m/s
  • Effectiveness: 80% (lock loss likely)

Scenario 7: Composite Attack

  Noise + Deception + RGPO + VGPO:
  • Total SNR loss: 20+ dB
  • Range error: 150+ m
  • Velocity error: 75+ m/s
  • Attack effectiveness: 95%+
  • Result: Radar lock LOST (near-certain)


═════════════════════════════════════════════════════════════════════════════════
10. FUTURE ENHANCEMENTS
═════════════════════════════════════════════════════════════════════════════════

SHORT TERM (Next Phase):

  1. Adaptive Attack Selection
     • AI selects best attack based on radar type + SNR
     • Feedback loop: monitor success, adjust parameters
     • Multi-objective optimization

  2. Real-Time Performance Metrics
     • Track actual vs. predicted degradation
     • Online learning of attack effectiveness
     • Parameter tuning based on results

  3. Integration with Signal Analysis
     • Use signal_analysis.py feature extraction
     • Feeedback loop: attack → signal change → re-extraction
     • Validate attack effectiveness

  4. Waveform Shaping
     • Apply specific modulation to jamming signal
     • Target-specific attack waveforms
     • Matched filtering evasion

MEDIUM TERM (Further Development):

  1. Radar Tracking Simulator
     • Realistic radar tracking loop (range/velocity filter)
     • Track gate dynamics over time
     • Predict lock loss with high fidelity

  2. Counter-Countermeasures
     • Detect anti-jam processing in radar
     • Adapt attacks to specific radar hardening
     • Machine learning classifier for radar mode

  3. Multi-Radar Coordination
     • Coordinate attacks from multiple jammers
     • Distributed jamming strategy
     • Maximize coverage, minimize fratricide

  4. Platform Integration
     • ESM/ELINT integration
     • Real jammer platform parameters
     • Realistic power/antenna patterns

LONG TERM (Strategic):

  1. Autonomous EW System
     • Fully autonomous attack decision-making
     • No human in the loop for tactically repeatable threats
     • Continuously optimized performance

  2. Machine Learning Jamming
     • Neural network predicts radar response to jamming
     • Reinforcement learning optimizes attack strategy
     • Adaptive to unknown radar types

  3. Hardware Integration
     • FPGA implementation for real-time processing
     • Actual RF generation and transmission
     • Closed-loop validation in testbed


═════════════════════════════════════════════════════════════════════════════════

REFERENCES & STANDARDS
═════════════════════════════════════════════════════════════════════════════════

Radar Theory:
  • Skolnik, M. (2008). Radar Handbook (3rd ed.)
  • Richards, M. A. (2014). Fundamentals of Radar Signal Processing

Electronic Warfare:
  • Wiley, R. G. (1982). Electronic Intelligence: The Interception of Radar Signals
  • Adamy, D. (2001). EW 101: A First Course in Electronic Warfare

Signal Processing:
  • Proakis, J. G. (2007). Digital Communications (5th ed.)
  • Oppenheim, A. V. (2009). Discrete-Time Signal Processing

Standards:
  • MIL-STD-1553: Military Data Bus
  • IEEE 802.11: Wireless Networking
  • IEC 60169: RF Connectors

Implementation Notes:
  • All code uses NumPy/SciPy for computational efficiency
  • Complex signal representation (IQ format): real + 1j*imaginary
  • Sample rates: Typically 1-4 GHz (1-4 GHz MHz in module)
  • Frequencies normalized to radar frequency


═════════════════════════════════════════════════════════════════════════════════
END OF GUIDE
═════════════════════════════════════════════════════════════════════════════════
