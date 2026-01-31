"""
Flask web server for Tactical EW Dashboard
Provides REST API and web interface for human-in-the-loop control
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from tactical_dashboard import (
    TacticalDashboard,
    format_recommendation_for_display,
    format_action_for_display
)
from jamming_rl_agent import ExplainableQAgent, RadarEnvironment
import json
import threading
import time
from heartbeat import heartbeat
from pathlib import Path

# Define base directory explicitly
BASE_DIR = Path(__file__).resolve().parent
DASHBOARD_DIR = BASE_DIR / 'dashboard'

app = Flask(__name__, 
            template_folder=str(DASHBOARD_DIR), 
            static_folder=str(DASHBOARD_DIR),
            static_url_path='/static')
CORS(app)

# Initialize dashboard
agent = ExplainableQAgent()
environment = RadarEnvironment()
dashboard = TacticalDashboard(
    agent=agent,
    environment=environment,
    auto_approve_threshold=80.0
)


@app.route('/')
def index():
    """Serve main dashboard page"""
    return render_template('index.html')


@app.route('/api/dashboard')
def get_dashboard():
    """Get current dashboard state"""
    state = dashboard.get_dashboard_state()
    return jsonify(state)


@app.route('/api/radar/detect', methods=['POST'])
def detect_radar():
    """Record new radar detection"""
    try:
        data = request.json
        
        detection = dashboard.add_radar_detection(
            frequency_band=data.get('frequency_band', 'MEDIUM'),
            pulse_width=data.get('pulse_width', 'MEDIUM'),
            bandwidth=data.get('bandwidth', 'MEDIUM'),
            power_level=data.get('power_level', 'MEDIUM'),
            snr_level=data.get('snr_level', 'MEDIUM'),
            is_tracking=data.get('is_tracking', False),
            detection_confidence=data.get('confidence', 95.0)
        )
        
        # Get AI recommendation
        recommendation = dashboard.get_ai_recommendation(detection)
        
        return jsonify({
            'status': 'success',
            'detection': detection.to_dict(),
            'recommendation': format_recommendation_for_display(recommendation)
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400


@app.route('/api/action/approve', methods=['POST'])
def approve_action():
    """Approve and execute recommended action"""
    try:
        data = request.json
        
        action = dashboard.approve_action(
            recommendation_id=data.get('recommendation_id'),
            approver=data.get('approver', 'HUMAN'),
            override_technique=data.get('override_technique')
        )
        
        if action:
            return jsonify({
                'status': 'success',
                'action': format_action_for_display(action)
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Recommendation not found'
            }), 404
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400


@app.route('/api/action/reject', methods=['POST'])
def reject_action():
    """Reject AI recommendation"""
    try:
        data = request.json
        
        success = dashboard.reject_action(
            recommendation_id=data.get('recommendation_id'),
            reason=data.get('reason', '')
        )
        
        if success:
            return jsonify({'status': 'success'})
        else:
            return jsonify({
                'status': 'error',
                'message': 'Recommendation not found'
            }), 404
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400


@app.route('/api/action/complete', methods=['POST'])
def complete_action():
    """Mark action as completed with effectiveness"""
    try:
        data = request.json
        
        success = dashboard.complete_action(
            action_id=data.get('action_id'),
            effectiveness=data.get('effectiveness', 0.0)
        )
        
        if success:
            return jsonify({'status': 'success'})
        else:
            return jsonify({
                'status': 'error',
                'message': 'Action not found'
            }), 404
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400


@app.route('/api/action/auto-approve', methods=['POST'])
def auto_approve_all():
    """Auto-approve all actions above confidence threshold"""
    try:
        executed_actions = dashboard.auto_approve_actions()
        
        return jsonify({
            'status': 'success',
            'actions_approved': len(executed_actions),
            'actions': [
                format_action_for_display(action)
                for action in executed_actions
            ]
        })
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400


@app.route('/api/settings/auto-approve-threshold', methods=['GET', 'POST'])
def manage_auto_approve_threshold():
    """Get or set auto-approval confidence threshold"""
    if request.method == 'GET':
        return jsonify({
            'threshold': dashboard.auto_approve_threshold
        })
    
    else:  # POST
        data = request.json
        new_threshold = data.get('threshold', 80.0)
        
        # Validate
        if 0 <= new_threshold <= 100:
            dashboard.auto_approve_threshold = new_threshold
            return jsonify({
                'status': 'success',
                'new_threshold': dashboard.auto_approve_threshold
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Threshold must be between 0 and 100'
            }), 400


@app.route('/api/recommendation/<rec_id>')
def get_recommendation_details(rec_id):
    """Get detailed information about a recommendation"""
    if rec_id not in dashboard.recommendations:
        return jsonify({'error': 'Recommendation not found'}), 404
    
    rec = dashboard.recommendations[rec_id]
    detection = dashboard.detections[rec.detection_id]
    
    return jsonify({
        'recommendation': format_recommendation_for_display(rec),
        'detection': detection.to_dict()
    })


@app.route('/api/action/<action_id>')
def get_action_details(action_id):
    """Get detailed information about an action"""
    if action_id not in dashboard.actions:
        return jsonify({'error': 'Action not found'}), 404
    
    action = dashboard.actions[action_id]
    rec = dashboard.recommendations[action.recommendation_id]
    detection = dashboard.detections[action.detection_id]
    
    return jsonify({
        'action': format_action_for_display(action),
        'recommendation': format_recommendation_for_display(rec),
        'detection': detection.to_dict()
    })


@app.route('/api/summary')
def get_summary():
    """Get text summary of dashboard"""
    return dashboard.get_summary()


@app.route('/api/system/emergency-stop', methods=['POST'])
def emergency_stop():
    """Trigger emergency disengage"""
    try:
        count = dashboard.emergency_disengage()
        return jsonify({
            'status': 'success',
            'message': f'Emergency stop triggered. {count} actions active jamming actions stopped.',
            'actions_stopped': count
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/statistics')
def get_statistics():
    """Get dashboard statistics"""
    state = dashboard.get_dashboard_state()
    return jsonify(state['statistics'])


# Simulation state
simulation_state = {
    "tick": 0,
    "last_radar_time": 0
}


def start_background_heartbeat():
    """Background thread to emit periodic heartbeats and simulation ticks"""
    def run():
        while True:
            simulation_state["tick"] += 1
            tick = simulation_state["tick"]
            
            # Global Simulation Tick Heartbeat
            heartbeat.emit("SIM", f"Tick {tick}")
            
            # Radar Activity
            heartbeat.emit("RADAR", "Signal generated")
            
            # Module Heartbeats (Idle/Monitoring logs)
            heartbeat.emit("SystemCore", "READY", {"uptime_ticks": tick})
            
            # ESM / Signal Analysis Heartbeat
            heartbeat.emit("ESM", "Analysis idle", {"tick": tick})
            
            # AI / Classifier Heartbeat
            heartbeat.emit("RadarClassifier", "IDLE", {"tick": tick})
            
            # RL / AI Agent Heartbeat
            heartbeat.emit("RL", "Decision skipped (no target)", {"tick": tick})
            
            # EA / Electronic Attack Heartbeat
            heartbeat.emit("ElectronicAttack", "READY", {"tick": tick})
            
            # --- DETERMINISTIC INJECTION ---
            # Inject a "Golden Emitter" every 30 ticks to guarantee downstream data
            if tick % 30 == 0:
                print(f"🎯 [SIM] Injecting DETERMINISTIC GOLDEN EMITTER at Tick {tick}")
                det = dashboard.add_radar_detection(
                    frequency_band="HIGH",
                    pulse_width="MEDIUM",
                    bandwidth="MEDIUM",
                    power_level="HIGH",
                    snr_level="STRONG",
                    is_tracking=True,
                    detection_confidence=99.0
                )
                
                # Trigger AI analysis immediately for the new detection
                if det:
                    dashboard.get_ai_recommendation(det)
                
                # Also auto-approve to skip manual step if it matches threshold
                dashboard.auto_approve_actions()
            
            time.sleep(5)  # Faster tick rate for better UI visibility
            
    thread = threading.Thread(target=run, daemon=True)
    thread.start()


if __name__ == '__main__':
    # Start heartbeat thread
    start_background_heartbeat()
    
    print("""
╔════════════════════════════════════════════════════════════════╗
║         Tactical EW Dashboard Server Starting                 ║
╚════════════════════════════════════════════════════════════════╝

🌐 Web Interface:  http://localhost:5000
📡 API Endpoint:   http://localhost:5000/api

API Endpoints:
  GET  /api/dashboard              - Current dashboard state
  POST /api/radar/detect           - Record radar detection
  POST /api/action/approve         - Approve action
  POST /api/action/reject          - Reject recommendation
  POST /api/action/complete        - Mark action complete
  POST /api/action/auto-approve    - Auto-approve all eligible

Settings:
  GET  /api/settings/auto-approve-threshold
  POST /api/settings/auto-approve-threshold

Press Ctrl+C to stop
════════════════════════════════════════════════════════════════
""")
    
    app.run(debug=True, port=5000, host='127.0.0.1')
