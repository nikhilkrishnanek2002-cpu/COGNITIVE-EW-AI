"""
Training loop and evaluation framework for Jamming RL Agent
Includes visualization of learning progress and decision analysis
"""

import numpy as np
from typing import List, Dict, Tuple
from jamming_rl_agent import (
    ExplainableQAgent, RadarEnvironment, RadarState,
    JammingTechnique, JammingOutcome, DecisionExplanation
)
import json
from datetime import datetime


class JammingTrainer:
    """
    Trainer for the jamming RL agent
    Handles episode generation, learning, and performance tracking
    """
    
    def __init__(self, agent: ExplainableQAgent, environment: RadarEnvironment):
        """Initialize trainer"""
        self.agent = agent
        self.environment = environment
        self.episode_rewards = []
        self.episode_successes = []
        self.decisions_log = []
    
    def train(self, num_episodes: int = 1000, verbose: bool = True) -> List[float]:
        """
        Train agent for specified number of episodes
        
        Args:
            num_episodes: Number of training episodes
            verbose: Print progress
            
        Returns:
            List of episode rewards
        """
        for episode in range(num_episodes):
            state = self.environment.reset()
            episode_reward = 0
            episode_success = False
            
            for step in range(self.environment.max_steps):
                # Agent selects action
                action, explanation = self.agent.select_action(state, training=True)
                
                # Execute action in environment
                outcome, next_state, done = self.environment.step(action)
                
                # Agent learns from outcome
                self.agent.update(state, action.technique, outcome, next_state)
                
                episode_reward += outcome.calculate_reward(technique=action.technique)
                episode_success = episode_success or outcome.tracking_loss
                
                # Log decision
                self.decisions_log.append({
                    'episode': episode,
                    'step': step,
                    'explanation': explanation.to_dict()
                })
                
                if done:
                    break
                
                state = next_state
            
            self.episode_rewards.append(episode_reward)
            self.episode_successes.append(1.0 if episode_success else 0.0)
            
            if verbose and (episode + 1) % 100 == 0:
                avg_reward = np.mean(self.episode_rewards[-100:])
                success_rate = np.mean(self.episode_successes[-100:])
                print(f"Episode {episode + 1}/{num_episodes}: "
                      f"Avg Reward={avg_reward:.2f}, "
                      f"Success Rate={success_rate:.1%}, "
                      f"Exploration={self.agent.exploration_rate:.3f}")
        
        return self.episode_rewards
    
    def evaluate(self, num_episodes: int = 100, verbose: bool = True) -> Dict:
        """
        Evaluate agent performance without learning
        
        Args:
            num_episodes: Number of evaluation episodes
            verbose: Print progress
            
        Returns:
            Dictionary with evaluation metrics
        """
        # Save exploration rate
        original_exploration = self.agent.exploration_rate
        self.agent.exploration_rate = 0  # No exploration during evaluation
        
        eval_rewards = []
        eval_successes = []
        technique_usage = {t.name: 0 for t in JammingTechnique}
        technique_success = {t.name: 0 for t in JammingTechnique}
        
        for episode in range(num_episodes):
            state = self.environment.reset()
            episode_reward = 0
            episode_success = False
            
            for step in range(self.environment.max_steps):
                # Select best action (no exploration)
                action, _ = self.agent.select_action(state, training=False)
                
                # Execute action
                outcome, next_state, done = self.environment.step(action)
                
                episode_reward += outcome.calculate_reward(technique=action.technique)
                episode_success = episode_success or outcome.tracking_loss
                
                # Track technique usage
                technique_usage[action.technique.name] += 1
                if outcome.tracking_loss:
                    technique_success[action.technique.name] += 1
                
                if done:
                    break
                
                state = next_state
            
            eval_rewards.append(episode_reward)
            eval_successes.append(episode_success)
        
        # Restore exploration rate
        self.agent.exploration_rate = original_exploration
        
        # Calculate success rates per technique
        technique_effectiveness = {}
        for technique in JammingTechnique:
            name = technique.name
            if technique_usage[name] > 0:
                technique_effectiveness[name] = technique_success[name] / technique_usage[name]
            else:
                technique_effectiveness[name] = 0.0
        
        results = {
            'num_episodes': num_episodes,
            'avg_reward': np.mean(eval_rewards),
            'std_reward': np.std(eval_rewards),
            'success_rate': np.mean(eval_successes),
            'min_reward': np.min(eval_rewards),
            'max_reward': np.max(eval_rewards),
            'technique_usage': technique_usage,
            'technique_effectiveness': technique_effectiveness,
            'best_technique': max(technique_effectiveness, 
                                 key=technique_effectiveness.get)
        }
        
        if verbose:
            print("\n" + "=" * 60)
            print("EVALUATION RESULTS")
            print("=" * 60)
            print(f"Episodes: {num_episodes}")
            print(f"Average Reward: {results['avg_reward']:.2f} ± {results['std_reward']:.2f}")
            print(f"Success Rate: {results['success_rate']:.1%}")
            print(f"Reward Range: [{results['min_reward']:.2f}, {results['max_reward']:.2f}]")
            print(f"\nTechnique Effectiveness:")
            for technique, effectiveness in sorted(
                technique_effectiveness.items(),
                key=lambda x: x[1],
                reverse=True
            ):
                print(f"  {technique:20s}: {effectiveness:.1%} "
                      f"(used {technique_usage[technique]} times)")
        
        return results


class ExplainabilityAnalyzer:
    """
    Analyzes agent decisions and provides interpretability insights
    """
    
    def __init__(self, agent: ExplainableQAgent):
        """Initialize analyzer"""
        self.agent = agent
    
    def analyze_state(self, state: RadarState, top_k: int = 3) -> Dict:
        """
        Analyze what actions the agent recommends for a specific state
        Provides full explanation of Q-values and reasoning
        """
        recommendations = self.agent.get_state_recommendations(state, top_k=top_k)
        
        analysis = {
            'state': state.to_dict(),
            'radar_type': self._identify_radar_type(state),
            'recommendations': []
        }
        
        for rank, (technique_name, q_value) in enumerate(recommendations, 1):
            analysis['recommendations'].append({
                'rank': rank,
                'technique': technique_name,
                'q_value': float(q_value),
                'reasoning': self._explain_recommendation(state, technique_name, q_value)
            })
        
        return analysis
    
    def _identify_radar_type(self, state: RadarState) -> str:
        """Identify and describe radar type"""
        freq_names = ['VHF/UHF (<5GHz)', 'L/S Band (5-15GHz)', 'C/X Band (>15GHz)']
        pw_names = ['Short pulse (<1µs)', 'Medium pulse (1-5µs)', 'Long pulse (>5µs)']
        bw_names = ['Narrow band (<50MHz)', 'Medium band (50-200MHz)', 'Wide band (>200MHz)']
        power_names = ['Low power (<0dBm)', 'Medium power (0-10dBm)', 'High power (>10dBm)']
        
        return f"{freq_names[state.frequency_band]}, {pw_names[state.pulse_width]}, " \
               f"{bw_names[state.bandwidth]}, {power_names[state.power_level]}"
    
    def _explain_recommendation(self, state: RadarState, technique: str, q_value: float) -> str:
        """Generate explanation for why technique is recommended"""
        # Base explanations
        explanations = {
            'NOISE_JAM': 'Overwhelms radar with wideband noise',
            'DECEPTIVE_JAM': 'Confuses radar with false targets',
            'RGPO': 'Pulls range tracking gate away from target',
            'VGPO': 'Pulls velocity tracking gate away from target',
            'DRFM': 'Replays recorded radar pulses with modifications',
            'COMPOSITE': 'Combines multiple techniques for maximum effect'
        }
        
        explanation = explanations.get(technique, 'Unknown technique')
        
        # Add state-specific insights
        if state.bandwidth == 0:  # Narrow bandwidth
            if technique == 'NOISE_JAM':
                explanation += ' - highly effective against narrow bandwidth'
        
        if state.power_level == 0:  # Low power
            explanation += ' - radar is weak, easier to overcome'
        
        if state.snr_level == 2:  # Strong SNR
            explanation += ' - radar is strong, need strong technique'
        
        explanation += f' (expected reward: {q_value:.1f}/100)'
        
        return explanation
    
    def get_learning_insights(self) -> Dict:
        """
        Analyze what the agent has learned overall
        """
        knowledge = self.agent.export_knowledge()
        
        insights = {
            'total_states_learned': knowledge['total_unique_states'],
            'training_episodes': knowledge['episodes_trained'],
            'current_exploration_rate': float(knowledge['exploration_rate']),
            'technique_performance': knowledge['action_effectiveness'],
            'best_overall_technique': max(knowledge['action_effectiveness'],
                                         key=knowledge['action_effectiveness'].get),
            'key_state_recommendations': knowledge['q_table_summary']
        }
        
        return insights
    
    def print_insights(self):
        """Print human-readable learning insights"""
        insights = self.get_learning_insights()
        
        print("\n" + "=" * 60)
        print("LEARNING INSIGHTS - What the Agent Has Learned")
        print("=" * 60)
        print(f"Training Episodes: {insights['training_episodes']}")
        print(f"Unique States Encountered: {insights['total_states_learned']}")
        print(f"Current Exploration Rate: {insights['current_exploration_rate']:.1%}")
        print(f"\nOverall Technique Performance:")
        
        for technique, performance in sorted(insights['technique_performance'].items(),
                                            key=lambda x: x[1], reverse=True):
            stars = "★" * int(performance * 5)
            print(f"  {technique:20s}: {performance:.1%} effective {stars}")
        
        print(f"\nBest Overall Technique: {insights['best_overall_technique']}")
        print(f"\nTop Recommended Radar Scenarios:")
        
        for state_desc, state_info in list(insights['key_state_recommendations'].items())[:5]:
            print(f"\n  Scenario: {state_desc}")
            print(f"    Seen: {state_info['visits']} times")
            print(f"    Best Action: {state_info['best_action']}")
            q_vals = sorted(state_info['q_values'].items(),
                          key=lambda x: x[1], reverse=True)[:3]
            for technique, q_val in q_vals:
                print(f"      - {technique}: {q_val:.1f}")


class DecisionTracer:
    """
    Traces and explains a series of agent decisions
    Useful for understanding agent behavior in realistic scenarios
    """
    
    def __init__(self, agent: ExplainableQAgent, environment: RadarEnvironment):
        """Initialize tracer"""
        self.agent = agent
        self.environment = environment
    
    def trace_scenario(self, num_steps: int = 10, verbose: bool = True) -> List[Dict]:
        """
        Trace agent decisions through a scenario
        Shows state, action selection, outcome, and reasoning
        """
        decisions = []
        state = self.environment.reset()
        
        print("\n" + "=" * 80)
        print("DECISION TRACE - Following Agent Through Scenario")
        print("=" * 80)
        
        for step in range(num_steps):
            # Get decision
            action, explanation = self.agent.select_action(state, training=False)
            
            # Execute
            outcome, next_state, done = self.environment.step(action)
            
            # Record
            decision_record = {
                'step': step,
                'state': state.to_dict(),
                'action': action.to_dict(),
                'explanation': explanation.to_dict(),
                'outcome': {
                    'tracking_loss': outcome.tracking_loss,
                    'snr_degradation_db': float(outcome.snr_degradation_db),
                    'range_error_m': float(outcome.range_error_m),
                    'velocity_error_ms': float(outcome.velocity_error_ms),
                    'reward': float(outcome.calculate_reward(technique=action.technique))
                }
            }
            decisions.append(decision_record)
            
            if verbose:
                print(f"\nStep {step + 1}:")
                print(f"  Radar: {explanation._identify_radar_type()}")
                print(f"  Radar State: {state.to_dict()}")
                print(f"  Agent Selected: {action.technique.name}")
                print(f"  Power: {action.jam_power_dbm} dBm, Duration: {action.duration_us} µs")
                print(f"  Reasoning: {explanation.reasoning}")
                print(f"  Confidence: {explanation.confidence:.1%}")
                print(f"  Outcome: ", end="")
                if outcome.tracking_loss:
                    print("✓ TRACKING LOST", end="")
                print(f"  SNR Loss: {outcome.snr_degradation_db:.1f} dB  "
                      f"Reward: {outcome.calculate_reward():.1f}")
            
            if done:
                if verbose:
                    print(f"\n  Scenario ended - target tracking lost!")
                break
            
            state = next_state
        
        return decisions


def demonstrate_agent():
    """Demonstrate the RL agent in action"""
    print("=" * 80)
    print("EXPLAINABLE RL AGENT FOR JAMMING TECHNIQUE SELECTION")
    print("=" * 80)
    print("\nWhy this agent is NOT a black box:")
    print("1. Q-values directly show expected reward for each action")
    print("2. Decisions traced back to state-action pairs")
    print("3. Recommendations include human-readable reasoning")
    print("4. No hidden layers - everything is interpretable")
    print("5. Can explain why action X is better than Y")
    print("\n" + "=" * 80)
    
    # Create agent and environment
    agent = ExplainableQAgent(learning_rate=0.1, discount_factor=0.95)
    environment = RadarEnvironment(seed=42)
    
    # Create trainer
    trainer = JammingTrainer(agent, environment)
    
    # Phase 1: Training
    print("\nPHASE 1: TRAINING AGENT")
    print("-" * 80)
    rewards = trainer.train(num_episodes=500, verbose=True)
    
    # Phase 2: Analysis
    print("\n\nPHASE 2: LEARNING INSIGHTS")
    print("-" * 80)
    analyzer = ExplainabilityAnalyzer(agent)
    # The analyzer uses agent.export_knowledge() which I just fixed
    analyzer.print_insights()
    
    # Phase 3: Evaluation
    print("\n\nPHASE 3: EVALUATION")
    print("-" * 80)
    results = trainer.evaluate(num_episodes=100, verbose=True)
    
    # Phase 4: Decision Tracing
    print("\n\nPHASE 4: DECISION TRACING")
    print("-" * 80)
    tracer = DecisionTracer(agent, environment)
    decisions = tracer.trace_scenario(num_steps=5, verbose=True)
    
    # Phase 5: Analyze Specific State
    print("\n\nPHASE 5: STATE ANALYSIS")
    print("-" * 80)
    test_state = RadarState(
        frequency_band=2,  # High frequency
        pulse_width=0,     # Short pulse
        bandwidth=2,       # Wide bandwidth
        power_level=2,     # High power
        snr_level=2,       # Strong SNR
        is_tracking=True   # Currently tracking
    )
    
    print(f"\nAnalyzing recommendations for: {test_state.to_dict()}")
    state_analysis = analyzer.analyze_state(test_state, top_k=3)
    
    print("\nRecommendations (ranked by Q-value):")
    for rec in state_analysis['recommendations']:
        print(f"\n  #{rec['rank']}: {rec['technique']} (Q={rec['q_value']:.1f})")
        print(f"      {rec['reasoning']}")
    
    # Phase 6: Export knowledge
    print("\n\nPHASE 6: KNOWLEDGE EXPORT")
    print("-" * 80)
    knowledge = agent.export_knowledge()
    print(f"\nAgent has learned from {knowledge['episodes_trained']} episodes")
    print(f"Discovered {knowledge['total_unique_states']} unique radar scenarios")
    print(f"Learning parameters: α={knowledge['learning_rate']}, γ={knowledge['discount_factor']}")
    
    # Save model
    print("\n\nSaving trained model...")
    agent.save_model('jamming_agent_trained.pkl')
    print("✓ Model saved to jamming_agent_trained.pkl")
    
    return agent, results


if __name__ == '__main__':
    agent, results = demonstrate_agent()
