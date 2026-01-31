"""
Tactical Dashboard for Explainable EW System
Human-in-the-loop control with real-time AI explanations
"""

from dataclasses import dataclass, asdict, field
from typing import List, Dict, Optional, Tuple
from enum import Enum
from datetime import datetime
import json
import warnings
from heartbeat import heartbeat
from config_utils import ConfigLoader
from jamming_rl_agent import (
    ExplainableQAgent, 
    RadarEnvironment, 
    JammingTechnique,
    DecisionExplanation,
    RadarState
)


class ThreatLevel(Enum):
    """Radar threat classification"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DecisionStatus(Enum):
    """Decision approval status"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"
    EXECUTED = "executed"


@dataclass
class RadarDetection:
    """Represents a detected radar"""
    detection_id: str
    timestamp: str
    frequency_band: str
    pulse_width: str
    bandwidth: str
    power_level: str
    snr_level: str
    is_tracking: bool
    threat_level: str
    confidence: float  # Detection confidence (0-100%)
    
    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AIRecommendation:
    """AI recommendation for jamming action"""
    recommendation_id: str
    detection_id: str
    timestamp: str
    recommended_technique: str
    confidence: float  # AI confidence (0-100%)
    q_values: Dict[str, float]  # Q-value per technique
    reasoning: str
    alternative_actions: List[Tuple[str, float]] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        data = asdict(self)
        data['alternative_actions'] = [
            {'technique': t, 'q_value': q} 
            for t, q in self.alternative_actions
        ]
        return data


@dataclass
class ExecutedAction:
    """Record of executed jamming action"""
    action_id: str
    detection_id: str
    recommendation_id: str
    timestamp: str
    technique: str
    power_dbm: float
    duration_us: float
    approved_by: str  # "SYSTEM", "HUMAN", or username
    approval_timestamp: Optional[str]
    status: str  # "PENDING", "EXECUTING", "COMPLETED", "FAILED"
    effectiveness: Optional[float] = None  # 0-100% if available
    
    def to_dict(self) -> dict:
        return asdict(self)


class TacticalDashboard:
    """
    Human-in-the-loop tactical dashboard for EW operations
    
    Features:
    - Real-time radar detection display
    - AI recommendations with confidence scores
    - Full decision explanations (Q-values, reasoning)
    - Human approval workflow
    - Action execution tracking
    - Effectiveness monitoring
    """
    
    def __init__(
        self,
        agent: ExplainableQAgent,
        environment: RadarEnvironment,
        auto_approve_threshold: float = 80.0,
        max_detections: int = 50
    ):
        """
        Initialize tactical dashboard
        
        Args:
            agent: ExplainableQAgent for decision making
            environment: RadarEnvironment for simulation
            auto_approve_threshold: Confidence % for auto-approval (0-100)
            max_detections: Maximum detections to track
        """
        self.agent = agent
        self.environment = environment
        self.auto_approve_threshold = auto_approve_threshold
        self.max_detections = max_detections
        
        # Register dashboard as a heartbeat listener
        heartbeat.register_listener(self._handle_heartbeat)
        
        # Detection and decision tracking
        self.detections: Dict[str, RadarDetection] = {}
        self.recommendations: Dict[str, AIRecommendation] = {}
        self.actions: Dict[str, ExecutedAction] = {}
        
        # Timeline
        self.event_log: List[Dict] = []
        self.detection_counter = 0
        self.recommendation_counter = 0
        self.action_counter = 0
        self.current_tick = 0
    
    def log_event(self, event_type: str, details: Dict):
        """Log event to timeline"""
        event = {
            'timestamp': datetime.now().isoformat(),
            'type': event_type,
            'details': details
        }
        self.event_log.append(event)
        
        # Keep only recent events
        if len(self.event_log) > 100:
            self.event_log = self.event_log[-100:]
    
    def add_radar_detection(
        self,
        frequency_band: str,
        pulse_width: str,
        bandwidth: str,
        power_level: str,
        snr_level: str,
        is_tracking: bool,
        detection_confidence: float = 95.0
    ) -> RadarDetection:
        """
        Record new radar detection
        """
        # --- INPUT VALIDATION SAFEGUARDS ---
        valid_bands = ["LOW", "MEDIUM", "HIGH"]
        if frequency_band not in valid_bands:
            warnings.warn(f"Invalid frequency band '{frequency_band}'. Defaulting to MEDIUM.")
            frequency_band = "MEDIUM"
        
        valid_levels = ["LOW", "MEDIUM", "HIGH", "WEAK", "STRONG"] # Combined for simplicity
        if any(v not in valid_levels for v in [power_level, snr_level]):
            warnings.warn("Invalid signal levels detected. Potential sensor glitch.")
        # -----------------------------------
        
        self.detection_counter += 1
        detection_id = f"DET-{self.detection_counter:06d}"
        
        # Determine threat level
        threat_level = self._calculate_threat_level(
            frequency_band, power_level, snr_level, is_tracking
        )
        
        detection = RadarDetection(
            detection_id=detection_id,
            timestamp=datetime.now().isoformat(),
            frequency_band=frequency_band,
            pulse_width=pulse_width,
            bandwidth=bandwidth,
            power_level=power_level,
            snr_level=snr_level,
            is_tracking=is_tracking,
            threat_level=threat_level,
            confidence=detection_confidence
        )
        
        self.detections[detection_id] = detection
        
        # Trim to max detections
        if len(self.detections) > self.max_detections:
            oldest_id = min(self.detections.keys())
            del self.detections[oldest_id]
        
        self.log_event('radar_detection', {
            'detection_id': detection_id,
            'threat_level': threat_level,
            'is_tracking': is_tracking
        })
        
        return detection
    
    def get_ai_recommendation(
        self,
        detection: RadarDetection,
        explain: bool = True
    ) -> AIRecommendation:
        """
        Get AI recommendation for detected radar
        
        Args:
            detection: RadarDetection object
            explain: Whether to include full explanation
            
        Returns:
            AIRecommendation object
        """
        self.recommendation_counter += 1
        recommendation_id = f"REC-{self.recommendation_counter:06d}"
        
        # Get radar state object for agent
        radar_state = self._get_radar_state(detection)
        
        # Get recommendation from agent
        action, explanation = self.agent.select_action(radar_state)
        technique_name = action.technique.name
        
        # Get top alternatives
        recommendations = self.agent.get_state_recommendations(
            radar_state, 
            top_k=5
        )
        
        alternative_actions = [
            (str(rec[0]), float(rec[1])) 
            for rec in recommendations[1:]  # Skip top choice
        ]
        
        recommendation = AIRecommendation(
            recommendation_id=recommendation_id,
            detection_id=detection.detection_id,
            timestamp=datetime.now().isoformat(),
            recommended_technique=technique_name,
            confidence=explanation.confidence if explanation else 0.0,
            q_values={
                str(t): float(q) 
                for t, q in explanation.q_values.items()
            } if explanation else {},
            reasoning=explanation.reasoning if explanation else "",
            alternative_actions=alternative_actions
        )
        
        self.recommendations[recommendation_id] = recommendation
        
        self.log_event('ai_recommendation', {
            'recommendation_id': recommendation_id,
            'detection_id': detection.detection_id,
            'technique': technique_name,
            'confidence': recommendation.confidence,
            'auto_approve_eligible': recommendation.confidence >= self.auto_approve_threshold
        })
        
        return recommendation
    
    def approve_action(
        self,
        recommendation_id: str,
        approver: str = "HUMAN",
        override_technique: Optional[str] = None
    ) -> Optional[ExecutedAction]:
        """
        Approve and execute recommended action
        
        Args:
            recommendation_id: ID of recommendation to approve
            approver: Who approved (username or "SYSTEM")
            override_technique: Override recommendation with different technique
            
        Returns:
            ExecutedAction object
        """
        if recommendation_id not in self.recommendations:
            return None
        
        rec = self.recommendations[recommendation_id]
        detection = self.detections[rec.detection_id]
        
        self.action_counter += 1
        action_id = f"ACT-{self.action_counter:06d}"
        
        # Determine power and duration based on threat level
        power_dbm = self._get_power_for_threat(detection.threat_level)
        duration_us = self._get_duration_for_threat(detection.threat_level)
        
        # Use override or recommendation
        technique = override_technique or rec.recommended_technique
        
        action = ExecutedAction(
            action_id=action_id,
            detection_id=detection.detection_id,
            recommendation_id=recommendation_id,
            timestamp=datetime.now().isoformat(),
            technique=technique,
            power_dbm=power_dbm,
            duration_us=duration_us,
            approved_by=approver,
            approval_timestamp=datetime.now().isoformat(),
            status="EXECUTING"
        )
        
        self.actions[action_id] = action
        
        self.log_event('action_approved', {
            'action_id': action_id,
            'approver': approver,
            'override': override_technique is not None,
            'technique': technique
        })
        
        return action
    
    def reject_action(self, recommendation_id: str, reason: str = "") -> bool:
        """
        Reject AI recommendation
        
        Args:
            recommendation_id: ID of recommendation to reject
            reason: Reason for rejection
            
        Returns:
            True if successfully rejected
        """
        if recommendation_id not in self.recommendations:
            return False
        
        rec = self.recommendations[recommendation_id]
        self.log_event('action_rejected', {
            'recommendation_id': recommendation_id,
            'reason': reason,
            'recommended_technique': rec.recommended_technique
        })
        
        return True
    
    def auto_approve_actions(self) -> List[ExecutedAction]:
        """
        Auto-approve actions above confidence threshold
        
        Returns:
            List of ExecutedAction objects for auto-approved recommendations
        """
        executed_actions = []
        
        for rec_id, rec in self.recommendations.items():
            # Skip if already acted on
            already_acted = any(
                a.recommendation_id == rec_id 
                for a in self.actions.values()
            )
            
            if already_acted:
                continue
            
            # Auto-approve if confident enough
            if rec.confidence >= self.auto_approve_threshold:
                action = self.approve_action(rec_id, approver="SYSTEM")
                if action:
                    executed_actions.append(action)
                    action.status = "EXECUTING"
        
        return executed_actions
    
    def complete_action(
        self,
        action_id: str,
        effectiveness: float = 0.0
    ) -> bool:
        """
        Mark action as completed with measured effectiveness
        
        Args:
            action_id: ID of action
            effectiveness: Effectiveness score (0-100%)
            
        Returns:
            True if successfully completed
        """
        if action_id not in self.actions:
            return False
        
        action = self.actions[action_id]
        action.status = "COMPLETED"
        action.effectiveness = effectiveness
        
        self.log_event('action_completed', {
            'action_id': action_id,
            'effectiveness': effectiveness,
            'technique': action.technique
        })
        
        return True
    
    def emergency_disengage(self) -> int:
        """
        Emergency Stop: Immediately stop all executing actions
        
        Returns:
            Number of actions stopped
        """
        stopped_count = 0
        
        # Stop all executing actions
        for action in self.actions.values():
            if action.status == "EXECUTING":
                action.status = "STOPPED_EMERGENCY"
                action.effectiveness = 0.0
                stopped_count += 1
        
        # Log the emergency event
        self.log_event('emergency_disengage', {
            'actions_stopped': stopped_count,
            'timestamp': datetime.now().isoformat()
        })
        heartbeat.emit("TacticalDashboard", "EMERGENCY_STOP", {"stopped_count": stopped_count})
        
        return stopped_count

    def guarantee_ew_activation(self) -> List[ExecutedAction]:
        """
        Ensure at least one EW technique is active if radars are detected.
        Fills the gap between detection and manual/AI approval.
        """
        new_actions = []
        if not self.detections:
            return new_actions

        # Check if we already have any active EW
        any_active = any(a.status == "EXECUTING" for a in self.actions.values())
        
        if not any_active:
            # If no active EW, pick the highest threat detection and activate "Safe Default"
            highest_threat_det = None
            max_threat_score = -1
            
            threat_scores = {"critical": 4, "high": 3, "medium": 2, "low": 1}
            
            for det in self.detections.values():
                score = threat_scores.get(det.threat_level, 0)
                if score > max_threat_score:
                    max_threat_score = score
                    highest_threat_det = det
            
            if highest_threat_det:
                # Force a "Safe Default" action: Wideband Noise Jamming
                # This ensures the pipeline is never empty while threats exist
                self.action_counter += 1
                action_id = f"ACT-{self.action_counter:06d}-AUTO"
                
                power_dbm = self._get_power_for_threat(highest_threat_det.threat_level)
                duration_us = self._get_duration_for_threat(highest_threat_det.threat_level)
                
                action = ExecutedAction(
                    action_id=action_id,
                    detection_id=highest_threat_det.detection_id,
                    recommendation_id="GUARANTEED_AUTO",
                    timestamp=datetime.now().isoformat(),
                    technique="Noise Jamming", # Safe default
                    power_dbm=power_dbm,
                    duration_us=duration_us,
                    approved_by="SYSTEM_GUARANTEE",
                    approval_timestamp=datetime.now().isoformat(),
                    status="EXECUTING"
                )
                
                self.actions[action_id] = action
                new_actions.append(action)
                
                heartbeat.emit("TacticalDashboard", "GUARANTEED_ACTIVATION", {
                    "detection_id": highest_threat_det.detection_id,
                    "technique": "Noise Jamming"
                })
                
        return new_actions
    
    def get_dashboard_state(self) -> Dict:
        """
        Get current dashboard state for UI rendering
        
        Returns:
            Dictionary with all dashboard data
        """
        # Categorize detections
        pending_detections = []
        recommended_actions = []
        pending_approval = []
        executed_actions = []
        
        for detection_id, detection in self.detections.items():
            detection_dict = detection.to_dict()
            
            # Find related recommendation
            related_rec = None
            for rec in self.recommendations.values():
                if rec.detection_id == detection_id:
                    related_rec = rec
                    break
            
            # Find related action
            related_action = None
            for action in self.actions.values():
                if action.detection_id == detection_id:
                    related_action = action
                    break
            
            if related_action:
                if related_action.status == "COMPLETED":
                    executed_actions.append({
                        'detection': detection_dict,
                        'action': related_action.to_dict(),
                        'recommendation': related_rec.to_dict() if related_rec else None
                    })
                else:
                    pending_approval.append({
                        'detection': detection_dict,
                        'action': related_action.to_dict(),
                        'recommendation': related_rec.to_dict() if related_rec else None
                    })
            elif related_rec:
                recommended_actions.append({
                    'detection': detection_dict,
                    'recommendation': related_rec.to_dict()
                })
            else:
                pending_detections.append(detection_dict)
        
        # Statistics
        stats = {
            'total_detections': len(self.detections),
            'total_recommendations': len(self.recommendations),
            'total_actions': len(self.actions),
            'threat_levels': self._count_threat_levels(),
            'technique_usage': self._count_technique_usage(),
            'average_confidence': self._calculate_average_confidence(),
            'auto_approve_threshold': self.auto_approve_threshold,
            'tick': self.current_tick
        }
        
        return {
            'timestamp': datetime.now().isoformat(),
            'statistics': stats,
            'pending_detections': pending_detections,
            'recommended_actions': recommended_actions,
            'pending_approval': pending_approval,
            'executed_actions': executed_actions[-20:],  # Last 20
            'event_log': self.event_log[-30:],  # Last 30 events
        }
    
    def get_summary(self) -> str:
        """
        Get human-readable dashboard summary
        
        Returns:
            Formatted summary string
        """
        state = self.get_dashboard_state()
        stats = state['statistics']
        
        summary = f"""
╔════════════════════════════════════════════════════════════════╗
║            TACTICAL EW DASHBOARD - SUMMARY                    ║
╚════════════════════════════════════════════════════════════════╝

📊 STATISTICS
─────────────────────────────────────────────────────────────────
  Total Detections:        {stats['total_detections']}
  Total Recommendations:   {stats['total_recommendations']}
  Total Actions Executed:  {stats['total_actions']}
  Average AI Confidence:   {stats['average_confidence']:.1f}%
  Auto-Approve Threshold:  {stats['auto_approve_threshold']:.0f}%

🎯 THREAT LEVELS
─────────────────────────────────────────────────────────────────
  CRITICAL:  {stats['threat_levels'].get('critical', 0)}
  HIGH:      {stats['threat_levels'].get('high', 0)}
  MEDIUM:    {stats['threat_levels'].get('medium', 0)}
  LOW:       {stats['threat_levels'].get('low', 0)}

🛡️ JAMMING TECHNIQUES USED
─────────────────────────────────────────────────────────────────
"""
        for technique, count in stats['technique_usage'].items():
            summary += f"  {technique:15} {count:3} uses\n"
        
        summary += f"""
📋 PENDING ACTIONS
─────────────────────────────────────────────────────────────────
  Awaiting Recommendation: {len(state['pending_detections'])}
  Awaiting Approval:       {len(state['pending_approval'])}
  Ready for Approval:      {len(state['recommended_actions'])}

✅ COMPLETED
─────────────────────────────────────────────────────────────────
  Actions Executed:        {len(state['executed_actions'])}

════════════════════════════════════════════════════════════════
"""
        return summary
    
    # Helper methods
    
    def _get_radar_state(self, detection: RadarDetection) -> RadarState:
        """Convert RadarDetection strings to RadarState ints for agent"""
        # Define mappings
        freq_map = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
        pw_map = {"SHORT": 0, "MEDIUM": 1, "LONG": 2}
        bw_map = {"NARROW": 0, "MEDIUM": 1, "WIDE": 2}
        pwr_map = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
        snr_map = {"WEAK": 0, "MEDIUM": 1, "STRONG": 2}
        
        return RadarState(
            frequency_band=freq_map.get(detection.frequency_band.upper(), 1),
            pulse_width=pw_map.get(detection.pulse_width.upper(), 1),
            bandwidth=bw_map.get(detection.bandwidth.upper(), 1),
            power_level=pwr_map.get(detection.power_level.upper(), 1),
            snr_level=snr_map.get(detection.snr_level.upper(), 1),
            is_tracking=detection.is_tracking
        )
    
    def _calculate_threat_level(self, frequency_band: str, power_level: str, snr_level: str, is_tracking: bool) -> str:
        """Calculate threat level from radar characteristics using config weights"""
        config = ConfigLoader.get_config().get("tactical_operations", {})
        weights = config.get("threat_weights", {})
        
        threat_score = 0
        threat_score += weights.get("frequency", {}).get(frequency_band, 1)
        threat_score += weights.get("power", {}).get(power_level, 1)
        threat_score += weights.get("snr", {}).get(snr_level, 1)
        
        if is_tracking:
            threat_score += weights.get("tracking_bonus", 3)
        
        # Map to threat level using config thresholds
        thresholds = config.get("threat_levels", {})
        if threat_score >= thresholds.get("CRITICAL", 10):
            return ThreatLevel.CRITICAL.value
        elif threat_score >= thresholds.get("HIGH", 7):
            return ThreatLevel.HIGH.value
        elif threat_score >= thresholds.get("MEDIUM", 4):
            return ThreatLevel.MEDIUM.value
        else:
            return ThreatLevel.LOW.value
    
    def _get_power_for_threat(self, threat_level: str) -> float:
        """Get jamming power with physical clamping (-10 to 60 dBm)"""
        config = ConfigLoader.get_config().get("tactical_operations", {})
        power_map = config.get("jamming_power_dbm", {})
        power = power_map.get(threat_level.lower(), 10.0)
        
        # --- PHYSICAL CLAMPING ---
        clamped_power = max(-10.0, min(60.0, power))
        if clamped_power != power:
            warnings.warn(f"Jamming power {power} dBm clamped to {clamped_power} dBm for physical safety.")
        return clamped_power
    
    def _get_duration_for_threat(self, threat_level: str) -> float:
        """Get jamming duration with physical clamping (1 to 5000 µs)"""
        config = ConfigLoader.get_config().get("tactical_operations", {})
        duration_map = config.get("jamming_duration_us", {})
        duration = duration_map.get(threat_level.lower(), 20.0)
        
        # --- PHYSICAL CLAMPING ---
        clamped_duration = max(1.0, min(5000.0, duration))
        if clamped_duration != duration:
            warnings.warn(f"Jamming duration {duration} µs clamped to {clamped_duration} µs for physical safety.")
        return clamped_duration
    
    def _count_threat_levels(self) -> Dict[str, int]:
        """Count detections by threat level"""
        counts = {
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0
        }
        for detection in self.detections.values():
            counts[detection.threat_level] += 1
        return counts
    
    def _count_technique_usage(self) -> Dict[str, int]:
        """Count technique usage in executed actions"""
        counts = {}
        for action in self.actions.values():
            if action.status == "COMPLETED":
                technique = action.technique
                counts[technique] = counts.get(technique, 0) + 1
        return counts
    
    def _calculate_average_confidence(self) -> float:
        """Calculate average AI confidence"""
        if not self.recommendations:
            return 0.0
        
    def _handle_heartbeat(self, module_name: str, status: str, timestamp: str):
        """Handle incoming heartbeat from any module"""
        self.log_event('heartbeat', {
            'module': module_name,
            'status': status,
            'timestamp': timestamp
        })
        
        # Track simulation tick
        if module_name == "SIM" and status.upper().startswith("TICK "):
            try:
                self.current_tick = int(status.split(" ")[1])
            except (IndexError, ValueError):
                pass

def format_recommendation_for_display(rec: AIRecommendation) -> Dict:
    """Format recommendation for UI display"""
    return {
        'id': rec.recommendation_id,
        'detection_id': rec.detection_id,
        'timestamp': rec.timestamp,
        'technique': rec.recommended_technique,
        'confidence': f"{rec.confidence:.1f}%",
        'reasoning': rec.reasoning,
        'q_values': [
            {'technique': t, 'value': f"{v:.1f}"}
            for t, v in sorted(
                rec.q_values.items(),
                key=lambda x: x[1],
                reverse=True
            )[:6]  # Top 6
        ],
        'alternatives': [
            {'technique': t, 'q_value': f"{q:.1f}"}
            for t, q in rec.alternative_actions[:3]
        ]
    }


def format_action_for_display(action: ExecutedAction) -> Dict:
    """Format action for UI display"""
    return {
        'id': action.action_id,
        'detection_id': action.detection_id,
        'timestamp': action.timestamp,
        'technique': action.technique,
        'power_dbm': f"{action.power_dbm:.1f}",
        'duration_us': f"{action.duration_us:.1f}",
        'approved_by': action.approved_by,
        'status': action.status,
        'effectiveness': f"{action.effectiveness:.1f}%" if action.effectiveness else "N/A"
    }
