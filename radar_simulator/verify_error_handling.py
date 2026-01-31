import sys
import os
import io
import numpy as np

# Add the project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from radar_simulator.electronic_attack import ElectronicAttackManager, DeceptiveJammingAttack
from radar_simulator.radar_classifier import RadarClassifier, RadarFeatureVector
from radar_simulator.heartbeat import heartbeat

def test_ea_error_recovery():
    print("\n--- Testing EA Error Recovery ---")
    jammer = DeceptiveJammingAttack()
    
    # We'll capture stdout to check for the [EA] tag
    output = io.StringIO()
    sys.stdout = output
    
    try:
        # Mock scipy.signal.windows.tukey to fail
        import scipy.signal.windows as windows
        original_tukey = windows.tukey
        windows.tukey = lambda n, alpha: 1/0  # Force division by zero
        
        jammer.generate_false_target(
            true_range_m=1000.0,
            deceptive_range_m=1100.0,
            radar_pulse_width_us=10.0,
            radar_power_dbm=30.0
        )
        
        windows.tukey = original_tukey # Restore
    except Exception as e:
        print(f"Outer catch: {e}")
    finally:
        sys.stdout = sys.__stdout__
    
    log_content = output.getvalue()
    print(f"Captured Logs:\n{log_content}")
    
    if "⚠️ [EA] Tukey window failed" in log_content:
        print("✅ EA Error Logging Verified.")
    else:
        print("❌ EA Error Logging Failed.")

def test_classifier_error_recovery():
    print("\n--- Testing Classifier Error Recovery ---")
    classifier = RadarClassifier()
    
    # RadarFeatureVector.feature_names() returns 15 features
    num_features = len(RadarFeatureVector.feature_names())
    print(f"Using {num_features} features for training.")
    
    # Mock some data and labels
    X = np.random.rand(10, num_features)
    y = np.array(["Search Radar"] * 5 + ["Fire Control Radar"] * 5)
    
    # Fit the classifier
    classifier.fit(X, y)
    
    # Force a failure in feature importance
    classifier.calibrator = None 
    
    output = io.StringIO()
    sys.stdout = output
    
    try:
        # This should trigger the [CLASSIFIER] fallback log
        classifier.get_feature_importance()
    except Exception as e:
         print(f"Outer catch: {e}")
    finally:
        sys.stdout = sys.__stdout__
        
    log_content = output.getvalue()
    print(f"Captured Logs:\n{log_content}")
    
    if "ℹ️ [CLASSIFIER] Feature importance fallback 1" in log_content:
        print("✅ Classifier Error Logging Verified.")
    else:
        print("❌ Classifier Error Logging Failed.")

if __name__ == "__main__":
    test_ea_error_recovery()
    test_classifier_error_recovery()
    print("\nPhase 12 Verification Complete.")
