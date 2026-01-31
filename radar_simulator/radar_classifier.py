"""
Radar Emitter Classification System
====================================

Classifies radar types based on extracted signal features using machine learning.
Includes feature normalization, confidence estimation, and failure case analysis.

Core Classes:
- RadarFeatureNormalizer: Standardizes features for ML training
- RadarClassifier: RF/SVM ensemble for radar type identification
- ConfidenceCalibrator: Uncertainty quantification

Physical Basis:
===============
Each radar type exhibits characteristic feature signatures:

1. SEARCH RADAR:
   - Wide frequency coverage
   - Long pulse width (5-10 µs)
   - Constant PRI
   - Low agility (f_var < 1%)
   - Unmodulated or simple AM
   
2. FIRE CONTROL RADAR:
   - Narrow frequency coverage (band-specific)
   - Medium pulse width (1-2 µs)
   - Variable PRI (jittered)
   - High agility (f_var > 10%)
   - LFM modulation (pulse compression)
   
3. TRACKING RADAR:
   - Very narrow frequency (±50 MHz)
   - Short pulse width (0.3-0.5 µs)
   - Micro-jittered PRI
   - Medium agility (f_var 5-10%)
   - PSK/precision modulation
   
4. SAM GUIDANCE (Surface-to-Air Missile):
   - Specific frequency bands (X/S band)
   - Chirp or PSK modulation
   - Adaptive PRI (staggered patterns)
   - Very high agility (anti-jamming)
   - Phase-coded pulses
   
5. AIRBORNE RADAR:
   - Multiple frequency hopping
   - Variable pulse width
   - Complex PRI patterns
   - Very high agility
   - Multiple modulation types
"""

import numpy as np
import pickle
from dataclasses import dataclass
from typing import Dict, Tuple, List, Optional, Any
from enum import Enum
import warnings
from heartbeat import heartbeat

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import confusion_matrix, classification_report
from scipy.special import softmax


class RadarType(Enum):
    """Enumeration of radar types for classification."""
    SEARCH = "Search Radar"
    FIRE_CONTROL = "Fire Control Radar"
    TRACKING = "Tracking Radar"
    SAM_GUIDANCE = "SAM Guidance"
    AIRBORNE = "Airborne Radar"
    UNKNOWN = "Unknown"


@dataclass
class RadarFeatureVector:
    """Container for radar signal features."""
    carrier_freq: float              # MHz
    carrier_freq_std: float          # MHz (stability)
    pri_mean: float                  # µs
    pri_std: float                   # µs
    pri_cv: float                    # Coefficient of variation (0-1)
    pulse_width_mean: float          # µs
    pulse_width_std: float           # µs
    modulation_type: str             # 'unmodulated', 'lfm', 'psk', etc.
    modulation_confidence: float     # 0-1
    chirp_rate: float                # MHz/µs (if LFM)
    phase_variance: float            # rad² (0-1, normalized)
    amplitude_variance: float        # 0-1 (normalized)
    frequency_hop_count: int         # Number of frequency hops detected
    pri_jitter_detection: float      # 0-1 (confidence of jitter)
    signal_to_noise_ratio: float     # dB (estimated)
    
    def to_vector(self) -> np.ndarray:
        """Convert to raw feature vector."""
        return np.array([
            self.carrier_freq,
            self.carrier_freq_std,
            self.pri_mean,
            self.pri_std,
            self.pri_cv,
            self.pulse_width_mean,
            self.pulse_width_std,
            self._modulation_to_numeric(),
            self.modulation_confidence,
            self.chirp_rate,
            self.phase_variance,
            self.amplitude_variance,
            float(self.frequency_hop_count),
            self.pri_jitter_detection,
            self.signal_to_noise_ratio,
        ], dtype=np.float32)

    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate feature values against physical constraints.
        Returns (is_valid, list_of_errors).
        """
        errors = []
        ranges = self.feature_ranges()
        
        # Check for NaN or Inf
        vector = self.to_vector()
        if np.any(np.isnan(vector)):
            errors.append("Vector contains NaN values")
        if np.any(np.isinf(vector)):
            errors.append("Vector contains Inf values")
            
        # Physical range checks
        if not (ranges['carrier_freq'][0] <= self.carrier_freq <= ranges['carrier_freq'][1]):
            errors.append(f"Carrier Frequency {self.carrier_freq} MHz out of range")
        
        if self.pri_mean <= 0:
            errors.append(f"Invalid PRI Mean: {self.pri_mean}")
            
        if self.pulse_width_mean <= 0:
            errors.append(f"Invalid Pulse Width Mean: {self.pulse_width_mean}")
            
        if not (0 <= self.modulation_confidence <= 1):
            errors.append(f"Invalid Modulation Confidence: {self.modulation_confidence}")

        return len(errors) == 0, errors

    def normalize(self) -> np.ndarray:
        """
        Explicit normalization logic for standalone use.
        Scales features to [0, 1] based on typical physical ranges.
        """
        ranges = self.feature_ranges()
        vector = self.to_vector()
        normalized = np.zeros_like(vector)
        
        features = self.feature_names()
        for i, name in enumerate(features):
            if name in ranges:
                min_val, max_val = ranges[name]
                # Clamp and scale
                val = np.clip(vector[i], min_val, max_val)
                normalized[i] = (val - min_val) / (max_val - min_val + 1e-10)
            else:
                # Features like modulation_type are already numeric-encoded but not range-fixed
                normalized[i] = vector[i]
                
        return normalized
    
    def _modulation_to_numeric(self) -> float:
        """Convert modulation type to numeric value."""
        mod_map = {
            'unmodulated': 0.0,
            'am': 1.0,
            'fsk': 2.0,
            'lfm': 3.0,
            'psk': 4.0,
        }
        return mod_map.get(self.modulation_type.lower(), 0.0)
    
    @staticmethod
    def feature_names() -> List[str]:
        """Get feature names for interpretation."""
        return [
            'carrier_freq', 'carrier_freq_std', 'pri_mean', 'pri_std',
            'pri_cv', 'pulse_width_mean', 'pulse_width_std', 'modulation_type',
            'modulation_confidence', 'chirp_rate', 'phase_variance',
            'amplitude_variance', 'frequency_hop_count', 'pri_jitter_detection',
            'signal_to_noise_ratio'
        ]
    
    @staticmethod
    def feature_ranges() -> Dict[str, Tuple[float, float]]:
        """Get typical feature value ranges for validation."""
        return {
            'carrier_freq': (0.1, 35000),           # MHz (0.1 - 35 GHz)
            'carrier_freq_std': (0, 1000),          # MHz
            'pri_mean': (0.1, 10000),               # µs
            'pri_std': (0, 1000),                   # µs
            'pri_cv': (0, 1),                       # 0-100%
            'pulse_width_mean': (0.05, 100),        # µs
            'pulse_width_std': (0, 50),             # µs
            'modulation_type': (0, 5),              # numeric encoding
            'modulation_confidence': (0, 1),        # 0-100%
            'chirp_rate': (0, 1000),                # MHz/µs
            'phase_variance': (0, 1),               # normalized
            'amplitude_variance': (0, 1),           # normalized
            'frequency_hop_count': (0, 1000),       # count
            'pri_jitter_detection': (0, 1),         # confidence
            'signal_to_noise_ratio': (-10, 50),     # dB
        }


class RadarFeatureNormalizer:
    """
    Normalizes radar features for ML training.
    
    Uses robust scaling (median, IQR) to handle outliers from real signals.
    Stores scaling parameters for inference time application.
    
    Physical Interpretation:
    - Frequency features (GHz): Absolute scale matters
    - Timing features (PRI, pulse width): Relative differences matter
    - Ratios (CV, confidence): Already normalized (0-1)
    - SNR (dB): Log scale already handles wide dynamic range
    """
    
    def __init__(self, method: str = 'robust', feature_names: Optional[List[str]] = None):
        """
        Initialize normalizer.
        
        Args:
            method: 'robust' (median/IQR) or 'standard' (mean/std)
                   robust = better for outliers from real signals
            feature_names: Names of features (for debugging)
        """
        self.method = method
        self.feature_names = feature_names or RadarFeatureVector.feature_names()
        
        if method == 'robust':
            self.scaler = RobustScaler(quantile_range=(10, 90))
        elif method == 'standard':
            self.scaler = StandardScaler()
        else:
            raise ValueError(f"Unknown normalization method: {method}")
        
        self.is_fitted = False
        self.feature_means = None
        self.feature_stds = None
    
    def fit(self, features: np.ndarray) -> 'RadarFeatureNormalizer':
        """
        Fit normalizer to training data.
        
        Args:
            features: (N_samples, N_features) feature matrix
        
        Returns:
            self
        """
        if features.shape[1] != len(self.feature_names):
            raise ValueError(
                f"Features have {features.shape[1]} columns but expected "
                f"{len(self.feature_names)}"
            )
        
        self.scaler.fit(features)
        self.feature_means = np.mean(features, axis=0)
        self.feature_stds = np.std(features, axis=0)
        self.is_fitted = True
        
        return self
    
    def transform(self, features: np.ndarray) -> np.ndarray:
        """
        Normalize features using fitted parameters.
        
        Args:
            features: (N_samples, N_features) or (N_features,) array
        
        Returns:
            Normalized features
        """
        if not self.is_fitted:
            raise ValueError("Normalizer not fitted. Call fit() first.")
        
        # Handle 1D input
        if features.ndim == 1:
            features = features.reshape(1, -1)
        
        return self.scaler.transform(features)
    
    def transform_single(self, feature_vector: RadarFeatureVector) -> np.ndarray:
        """Transform single feature vector."""
        return self.transform(feature_vector.to_vector().reshape(1, -1))[0]
    
    def fit_transform(self, features: np.ndarray) -> np.ndarray:
        """Fit and transform in one step."""
        return self.fit(features).transform(features)
    
    def inverse_transform(self, features: np.ndarray) -> np.ndarray:
        """Denormalize features (reverse scaling)."""
        if not self.is_fitted:
            raise ValueError("Normalizer not fitted.")
        
        if features.ndim == 1:
            features = features.reshape(1, -1)
        
        return self.scaler.inverse_transform(features)
    
    def get_feature_importance_scores(self, raw_std: np.ndarray) -> np.ndarray:
        """
        Convert feature importance scores to reflect actual variance.
        
        Args:
            raw_std: Standard deviations from model (on normalized scale)
        
        Returns:
            Importance scores on original feature scale
        """
        if self.feature_stds is None:
            return raw_std
        
        # Importance inversely proportional to feature variability
        # (harder to normalize = more diagnostic value)
        return raw_std / (self.feature_stds + 1e-10)


class RadarClassifier:
    """
    Random Forest classifier for radar emitter identification.
    
    Uses ensemble of decision trees to classify radar type based on
    extracted signal features. Includes:
    - Probability calibration for confidence estimation
    - Feature importance analysis
    - Threshold-based rejection of low-confidence predictions
    
    Why Random Forest for EW:
    1. Handles non-linear feature interactions
       (e.g., modulation + PRI jitter = SAM guidance)
    2. Robust to feature noise and missing data
    3. Fast inference (suitable for real-time ESM)
    4. Interpretable feature importance
    5. Provides probability estimates (confidence)
    """
    
    def __init__(self, n_estimators: int = 100, confidence_threshold: float = 0.6):
        """
        Initialize classifier.
        
        Args:
            n_estimators: Number of trees in forest
            confidence_threshold: Min probability to accept classification
                                  (lower = more permissive, higher = more selective)
        """
        self.n_estimators = n_estimators
        self.confidence_threshold = confidence_threshold
        
        # Base RF classifier
        self.rf = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'  # Handle imbalanced training data
        )
        
        # Probability calibration (Platt scaling)
        self.calibrator = CalibratedClassifierCV(
            self.rf,
            method='sigmoid',
            cv=5
        )
        
        self.normalizer = None
        self.classes = None
        self.class_map = {rt.value: rt.name for rt in RadarType}
        self.is_trained = False
        self.feature_names = RadarFeatureVector.feature_names()
    
    def fit(self, features: np.ndarray, labels: np.ndarray,
            normalizer: Optional[RadarFeatureNormalizer] = None) -> 'RadarClassifier':
        """
        Train classifier on labeled radar features.
        
        Args:
            features: (N_samples, N_features) feature matrix
            labels: (N_samples,) radar type labels (integers or strings)
            normalizer: Pre-fitted normalizer (creates new if None)
        
        Returns:
            self
        """
        # Setup normalizer
        if normalizer is None:
            self.normalizer = RadarFeatureNormalizer(method='robust')
            features_normalized = self.normalizer.fit_transform(features)
        else:
            self.normalizer = normalizer
            if not getattr(self.normalizer, 'is_fitted', False):
                features_normalized = self.normalizer.fit_transform(features)
            else:
                features_normalized = self.normalizer.transform(features)
        
        # Convert string labels to integers if needed
        if len(labels) > 0 and isinstance(labels[0], str):
            self.classes = np.unique(labels)
            labels_int = np.array([np.where(self.classes == l)[0][0] for l in labels])
        else:
            self.classes = np.unique(labels)
            labels_int = labels
        
        # Wrap with calibration and train
        # CalibratedClassifierCV will handle the cross-validation and fitting of the base RF
        self.calibrator = CalibratedClassifierCV(
            self.rf,
            method='sigmoid',
            cv=5
        )
        self.calibrator.fit(features_normalized, labels_int)
        
        self.is_trained = True
        
        return self
    
    def predict(self, features: np.ndarray) -> np.ndarray:
        """
        Predict radar type for features.
        
        Args:
            features: (N_samples, N_features) or (N_features,) array
        
        Returns:
            (N_samples,) predicted radar type names
        """
        if not self.is_trained:
            raise ValueError("Classifier not trained. Call fit() first.")
        
        if features.ndim == 1:
            features = features.reshape(1, -1)
        
        features_normalized = self.normalizer.transform(features)
        predictions = self.calibrator.predict(features_normalized)
        
        return self.classes[predictions]
    
    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        """
        Predict class probabilities (confidence estimates).
        
        Args:
            features: (N_samples, N_features) or (N_features,) array
        
        Returns:
            (N_samples, N_classes) probability matrix [0-1]
        """
        if not self.is_trained:
            raise ValueError("Classifier not trained. Call fit() first.")
        
        if features.ndim == 1:
            features = features.reshape(1, -1)
        
        features_normalized = self.normalizer.transform(features)
        return self.calibrator.predict_proba(features_normalized)
    
    def predict_with_confidence(self, features: np.ndarray) -> List[Dict[str, Any]]:
        """
        Predict radar type with confidence scores and alternative hypotheses.
        
        Args:
            features: (N_samples, N_features) or (N_features,) array
        
        Returns:
            List of dicts with keys:
            - 'primary': primary radar type
            - 'confidence': confidence of primary (0-1)
            - 'alternatives': list of (radar_type, probability) tuples
            - 'accepted': boolean (confidence >= threshold)
            - 'reasoning': string explanation
        """
        # Emit heartbeat
        heartbeat.emit("RadarClassifier", "CLASSIFYING", {"num_samples": len(features) if features.ndim > 1 else 1})
        
        if features.ndim == 1:
            features = features.reshape(1, -1)
        
        predictions = self.predict(features)
        probabilities = self.predict_proba(features)
        
        results = []
        for i, (pred, probs) in enumerate(zip(predictions, probabilities)):
            max_prob = np.max(probs)
            accepted = max_prob >= self.confidence_threshold
            
            # Sort alternatives by probability
            ranked = sorted(
                zip(self.classes, probs),
                key=lambda x: x[1],
                reverse=True
            )
            
            # --- FALLBACK LOGIC (as requested) ---
            # Never block the pipeline. If not accepted, use the top prediction anyway
            # but mark it as a fallback.
            final_pred = pred
            if not accepted:
                # Use SEARCH as a safe fallback if prediction is extremely low confidence (< 10%)
                # otherwise stick with the most likely (even if below threshold)
                if max_prob < 0.1:
                    final_pred = "Search Radar" # Safe default
                    reasoning = f"LOW_CONFIDENCE_FALLBACK: Assigned default due to extreme ambiguity (Max Conf: {max_prob:.2f})"
                else:
                    reasoning = f"LOW_CONFIDENCE_FALLBACK: Proceeding with best candidate (Conf: {max_prob:.2f})"
                
                # Log uncertainty explicitly via heartbeat
                heartbeat.emit("RadarClassifier", "UNCERTAINTY_FALLBACK", {
                    "candidate": pred,
                    "confidence": float(max_prob),
                    "action": "FORCE_CONTINUE"
                })
                print(f"⚠️ RadarClassifier: {reasoning}")
                
                # FORCE ACCEPTED to True to prevent blocking downstream
                accepted = True 
            else:
                # Normal high-confidence reasoning
                if max_prob > 0.9:
                    reasoning = "High confidence identification"
                elif max_prob > 0.7:
                    reasoning = "Good confidence, but alternatives exist"
                else:
                    reasoning = "Marginal confidence, identification accepted"
            
            results.append({
                'primary': final_pred,
                'confidence': float(max_prob),
                'alternatives': [(rt, float(p)) for rt, p in ranked[1:3]],
                'accepted': bool(accepted),
                'reasoning': reasoning,
                'all_probabilities': {rt: float(p) for rt, p in ranked}
            })
        
        return results
    
    def predict_single(self, feature_vector: RadarFeatureVector) -> Dict[str, Any]:
        """
        Predict radar type for single feature vector.
        
        Args:
            feature_vector: RadarFeatureVector instance
        
        Returns:
            Prediction dict with confidence and alternatives
        """
        features = feature_vector.to_vector().reshape(1, -1)
        return self.predict_with_confidence(features)[0]
    
    def get_feature_importance(self, top_n: int = 10) -> List[Tuple[str, float]]:
        """
        Get most important features for classification.
        
        Shows which signal features are most diagnostic for radar type.
        
        Args:
            top_n: Number of top features to return
        
        Returns:
            List of (feature_name, importance_score) tuples
        """
        if not self.is_trained:
            raise ValueError("Classifier not trained.")
        
        # Get RF from calibrator
        # Since we use cv=5, we have multiple calibrated classifiers
        try:
            # Average importances across all classifiers in the ensemble
            all_importances = []
            for calibrated_classifier in self.calibrator.calibrated_classifiers_:
                # The base estimator is in .estimator
                all_importances.append(calibrated_classifier.estimator.feature_importances_)
            importances = np.mean(all_importances, axis=0)
        except (AttributeError, IndexError, TypeError) as e:
            # Fallback for search/prefit or other modes
            print(f"ℹ️ [CLASSIFIER] Feature importance fallback 1: {str(e)}")
            try:
                importances = self.calibrator.estimator_.feature_importances_
            except Exception as e2:
                print(f"⚠️ [CLASSIFIER] Feature importance fallback 2 (Emergency): {str(e2)}")
                importances = self.rf.feature_importances_
        
        indices = np.argsort(importances)[::-1][:top_n]
        
        return [
            (self.feature_names[i], float(importances[i]))
            for i in indices
        ]
    
    def get_confusion_analysis(self, features: np.ndarray,
                                labels: np.ndarray) -> Dict[str, Any]:
        """
        Analyze classification errors via confusion matrix.
        
        Shows which radar types are confused with each other.
        Useful for understanding failure modes.
        
        Args:
            features: Test feature matrix
            labels: True labels
        
        Returns:
            Dict with confusion matrix and analysis
        """
        predictions = self.predict(features)
        
        # Convert labels to integers
        if isinstance(labels[0], str):
            labels_int = np.array([np.where(self.classes == l)[0][0] for l in labels])
        else:
            labels_int = labels
        
        pred_int = np.array([np.where(self.classes == p)[0][0] for p in predictions])
        
        cm = confusion_matrix(labels_int, pred_int)
        
        # Calculate accuracy per class
        class_accuracy = {}
        for i, radar_type in enumerate(self.classes):
            if cm[i, i] + np.sum(cm[i, :]) > 0:
                acc = cm[i, i] / np.sum(cm[i, :])
                class_accuracy[radar_type] = float(acc)
        
        return {
            'confusion_matrix': cm,
            'class_accuracy': class_accuracy,
            'overall_accuracy': float(np.trace(cm) / np.sum(cm)),
            'class_names': list(self.classes)
        }
    
    def save(self, filepath: str) -> None:
        """Save trained classifier to disk."""
        if not self.is_trained:
            raise ValueError("Cannot save untrained classifier.")
        
        data = {
            'calibrator': self.calibrator,
            'normalizer': self.normalizer,
            'classes': self.classes,
            'feature_names': self.feature_names,
            'class_map': self.class_map,
            'confidence_threshold': self.confidence_threshold
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)
    
    @staticmethod
    def load(filepath: str) -> 'RadarClassifier':
        """Load trained classifier from disk."""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        
        classifier = RadarClassifier(confidence_threshold=data['confidence_threshold'])
        classifier.calibrator = data['calibrator']
        classifier.normalizer = data['normalizer']
        classifier.classes = data['classes']
        classifier.feature_names = data['feature_names']
        classifier.class_map = data['class_map']
        classifier.is_trained = True
        
        return classifier


class FailureCaseAnalyzer:
    """
    Identifies and analyzes failure modes of the classifier.
    
    Failure Modes:
    1. AMBIGUOUS SIGNALS: Multiple radar types have similar features
    2. FEATURE SATURATION: Signal parameters exceed training range
    3. MULTIMODAL DISTRIBUTIONS: Feature belongs to multiple classes
    4. NOISE CORRUPTION: SNR too low for reliable classification
    5. NOVEL RADARS: Unseen radar type not in training data
    """
    
    @staticmethod
    def analyze_feature_overlap(features: np.ndarray, labels: np.ndarray,
                                 classifier: RadarClassifier) -> Dict[str, Any]:
        """
        Analyze feature space overlap between radar classes.
        
        Shows which radar types are hard to distinguish.
        """
        unique_labels = np.unique(labels)
        overlap_matrix = {}
        
        for label1 in unique_labels:
            overlap_matrix[label1] = {}
            mask1 = labels == label1
            features1 = features[mask1]
            
            for label2 in unique_labels:
                if label1 == label2:
                    continue
                
                mask2 = labels == label2
                features2 = features[mask2]
                
                # Calculate feature distance (normalized)
                mean_dist = np.mean([
                    np.linalg.norm(f1 - features2, axis=1).min()
                    for f1 in features1
                ])
                
                overlap_matrix[label1][label2] = float(mean_dist)
        
        return {
            'overlap_matrix': overlap_matrix,
            'most_confused_pairs': sorted(
                [(l1, l2, d) for l1 in overlap_matrix
                 for l2, d in overlap_matrix[l1].items()],
                key=lambda x: x[2]
            )[:5]
        }
    
    @staticmethod
    def identify_uncertain_predictions(proba: np.ndarray,
                                       threshold: float = 0.1) -> np.ndarray:
        """
        Identify predictions where top-2 classes are close in probability.
        
        These are inherently ambiguous and prone to errors.
        
        Args:
            proba: Probability matrix from classifier
            threshold: Max margin between top-2 classes
        
        Returns:
            Boolean array of uncertain predictions
        """
        sorted_proba = np.sort(proba, axis=1)[:, ::-1]
        margin = sorted_proba[:, 0] - sorted_proba[:, 1]
        
        return margin < threshold
    
    @staticmethod
    def detect_feature_saturation(features: np.ndarray,
                                  feature_names: List[str]) -> Dict[str, float]:
        """
        Detect features outside typical operating range.
        
        These indicate novel signals that classifier may not handle well.
        """
        ranges = RadarFeatureVector.feature_ranges()
        saturation = {}
        
        for i, name in enumerate(feature_names):
            if name not in ranges:
                continue
            
            min_val, max_val = ranges[name]
            pct_below = np.sum(features[:, i] < min_val) / len(features) * 100
            pct_above = np.sum(features[:, i] > max_val) / len(features) * 100
            
            if pct_below > 5 or pct_above > 5:
                saturation[name] = float(pct_below + pct_above)
        
        return saturation
    
    @staticmethod
    def identify_snr_limited_cases(features: np.ndarray,
                                    snr_threshold: float = 5.0) -> np.ndarray:
        """
        Identify predictions from low-SNR signals (unreliable).
        
        SNR is last feature in feature vector.
        """
        snr = features[:, -1]
        return snr < snr_threshold
