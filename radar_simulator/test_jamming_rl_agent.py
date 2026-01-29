"""
Tests for Explainable RL Agent
Ensures learning correctness, explainability, and reproducibility
"""

import pytest
import numpy as np
from jamming_rl_agent import (
    ExplainableQAgent, RadarEnvironment, RadarState,
    JammingTechnique, JammingOutcome, JammingAction,
    DecisionExplanation
)
from jamming_trainer import JammingTrainer, ExplainabilityAnalyzer, DecisionTracer


class TestRadarState:
    """Test radar state representation"""
    
    def test_state_creation(self):
        """Test radar state creation"""
        state = RadarState(
            frequency_band=1,
            pulse_width=2,
            bandwidth=0,
            power_level=1,
            snr_level=2,
            is_tracking=True
        )
        
        assert state.frequency_band == 1
        assert state.pulse_width == 2
        assert state.bandwidth == 0
        assert state.is_tracking == True
    
    def test_state_to_tuple(self):
        """Test state conversion to hashable tuple"""
        state = RadarState(1, 2, 0, 1, 2, True)
        state_tuple = state.to_tuple()
        
        assert isinstance(state_tuple, tuple)
        assert len(state_tuple) == 6
        assert state_tuple == (1, 2, 0, 1, 2, 1)
    
    def test_state_to_dict(self):
        """Test state conversion to readable dict"""
        state = RadarState(0, 1, 2, 1, 0, False)
        state_dict = state.to_dict()
        
        assert state_dict['frequency_band'] == 'low'
        assert state_dict['pulse_width'] == 'medium'
        assert state_dict['bandwidth'] == 'wide'
        assert state_dict['is_tracking'] == False


class TestJammingOutcome:
    """Test jamming outcome and reward calculation"""
    
    def test_outcome_creation(self):
        """Test outcome creation"""
        outcome = JammingOutcome(
            tracking_loss=True,
            snr_degradation_db=10.0,
            range_error_m=200.0,
            velocity_error_ms=30.0,
            jam_effective=True
        )
        
        assert outcome.tracking_loss == True
        assert outcome.snr_degradation_db == 10.0
    
    def test_reward_calculation(self):
        """Test reward calculation"""
        # Best case: tracking loss
        outcome_best = JammingOutcome(
            tracking_loss=True,
            snr_degradation_db=20.0,
            range_error_m=500.0,
            velocity_error_ms=100.0,
            jam_effective=True
        )
        reward_best = outcome_best.calculate_reward()
        assert reward_best > 50.0  # Tracking loss alone
        
        # Worst case: no effect
        outcome_worst = JammingOutcome(
            tracking_loss=False,
            snr_degradation_db=0.0,
            range_error_m=0.0,
            velocity_error_ms=0.0,
            jam_effective=False
        )
        reward_worst = outcome_worst.calculate_reward()
        assert reward_worst < 0  # Penalty


class TestExplainableQAgent:
    """Test Q-learning agent"""
    
    def setup_method(self):
        """Setup test agent"""
        self.agent = ExplainableQAgent(
            learning_rate=0.1,
            discount_factor=0.95,
            exploration_rate=0.3
        )
    
    def test_agent_initialization(self):
        """Test agent initialization"""
        assert self.agent.learning_rate == 0.1
        assert self.agent.discount_factor == 0.95
        assert self.agent.exploration_rate == 0.3
        assert len(self.agent.q_table) == 0
    
    def test_state_initialization(self):
        """Test Q-table initialization for new state"""
        state = RadarState(0, 1, 2, 1, 0, False)
        self.agent._initialize_state(state)
        
        state_key = state.to_tuple()
        assert state_key in self.agent.q_table
        assert len(self.agent.q_table[state_key]) == 6  # 6 techniques
    
    def test_action_selection(self):
        """Test action selection"""
        state = RadarState(1, 1, 1, 1, 1, True)
        action, explanation = self.agent.select_action(state, training=False)
        
        assert isinstance(action, JammingAction)
        assert isinstance(explanation, DecisionExplanation)
        assert action.technique in JammingTechnique
    
    def test_q_learning_update(self):
        """Test Q-learning update rule"""
        state = RadarState(0, 0, 0, 0, 0, False)
        next_state = RadarState(1, 1, 1, 1, 1, True)
        
        # Initialize states
        self.agent._initialize_state(state)
        self.agent._initialize_state(next_state)
        
        # Get initial Q-value
        state_key = state.to_tuple()
        technique = JammingTechnique.NOISE_JAM
        initial_q = self.agent.q_table[state_key][technique.value]
        
        # Create positive outcome
        outcome = JammingOutcome(
            tracking_loss=True,
            snr_degradation_db=15.0,
            range_error_m=300.0,
            velocity_error_ms=50.0,
            jam_effective=True
        )
        
        # Update
        self.agent.update(state, technique, outcome, next_state)
        
        # Check Q-value changed
        new_q = self.agent.q_table[state_key][technique.value]
        assert new_q > initial_q  # Should increase with positive reward
    
    def test_exploration_decay(self):
        """Test exploration rate decay"""
        initial_exploration = self.agent.exploration_rate
        state = RadarState(0, 0, 0, 0, 0, False)
        outcome = JammingOutcome(False, 0, 0, 0, False)
        
        # Perform multiple updates
        for _ in range(10):
            action, _ = self.agent.select_action(state, training=True)
            self.agent.update(state, action.technique, outcome)
        
        # Exploration rate should decrease
        assert self.agent.exploration_rate < initial_exploration
    
    def test_get_action_effectiveness(self):
        """Test action effectiveness calculation"""
        state = RadarState(0, 0, 0, 0, 0, False)
        
        # Perform some updates with different techniques
        for technique in JammingTechnique:
            outcome = JammingOutcome(True, 10, 100, 20, True)
            self.agent.update(state, technique, outcome)
        
        effectiveness = self.agent.get_action_effectiveness()
        
        assert len(effectiveness) == 6
        assert all(0 <= v <= 1 for v in effectiveness.values())
    
    def test_state_recommendations(self):
        """Test state recommendations"""
        state = RadarState(1, 1, 1, 1, 1, True)
        
        # Get recommendations
        recommendations = self.agent.get_state_recommendations(state, top_k=3)
        
        assert len(recommendations) <= 3
        assert all(isinstance(name, str) and isinstance(q, float) 
                  for name, q in recommendations)


class TestRadarEnvironment:
    """Test radar environment simulation"""
    
    def setup_method(self):
        """Setup test environment"""
        self.env = RadarEnvironment(seed=42)
    
    def test_environment_reset(self):
        """Test environment reset"""
        state = self.env.reset()
        
        assert isinstance(state, RadarState)
        assert 0 <= state.frequency_band < 3
        assert 0 <= state.pulse_width < 3
        assert 0 <= state.bandwidth < 3
        assert state.is_tracking in [True, False]
    
    def test_environment_step(self):
        """Test environment step"""
        state = self.env.reset()
        
        action = JammingAction(
            technique=JammingTechnique.NOISE_JAM,
            jam_power_dbm=-10,
            duration_us=10
        )
        
        outcome, next_state, done = self.env.step(action)
        
        assert isinstance(outcome, JammingOutcome)
        assert isinstance(next_state, RadarState)
        assert isinstance(done, bool)
    
    def test_effectiveness_calculation(self):
        """Test jamming effectiveness calculation"""
        state = RadarState(0, 0, 0, 0, 0, True)
        action = JammingAction(JammingTechnique.COMPOSITE, 10, 10)
        
        effectiveness = self.env._calculate_effectiveness(state, action)
        
        assert 'tracking_loss_prob' in effectiveness
        assert 'expected_snr_loss' in effectiveness
        assert 0 <= effectiveness['tracking_loss_prob'] <= 1


class TestDecisionExplanation:
    """Test decision explanation and interpretability"""
    
    def test_explanation_creation(self):
        """Test decision explanation creation"""
        state = RadarState(1, 1, 1, 1, 1, True)
        action = JammingAction(JammingTechnique.DRFM, -10, 10)
        q_values = {i: 20.0 + i*5 for i in range(6)}
        
        explanation = DecisionExplanation(
            state=state,
            action=action,
            q_values=q_values,
            chosen_action_idx=5,
            confidence=0.85,
            reasoning="Test explanation",
            training_episodes=100
        )
        
        assert explanation.confidence == 0.85
        assert explanation.training_episodes == 100
    
    def test_explanation_to_dict(self):
        """Test explanation conversion to readable dict"""
        state = RadarState(0, 1, 2, 1, 0, True)
        action = JammingAction(JammingTechnique.RGPO, 0, 5)
        q_values = {i: float(i * 10) for i in range(6)}
        
        explanation = DecisionExplanation(
            state=state,
            action=action,
            q_values=q_values,
            chosen_action_idx=2,
            confidence=0.75,
            reasoning="Test",
            training_episodes=50
        )
        
        explanation_dict = explanation.to_dict()
        
        assert 'state' in explanation_dict
        assert 'action' in explanation_dict
        assert 'q_values' in explanation_dict
        assert 'confidence' in explanation_dict
        assert explanation_dict['chosen_technique'] == 'RGPO'


class TestJammingTrainer:
    """Test training framework"""
    
    def setup_method(self):
        """Setup trainer"""
        self.agent = ExplainableQAgent()
        self.env = RadarEnvironment(seed=42)
        self.trainer = JammingTrainer(self.agent, self.env)
    
    def test_trainer_initialization(self):
        """Test trainer initialization"""
        assert self.trainer.agent == self.agent
        assert self.trainer.environment == self.env
        assert len(self.trainer.episode_rewards) == 0
    
    def test_short_training(self):
        """Test training loop"""
        rewards = self.trainer.train(num_episodes=10, verbose=False)
        
        assert len(rewards) == 10
        assert all(isinstance(r, (int, float)) for r in rewards)
        assert self.agent.episode_count >= 10  # At least 10 updates
    
    def test_evaluation(self):
        """Test evaluation"""
        # Train briefly first
        self.trainer.train(num_episodes=50, verbose=False)
        
        # Evaluate
        results = self.trainer.evaluate(num_episodes=20, verbose=False)
        
        assert 'avg_reward' in results
        assert 'success_rate' in results
        assert 'best_technique' in results
        assert 0 <= results['success_rate'] <= 1


class TestExplainabilityAnalyzer:
    """Test explainability analysis"""
    
    def setup_method(self):
        """Setup analyzer"""
        self.agent = ExplainableQAgent()
        self.env = RadarEnvironment(seed=42)
        
        # Train briefly
        trainer = JammingTrainer(self.agent, self.env)
        trainer.train(num_episodes=50, verbose=False)
        
        self.analyzer = ExplainabilityAnalyzer(self.agent)
    
    def test_state_analysis(self):
        """Test state analysis"""
        state = RadarState(1, 1, 1, 1, 1, True)
        analysis = self.analyzer.analyze_state(state, top_k=3)
        
        assert 'state' in analysis
        assert 'radar_type' in analysis
        assert 'recommendations' in analysis
        assert len(analysis['recommendations']) <= 3
    
    def test_learning_insights(self):
        """Test learning insights"""
        insights = self.analyzer.get_learning_insights()
        
        assert 'total_states_learned' in insights
        assert 'training_episodes' in insights
        assert 'technique_performance' in insights
        assert 'best_overall_technique' in insights


class TestDecisionTracer:
    """Test decision tracing"""
    
    def setup_method(self):
        """Setup tracer"""
        self.agent = ExplainableQAgent()
        self.env = RadarEnvironment(seed=42)
        
        # Train briefly
        trainer = JammingTrainer(self.agent, self.env)
        trainer.train(num_episodes=50, verbose=False)
        
        self.tracer = DecisionTracer(self.agent, self.env)
    
    def test_scenario_tracing(self):
        """Test scenario tracing"""
        decisions = self.tracer.trace_scenario(num_steps=5, verbose=False)
        
        assert len(decisions) > 0
        assert all('step' in d for d in decisions)
        assert all('state' in d for d in decisions)
        assert all('action' in d for d in decisions)
        assert all('outcome' in d for d in decisions)


class TestInterpretability:
    """Test that agent is truly interpretable (not black-box)"""
    
    def test_q_values_are_interpretable(self):
        """Test that Q-values directly relate to outcomes"""
        agent = ExplainableQAgent()
        env = RadarEnvironment(seed=42)
        
        state = RadarState(0, 0, 0, 0, 0, False)
        agent._initialize_state(state)
        
        # Each Q-value represents expected reward
        state_key = state.to_tuple()
        q_values = agent.q_table[state_key]
        
        # All Q-values should be positive initial estimates
        assert all(q > 0 for q in q_values.values())
    
    def test_decisions_are_traceable(self):
        """Test that decisions can be traced to specific states"""
        agent = ExplainableQAgent()
        env = RadarEnvironment(seed=42)
        trainer = JammingTrainer(agent, env)
        
        # Train
        trainer.train(num_episodes=20, verbose=False)
        
        # Make decision
        state = RadarState(1, 1, 1, 1, 1, True)
        action, explanation = agent.select_action(state, training=False)
        
        # Verify traceability
        assert explanation.state == state
        assert explanation.action == action
        assert explanation.reasoning is not None
        assert len(explanation.reasoning) > 0
    
    def test_no_hidden_layers(self):
        """Test that there are no hidden neural network layers"""
        agent = ExplainableQAgent()
        
        # Q-table is simple dictionary
        assert isinstance(agent.q_table, dict)
        
        # No neural network attributes
        assert not hasattr(agent, 'model')
        assert not hasattr(agent, 'neural_net')
        assert not hasattr(agent, 'weights')
        assert not hasattr(agent, 'layers')


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
