#!/usr/bin/env python3
"""
Scripted EW Demo Runner
Provides deterministic, human-readable demonstrations of Cognitive EW-AI scenarios.
"""

import time
import sys
import os
from datetime import datetime
from pathlib import Path

# Add parent directory to path to allow imports
sys.path.append(str(Path(__file__).parent.absolute()))

from tactical_dashboard import TacticalDashboard
from jamming_rl_agent import ExplainableQAgent, RadarEnvironment, JammingTechnique

# ============================================================================
# COLORS AND FORMATTING
# ============================================================================
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(text):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*80}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD} {text.center(78)} {Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*80}{Colors.ENDC}\n")

def print_step(timestamp, agent, action, description):
    print(f"[{Colors.OKBLUE}{timestamp}{Colors.ENDC}] {Colors.BOLD}{agent}{Colors.ENDC}: {description}")
    if action:
        print(f"      ↳ {Colors.OKGREEN}ACTION: {action}{Colors.ENDC}")

def print_ai_logic(reasoning, confidence):
    print(f"\n      {Colors.OKCYAN}🧠 AI DECISION LOGIC:{Colors.ENDC}")
    print(f"      ├─ Confidence: {confidence:.1f}%")
    print(f"      └─ Reasoning: {reasoning}")

# ============================================================================
# DEMO RUNNER
# ============================================================================
class EWDemoRunner:
    def __init__(self):
        self.agent = ExplainableQAgent()
        # Attempt to load trained model
        model_path = Path(__file__).parent / "jamming_agent_trained.pkl"
        if model_path.exists():
            self.agent.load_model(str(model_path))
        
        self.env = RadarEnvironment()
        self.dashboard = TacticalDashboard(self.agent, self.env)
        self.start_time = time.time()

    def get_elapsed(self):
        return f"T+{time.time() - self.start_time:04.1f}s"

    def run_scenario_1(self):
        """Scenario 1: Surveillance Radar Adaptation"""
        print_header("SCENARIO 1: SURVEILLANCE RADAR ADAPTATION")
        self.start_time = time.time()
        
        # T+0.0s: Detection
        print_step(self.get_elapsed(), "ELINT", None, "L-Band Surveillance pulses detected. Scanning pattern: Circular Search.")
        det = self.dashboard.add_radar_detection(
            frequency_band="MEDIUM", pulse_width="LONG", bandwidth="MEDIUM",
            power_level="MEDIUM", snr_level="MEDIUM", is_tracking=False
        )
        time.sleep(1.5)
        
        # T+1.5s: AI Recommendation
        rec = self.dashboard.get_ai_recommendation(det)
        print_step(self.get_elapsed(), "AI", "INITIATE BARRAGE JAMMING", "Radar is in search mode. Masking platform with wideband noise.")
        print_ai_logic("Barrage noise is optimal for search radars to deny range/bearing acquisition over a wide band.", rec.confidence)
        time.sleep(2)
        
        # T+5.0s: Radar ECCM Adaptation
        print_step(self.get_elapsed(), "SENSOR", None, f"{Colors.WARNING}ALERT: Radar frequency shift detected (1250MHz -> 1340MHz). ECCM active.{Colors.ENDC}")
        det2 = self.dashboard.add_radar_detection(
            frequency_band="HIGH", pulse_width="LONG", bandwidth="NARROW",
            power_level="HIGH", snr_level="STRONG", is_tracking=False
        )
        time.sleep(1)
        
        # T+6.0s: AI Adaption
        rec2 = self.dashboard.get_ai_recommendation(det2)
        print_step(self.get_elapsed(), "AI", "SWITCH TO SPOT JAMMING", f"Adapting to new frequency 1340MHz. Concentrating power.")
        print_ai_logic("Radar has jumped out of barrage band. Re-targeting with high-power spot noise to maintain denial.", rec2.confidence)
        
        print(f"\n{Colors.OKGREEN}RESULT: Radar search capability neutralized. Adaptation success.{Colors.ENDC}")
        time.sleep(2)

    def run_scenario_2(self):
        """Scenario 2: Fire-Control Radar Track-Break"""
        print_header("SCENARIO 2: FIRE-CONTROL RADAR TRACK-BREAK")
        self.start_time = time.time()
        
        # T+0.0s: Lock detection
        print_step(self.get_elapsed(), "RWR", None, f"{Colors.FAIL}{Colors.BOLD}LOCK-ON ALERT: X-Band Fire Control Radar in STT Mode.{Colors.ENDC}")
        det = self.dashboard.add_radar_detection(
            frequency_band="HIGH", pulse_width="SHORT", bandwidth="NARROW",
            power_level="HIGH", snr_level="STRONG", is_tracking=True
        )
        time.sleep(2)
        
        # T+2.0s: AI Recommendation
        rec = self.dashboard.get_ai_recommendation(det)
        print_step(self.get_elapsed(), "AI", "BARRAGE NOISE (FAILSAFE)", "Attempting high-power noise to disrupt range-gate.")
        time.sleep(1.5)
        
        print_step(self.get_elapsed(), "TRACKER", None, "Noise ineffective. Radar gain exceeds jammer power. Track maintained.")
        time.sleep(1)
        
        # T+4.5s: AI Escalation to RGPO
        print_step(self.get_elapsed(), "AI", "TRANSITION TO RGPO", "Noise suppressed by radar CFAR. Initiating Pulse-Deception (RGPO).")
        print_ai_logic("Tracking radars require high-fidelity returns. RGPO will pull the tracking gate away from the real airframe.", 92.4)
        
        # T+6.0-10.0s: Pull-off animation
        for i in range(5):
            time.sleep(0.8)
            dist = (i+1) * 200
            print(f"      | {Colors.OKBLUE}RGPO PROGRESS:{Colors.ENDC} False target separation: {dist}m...")
            
        print_step(self.get_elapsed(), "RWR", None, f"{Colors.OKGREEN}LOCK BROKEN. Radar tracking false decoy at 1200m offset.{Colors.ENDC}")
        time.sleep(2)

    def run_scenario_3(self):
        """Scenario 3: Agile/AESA Radar Track Degradation"""
        print_header("SCENARIO 3: AESA AGILITY OVERWHELM")
        self.start_time = time.time()
        
        # T+0.0s: AESA Detection
        print_step(self.get_elapsed(), "ELINT", None, "AESA Radar Detected. High-duty cycle, pulse-to-pulse frequency hopping.")
        det = self.dashboard.add_radar_detection(
            frequency_band="HIGH", pulse_width="MEDIUM", bandwidth="WIDE",
            power_level="MEDIUM", snr_level="MEDIUM", is_tracking=True
        )
        time.sleep(2)
        
        # T+2.0s: AI Analysis
        print_step(self.get_elapsed(), "AI", None, "Calculating hop statistics... Pattern complexity HIGH. Prediction confidence 42%.")
        time.sleep(1.5)
        
        # T+3.5s: Hybrid Solution
        print_step(self.get_elapsed(), "AI", "EXECUTE COMPOSITE JAMMING", "Deploying Hybrid Strategy: Cover Noise + DRFM Target Swarm.")
        print_ai_logic("AESA agility makes spot jamming impossible. Hybrid approach increases 'Ghost' count to saturate radar processor.", 88.7)
        
        time.sleep(2)
        print_step(self.get_elapsed(), "SENSOR", None, "Enemy radar performance degrading. Track Jitter detected.")
        print(f"      | {Colors.OKCYAN}METRICS:{Colors.ENDC} Range Uncertainty: ±180m | Velocity Error: ±30m/s")
        
        print(f"\n{Colors.OKGREEN}RESULT: Weapon-quality track denied. Platform safety preserved via Track Jitter.{Colors.ENDC}")
        time.sleep(1)

def main():
    runner = EWDemoRunner()
    
    print_header("COGNITIVE EW-AI TACTICAL DEMONSTRATION")
    print("This demo showcases the autonomous decision-making capabilities of the system")
    print("against three distinct classes of radar threats.")
    print("\nStarting in 3 seconds...")
    time.sleep(3)
    
    runner.run_scenario_1()
    print("\n" + "-"*80)
    runner.run_scenario_2()
    print("\n" + "-"*80)
    runner.run_scenario_3()
    
    print_header("DEMONSTRATION COMPLETE")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDemo aborted by user.")
        sys.exit(0)
