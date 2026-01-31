"""
Explainable Reinforcement Learning Agent for Optimal Jamming Selection
Uses Q-learning with interpretable state/action spaces (not black-box)
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
from enum import Enum
import json
from datetime import datetime
from heartbeat import heartbeat
from config_utils import ConfigLoader


class JammingTechnique(Enum):
    """Available jamming techniques"""
    NOISE_JAM = 0
    DECEPTIVE_JAM = 1
    RGPO = 2
    VGPO = 3
    DRFM = 4
    COMPOSITE = 5
    SILENCE = 6


class RadarCharacteristic(Enum):
    """Discretized radar characteristics for state representation"""
    # Frequency bands
    FREQ_LOW = 0      # < 5 GHz
    FREQ_MID = 1      # 5-15 GHz
    FREQ_HIGH = 2     # > 15 GHz
    
    # Pulse widths
    PW_SHORT = 0      # < 1 µs
    PW_MEDIUM = 1     # 1-5 µs
    PW_LONG = 2       # > 5 µs
    
    # Bandwidths
    BW_NARROW = 0     # < 50 MHz
    BW_MEDIUM = 1     # 50-200 MHz
    BW_WIDE = 2       # > 200 MHz
    
    # Power levels
    PWR_LOW = 0       # < 0 dBm
    PWR_MEDIUM = 1    # 0-10 dBm
    PWR_HIGH = 2      # > 10 dBm
    
    # SNR levels
    SNR_WEAK = 0      # < 5 dB
    SNR_MEDIUM = 1    # 5-15 dB
    SNR_STRONG = 2    # > 15 dB


@dataclass
class RadarState:
    """Discretized radar observation"""
    frequency_band: int      # 0=low, 1=mid, 2=high
    pulse_width: int         # 0=short, 1=medium, 2=long
    bandwidth: int           # 0=narrow, 1=medium, 2=wide
    power_level: int         # 0=low, 1=medium, 2=high
    snr_level: int           # 0=weak, 1=medium, 2=strong
    is_tracking: bool        # Whether radar is currently tracking

    def __post_init__(self):
        """Validate state values to ensure they stay within bounds"""
        fields = {
            'frequency_band': self.frequency_band,
            'pulse_width': self.pulse_width,
            'bandwidth': self.bandwidth,
            'power_level': self.power_level,
            'snr_level': self.snr_level
        }
        for name, value in fields.items():
            if not (0 <= value <= 2):
                raise ValueError(f"Invalid {name}: {value}. Must be 0, 1, or 2.")
    
    def to_tuple(self) -> tuple:
        """Convert state to hashable tuple for Q-table indexing"""
        return (self.frequency_band, self.pulse_width, self.bandwidth,
                self.power_level, self.snr_level, int(self.is_tracking))
    
    def to_dict(self) -> dict:
        """Convert state to readable dictionary"""
        return {
            'frequency_band': ['low', 'mid', 'high'][self.frequency_band],
            'pulse_width': ['short', 'medium', 'long'][self.pulse_width],
            'bandwidth': ['narrow', 'medium', 'wide'][self.bandwidth],
            'power_level': ['low', 'medium', 'high'][self.power_level],
            'snr_level': ['weak', 'medium', 'strong'][self.snr_level],
            'is_tracking': self.is_tracking
        }


@dataclass
class JammingAction:
    """Jamming action with parameters"""
    technique: JammingTechnique
    jam_power_dbm: float        # Jamming power
    duration_us: float          # Jam duration
    
    def to_dict(self) -> dict:
        """Convert action to readable dictionary"""
        return {
            'technique': self.technique.name,
            'power_dbm': self.jam_power_dbm,
            'duration_us': self.duration_us
        }


@dataclass
class JammingOutcome:
    """Result of jamming action"""
    tracking_loss: bool         # Did radar lose track?
    snr_degradation_db: float   # SNR loss achieved
    range_error_m: float        # Range gate error
    velocity_error_ms: float    # Velocity gate error
    jam_effective: bool         # Was jamming effective?
    
    def calculate_reward(self, baseline_snr_db: float = 15, technique: JammingTechnique = None) -> float:
        """
        Calculate reward based on outcome
        Explainable: reward directly tied to observable metrics
        """
        reward = 0.0
        config = ConfigLoader.get_config().get("ai_agent", {}).get("rewards", {})
        
        # --- PHASE 10: REWARD SHAPING ---
        # Penalize inaction (Silence when radar is tracking)
        is_silent = technique == JammingTechnique.SILENCE
        if is_silent:
            reward += config.get("inaction_penalty", -20.0)
        else:
            # Reward engagement (any active EW engagement against a threat)
            reward += config.get("engagement_reward", 5.0)

        # Tracking loss is highest reward (primary objective)
        if self.tracking_loss:
            reward += config.get("tracking_loss", 50.0)
        
        # SNR degradation reward (secondary objective)
        snr_weight = config.get("snr_degradation_weight", 25.0)
        snr_reward = min(snr_weight, (self.snr_degradation_db / baseline_snr_db) * snr_weight)
        reward += snr_reward
        
        # Gate error rewards
        if self.range_error_m > config.get("range_error_threshold", 100.0):
            reward += config.get("range_error_reward", 10.0)
        if self.velocity_error_ms > config.get("velocity_error_threshold", 20.0):
            reward += config.get("velocity_error_reward", 10.0)
        
        # Small penalty if jamming ineffective (and not silent)
        if not self.jam_effective and not is_silent:
            reward += config.get("ineffective_penalty", -5.0)
        
        return reward


@dataclass
class DecisionExplanation:
    """Explanation for a jamming decision"""
    state: RadarState
    action: JammingAction
    q_values: Dict[int, float]  # Q-values for all actions
    chosen_action_idx: int       # Index of chosen action
    confidence: float            # Confidence (0-1) in decision
    reasoning: str              # Human-readable reasoning
    training_episodes: int       # How many episodes seen this state
    
    def to_dict(self) -> dict:
        """Convert explanation to readable format"""
        technique_names = [t.name for t in JammingTechnique]
        return {
            'state': self.state.to_dict(),
            'radar_type': self._identify_radar_type(),
            'action': self.action.to_dict(),
            'q_values': {
                technique_names[i]: float(self.q_values[i])
                for i in range(len(technique_names))
            },
            'chosen_technique': technique_names[self.chosen_action_idx],
            'confidence': f"{self.confidence:.1%}",
            'reasoning': self.reasoning,
            'training_samples': self.training_episodes
        }
    
    def _identify_radar_type(self) -> str:
        """Identify radar type from state"""
        freq_name = ['low-band', 'mid-band', 'high-band'][self.state.frequency_band]
        pw_name = ['short-pulse', 'medium-pulse', 'long-pulse'][self.state.pulse_width]
        return f"{freq_name} {pw_name} radar"


class ExplainableQAgent:
    """
    Interpretable Q-learning agent for jamming technique selection
    
    Why Q-learning instead of neural networks?
    - Q-values directly show expected reward for each action
    - Decisions are traceable to specific state-action pairs
    - No hidden layers - everything is interpretable
    - Can explain "why action X is better than Y"
    """
    
    def __init__(self, learning_rate: float = 0.1, discount_factor: float = 0.95,
                 exploration_rate: float = 0.3, exploration_decay: float = 0.995,
                 exploration_min: float = 0.05):
        """
        Initialize the Q-learning agent
        
        Args:
            learning_rate: How much to update Q-values (0-1)
            discount_factor: How much to value future rewards (0-1)
            exploration_rate: Initial probability of random action (0-1)
            exploration_decay: Decay rate for exploration over time
            exploration_min: Minimum exploration rate (Phase 10)
        """
        # Q-table: state -> action -> expected reward
        self.q_table: Dict[tuple, Dict[int, float]] = {}
        
        # Hyperparameters
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.exploration_rate = exploration_rate
        self.exploration_decay = exploration_decay
        self.exploration_min = exploration_min
        self.initial_exploration = exploration_rate
        
        # Statistics
        self.episode_count = 0
        self.state_visit_counts: Dict[tuple, int] = {}
        self.action_success_rates: Dict[int, List[bool]] = {i: [] for i in range(len(JammingTechnique))}
        self.training_history = []
    
    def _initialize_state(self, state: RadarState):
        """Initialize Q-values for a new state"""
        state_key = state.to_tuple()
        if state_key not in self.q_table:
            # Initialize Q-values from config
            config = ConfigLoader.get_config().get("ai_agent", {}).get("default_q_values", {})
            self.q_table[state_key] = {
                int(k): float(v) for k, v in config.items()
            }
            # Fallback if config misses any action
            for i in range(len(JammingTechnique)):
                if i not in self.q_table[state_key]:
                    self.q_table[state_key][i] = 20.0
            
            self.state_visit_counts[state_key] = 0
    
    def select_action(self, state: RadarState, training: bool = True) -> Tuple[JammingAction, DecisionExplanation]:
        """
        Select best jamming action using epsilon-greedy strategy
        Returns action AND explanation for why it was chosen
        
        Args:
            state: Current radar state
            training: If True, use exploration; if False, use greedy exploitation
        """
        # Emit heartbeat
        heartbeat.emit("AIAgent", "DECIDING", {"is_training": training})
        
        self._initialize_state(state)
        state_key = state.to_tuple()
        self.state_visit_counts[state_key] += 1
        
        # Get Q-values for all actions in this state
        q_values = self.q_table[state_key]
        
        if training and np.random.random() < self.exploration_rate:
            # Exploration: random action
            action_idx = np.random.randint(0, len(JammingTechnique))
            is_exploration = True
        else:
            # Exploitation: best action according to Q-table
            action_idx = max(q_values, key=q_values.get)
            is_exploration = False
        
        # Create action with appropriate parameters
        action = self._create_action(JammingTechnique(action_idx), state)
        
        # Generate explanation
        explanation = self._generate_explanation(
            state, action, q_values, action_idx, is_exploration
        )
        
        return action, explanation
    
    def _create_action(self, technique: JammingTechnique, state: RadarState) -> JammingAction:
        """Create jamming action parameters based on technique and state"""
        # Adapt jamming parameters to radar characteristics
        jam_power = 0.0 if state.power_level == 0 else (5.0 if state.power_level == 1 else 15.0)
        duration = 5.0 if state.pulse_width == 0 else (10.0 if state.pulse_width == 1 else 20.0)
        
        return JammingAction(
            technique=technique,
            jam_power_dbm=jam_power,
            duration_us=duration
        )
    
    def _generate_explanation(self, state: RadarState, action: JammingAction,
                             q_values: Dict[int, float], action_idx: int,
                             is_exploration: bool) -> DecisionExplanation:
        """Generate human-readable explanation for decision"""
        # Calculate confidence
        q_vals_list = sorted(q_values.values(), reverse=True)
        max_val = q_vals_list[0]
        second_max = q_vals_list[1] if len(q_vals_list) > 1 else 0
        confidence = (max_val - second_max) / max(abs(max_val), 1.0) if not is_exploration else 0.5
        confidence = max(0.0, min(1.0, confidence))  # Clamp to [0, 1]
        
        # Generate reasoning text
        technique_names = [t.name for t in JammingTechnique]
        if is_exploration:
            reasoning = f"Exploration: Trying {technique_names[action_idx]} to gather experience"
        else:
            # Find second best for comparison
            sorted_indices = sorted(q_values.keys(), key=lambda i: q_values[i], reverse=True)
            best_idx = sorted_indices[0]
            second_best_idx = sorted_indices[1] if len(sorted_indices) > 1 else None
            
            reasoning = f"Based on {self.state_visit_counts[state.to_tuple()]} previous encounters with similar radar: "
            if action_idx == best_idx and second_best_idx is not None:
                reasoning += f"{technique_names[action_idx]} (Q={q_values[action_idx]:.1f}) "
                reasoning += f"is the most effective, better than {technique_names[second_best_idx]} (Q={q_values[second_best_idx]:.1f})"
            else:
                reasoning += f"Choosing {technique_names[action_idx]} (Q={q_values[action_idx]:.1f})"
        
        return DecisionExplanation(
            state=state,
            action=action,
            q_values=q_values,
            chosen_action_idx=action_idx,
            confidence=confidence,
            reasoning=reasoning,
            training_episodes=self.state_visit_counts[state.to_tuple()]
        )
    
    def update(self, state: RadarState, action: JammingTechnique,
               outcome: JammingOutcome, next_state: Optional[RadarState] = None):
        """
        Update Q-values based on outcome (Q-learning update rule)
        This is where learning happens!
        """
        self._initialize_state(state)
        if next_state:
            self._initialize_state(next_state)
        
        state_key = state.to_tuple()
        action_idx = action.value  # Enum value directly
        
        # Calculate reward (Phase 10: pass technique for specialized rewards)
        reward = outcome.calculate_reward(technique=action)
        
        # Q-learning update rule
        current_q = self.q_table[state_key][action_idx]
        
        if next_state:
            next_state_key = next_state.to_tuple()
            max_next_q = max(self.q_table[next_state_key].values())
        else:
            max_next_q = 0  # Terminal state
        
        # New Q-value = current + learning_rate * (reward + gamma * max_next_q - current)
        new_q = current_q + self.learning_rate * (reward + self.discount_factor * max_next_q - current_q)
        self.q_table[state_key][action_idx] = new_q
        
        # Track success rate for this action
        self.action_success_rates[action_idx].append(outcome.jam_effective)
        
        # Decay exploration rate (Phase 10: enforce minimum)
        self.exploration_rate = max(self.exploration_min, self.exploration_rate * self.exploration_decay)
        
        # Track training
        self.episode_count += 1
        self.training_history.append({
            'episode': self.episode_count,
            'state': state.to_dict(),
            'action': action.name,
            'reward': reward,
            'new_q': new_q
        })
    
    def get_action_effectiveness(self) -> Dict[str, float]:
        """Get success rate for each jamming technique"""
        effectiveness = {}
        for i, technique in enumerate(JammingTechnique):
            successes = self.action_success_rates[i]
            if len(successes) > 0:
                effectiveness[technique.name] = sum(successes) / len(successes)
            else:
                effectiveness[technique.name] = 0.0
        return effectiveness
    
    def get_state_recommendations(self, state: RadarState, top_k: int = 3) -> List[Tuple[str, float]]:
        """Get top K recommended actions for a state"""
        self._initialize_state(state)
        state_key = state.to_tuple()
        q_values = self.q_table[state_key]
        
        # Sort by Q-value
        sorted_actions = sorted(
            [(JammingTechnique(i).name, q_values[i]) for i in range(len(JammingTechnique))],
            key=lambda x: x[1],
            reverse=True
        )
        
        return sorted_actions[:top_k]
    
    def export_knowledge(self) -> Dict:
        """Export learned knowledge for analysis and debugging"""
        technique_names = [t.name for t in JammingTechnique]
        
        # Convert Q-table to readable format
        knowledge = {
            'episodes_trained': self.episode_count,
            'exploration_rate': float(self.exploration_rate),
            'total_unique_states': len(self.q_table),
            'learning_rate': self.learning_rate,
            'discount_factor': self.discount_factor,
            'action_effectiveness': self.get_action_effectiveness(),
            'q_table_summary': {}
        }
        
        # Summary of Q-table (top states by visit count)
        sorted_states = sorted(
            self.state_visit_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        for state_key, visits in sorted_states[:20]:  # Top 20 states
            # Reconstruct state from tuple
            freq, pw, bw, pwr, snr, tracking = state_key
            state_str = f"Freq:{['L','M','H'][freq]} PW:{['S','M','L'][pw]} BW:{['N','M','W'][bw]} Pwr:{['L','M','H'][pwr]} SNR:{['W','M','S'][snr]} Track:{bool(tracking)}"
            
            q_values = {technique_names[i]: float(self.q_table[state_key][i]) for i in range(len(JammingTechnique))}
            best_action_idx = max(range(len(JammingTechnique)), key=lambda i: q_values[technique_names[i]])
            knowledge['q_table_summary'][state_str] = {
                'visits': visits,
                'q_values': q_values,
                'best_action': technique_names[best_action_idx]
            }
        
        return knowledge
    
    def save_model(self, filepath: str):
        """Save trained model to file"""
        import pickle
        with open(filepath, 'wb') as f:
            pickle.dump(self, f)
    
    def load_model(self, filepath: str):
        """Load trained model from file"""
        import pickle
        with open(filepath, 'rb') as f:
            loaded_agent = pickle.load(f)
        self.q_table = loaded_agent.q_table
        self.state_visit_counts = loaded_agent.state_visit_counts
        self.action_success_rates = loaded_agent.action_success_rates
        self.episode_count = loaded_agent.episode_count


class RadarEnvironment:
    """
    Simulated radar environment for training the jamming agent
    Provides realistic radar behaviors and attack outcomes
    """
    
    def __init__(self, seed: int = None):
        """Initialize environment"""
        if seed is not None:
            np.random.seed(seed)
        self.current_state = None
        self.episode_step = 0
        self.max_steps = 100
    
    def reset(self) -> RadarState:
        """Reset environment to new random radar scenario"""
        self.current_state = RadarState(
            frequency_band=np.random.randint(0, 3),
            pulse_width=np.random.randint(0, 3),
            bandwidth=np.random.randint(0, 3),
            power_level=np.random.randint(0, 3),
            snr_level=np.random.randint(0, 3),
            is_tracking=np.random.random() > 0.3  # 70% tracking
        )
        self.episode_step = 0
        return self.current_state
    
    def step(self, action: JammingAction) -> Tuple[JammingOutcome, RadarState, bool]:
        """
        Execute jamming action and simulate outcome
        Returns: (outcome, next_state, done)
        """
        # Simulate jamming effectiveness based on radar characteristics and action
        effectiveness = self._calculate_effectiveness(self.current_state, action)
        
        # Generate realistic outcome
        outcome = JammingOutcome(
            tracking_loss=np.random.random() < effectiveness['tracking_loss_prob'],
            snr_degradation_db=effectiveness['expected_snr_loss'] + np.random.normal(0, 2),
            range_error_m=effectiveness['expected_range_error'] + np.random.normal(0, 50),
            velocity_error_ms=effectiveness['expected_vel_error'] + np.random.normal(0, 5),
            jam_effective=effectiveness['expected_snr_loss'] > 3.0
        )
        
        # Next state: radar adapts or maintains current state
        next_state = self._generate_next_state(self.current_state, outcome)
        self.current_state = next_state
        self.episode_step += 1
        
        done = self.episode_step >= self.max_steps or outcome.tracking_loss
        
        return outcome, next_state, done
    
    def _calculate_effectiveness(self, state: RadarState, action: JammingAction) -> Dict:
        """Calculate expected effectiveness of action against this radar"""
        # Base effectiveness of each technique
        technique_effectiveness = {
            JammingTechnique.NOISE_JAM: 0.40,
            JammingTechnique.DECEPTIVE_JAM: 0.50,
            JammingTechnique.RGPO: 0.55,
            JammingTechnique.VGPO: 0.50,
            JammingTechnique.DRFM: 0.65,
            JammingTechnique.COMPOSITE: 0.75,
            JammingTechnique.SILENCE: 0.0  # Phase 10: Silence is 0 effective
        }
        
        base_eff = technique_effectiveness[action.technique]
        
        # Radar adaptation: some techniques are better against certain radars
        # Narrow bandwidth radars more vulnerable to noise jamming
        if state.bandwidth == 0:  # Narrow
            if action.technique == JammingTechnique.NOISE_JAM:
                base_eff += 0.15
        
        # High power radars better resist DRFM
        if state.power_level == 2:  # High
            if action.technique == JammingTechnique.DRFM:
                base_eff -= 0.10
        
        # Short pulse radars vulnerable to gate pull-off
        if state.pulse_width == 0:  # Short
            if action.technique in [JammingTechnique.RGPO, JammingTechnique.VGPO]:
                base_eff += 0.10
        
        # Weak SNR radars easier to jam
        snr_factor = [1.3, 1.0, 0.8][state.snr_level]
        
        # Jamming power affects effectiveness
        power_factor = 1.0 + (action.jam_power_dbm / 20.0)
        
        total_eff = base_eff * snr_factor * power_factor
        total_eff = max(0.1, min(0.95, total_eff))  # Clamp to reasonable range
        
        return {
            'tracking_loss_prob': total_eff,
            'expected_snr_loss': total_eff * 15,  # Expected SNR loss in dB
            'expected_range_error': total_eff * 300,  # Expected range error
            'expected_vel_error': total_eff * 50  # Expected velocity error
        }
    
    def _generate_next_state(self, current: RadarState, outcome: JammingOutcome) -> RadarState:
        """Generate next radar state based on outcome"""
        if outcome.tracking_loss:
            # After tracking loss, SNR may be different on re-acquisition
            return RadarState(
                frequency_band=current.frequency_band,
                pulse_width=current.pulse_width,
                bandwidth=current.bandwidth,
                power_level=current.power_level,
                snr_level=max(0, current.snr_level - 1),  # Weakened SNR temporarily
                is_tracking=False
            )
        else:
            # Radar adapts: may change some parameters
            return RadarState(
                frequency_band=(current.frequency_band + np.random.randint(-1, 2)) % 3,
                pulse_width=(current.pulse_width + np.random.randint(-1, 2)) % 3,
                bandwidth=(current.bandwidth + np.random.randint(-1, 2)) % 3,
                power_level=current.power_level,
                snr_level=current.snr_level,
                is_tracking=True
            )


if __name__ == '__main__':
    print("Jamming RL Agent - Explainable Architecture")
    print("=" * 60)
