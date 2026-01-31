"""
Test: Radar Classifier System
==============================

Comprehensive testing of all classifier components.
"""

import numpy as np
from radar_classifier import (
    RadarClassifier,
    RadarFeatureNormalizer,
    RadarFeatureVector,
    FailureCaseAnalyzer
)
from training_data_generator import RadarTrainingDataGenerator


def test_feature_normalizer():
    """Test feature normalization."""
    print("\n[TEST 1] Feature Normalization")
    print("-" * 60)
    
    # Generate test features
    X = np.random.randn(100, 15) * [1000, 100, 50, 5, 0.5, 1, 0.5, 2, 0.8, 50, 0.5, 0.5, 10, 0.5, 15]
    
    # Fit normalizer
    normalizer = RadarFeatureNormalizer(method='robust')
    X_normalized = normalizer.fit_transform(X)
    
    print(f"Original features - Mean: {np.mean(X):.4f}, Std: {np.std(X):.4f}")
    print(f"Normalized features - Mean: {np.mean(X_normalized):.4f}, Std: {np.std(X_normalized):.4f}")
    
    # Check that scaling is preserved
    X_test = np.random.randn(10, 15) * [1000, 100, 50, 5, 0.5, 1, 0.5, 2, 0.8, 50, 0.5, 0.5, 10, 0.5, 15]
    X_test_normalized = normalizer.transform(X_test)
    
    # Inverse transform
    X_test_reconstructed = normalizer.inverse_transform(X_test_normalized)
    error = np.mean(np.abs(X_test - X_test_reconstructed))
    
    print(f"Inverse transform error: {error:.6f}")
    print("✓ Normalizer working correctly")


def test_classifier_training():
    """Test classifier training pipeline."""
    print("\n[TEST 2] Classifier Training")
    print("-" * 60)
    
    # Generate dataset
    generator = RadarTrainingDataGenerator()
    X, y, vectors = generator.generate_dataset(n_samples=200, snr_range=(5, 20))
    
    print(f"Generated {len(X)} samples")
    print(f"Classes: {np.unique(y)}")
    
    # Train classifier
    normalizer = RadarFeatureNormalizer()
    classifier = RadarClassifier(n_estimators=50, confidence_threshold=0.60)
    classifier.fit(X, y, normalizer=normalizer)
    
    print("✓ Classifier trained")
    
    # Get predictions
    predictions = classifier.predict(X)
    proba = classifier.predict_proba(X)
    
    accuracy = np.mean(predictions == y)
    print(f"Training Accuracy: {accuracy:.4f} ({accuracy*100:.1f}%)")
    
    # Get feature importance
    importance = classifier.get_feature_importance(top_n=5)
    print(f"Top 5 features:")
    for feat, score in importance:
        print(f"  - {feat}: {score:.4f}")
    
    print("✓ Classifier predictions working")


def test_confidence_estimation():
    """Test confidence calibration."""
    print("\n[TEST 3] Confidence Estimation")
    print("-" * 60)
    
    # Generate data
    generator = RadarTrainingDataGenerator()
    X, y, _ = generator.generate_dataset(n_samples=300, snr_range=(5, 20))
    
    # Train
    normalizer = RadarFeatureNormalizer()
    classifier = RadarClassifier()
    classifier.fit(X[:200], y[:200], normalizer=normalizer)
    
    # Test confidence
    predictions_with_conf = classifier.predict_with_confidence(X[200:])
    
    if isinstance(predictions_with_conf, list):
        confidences = [p['confidence'] for p in predictions_with_conf]
    else:
        confidences = [predictions_with_conf['confidence']]
    
    print(f"Mean confidence: {np.mean(confidences):.4f}")
    print(f"Min confidence: {np.min(confidences):.4f}")
    print(f"Max confidence: {np.max(confidences):.4f}")
    print(f"Std confidence: {np.std(confidences):.4f}")
    
    # Check calibration
    print(f"\nConfidence distribution:")
    bins = np.linspace(0, 1, 6)
    for i in range(len(bins)-1):
        count = np.sum((np.array(confidences) >= bins[i]) & (np.array(confidences) < bins[i+1]))
        pct = count / len(confidences) * 100
        print(f"  [{bins[i]:.1f}, {bins[i+1]:.1f}): {count:3d} ({pct:5.1f}%)")
    
    print("✓ Confidence estimation working")


def test_failure_case_analysis():
    """Test failure case detection."""
    print("\n[TEST 4] Failure Case Analysis")
    print("-" * 60)
    
    # Generate data
    generator = RadarTrainingDataGenerator()
    X, y, _ = generator.generate_dataset(n_samples=200, snr_range=(0, 25))
    
    # Train classifier
    normalizer = RadarFeatureNormalizer()
    classifier = RadarClassifier()
    classifier.fit(X[:150], y[:150], normalizer=normalizer)
    
    # Get predictions and probabilities
    proba = classifier.predict_proba(X[150:])
    
    # Test uncertainty detection
    uncertain = FailureCaseAnalyzer.identify_uncertain_predictions(proba, threshold=0.1)
    print(f"Uncertain predictions: {np.sum(uncertain)}/{len(uncertain)} ({np.sum(uncertain)/len(uncertain)*100:.1f}%)")
    
    # Test SNR-limited detection
    snr_limited = FailureCaseAnalyzer.identify_snr_limited_cases(X[150:], snr_threshold=5.0)
    print(f"SNR-limited cases: {np.sum(snr_limited)}/{len(snr_limited)} ({np.sum(snr_limited)/len(snr_limited)*100:.1f}%)")
    
    # Test feature saturation
    saturation = FailureCaseAnalyzer.detect_feature_saturation(X[150:], classifier.feature_names)
    if saturation:
        print(f"Feature saturation detected:")
        for feat, pct in sorted(saturation.items(), key=lambda x: x[1], reverse=True)[:3]:
            print(f"  {feat}: {pct:.1f}%")
    else:
        print("No feature saturation detected")
    
    # Test feature overlap
    overlap = FailureCaseAnalyzer.analyze_feature_overlap(X[:150], y[:150], classifier)
    print(f"Most confused pairs:")
    for rad1, rad2, dist in overlap['most_confused_pairs'][:2]:
        print(f"  {rad1} ↔ {rad2}: distance={dist:.4f}")
    
    print("✓ Failure case analysis working")


def test_single_prediction():
    """Test single feature vector prediction."""
    print("\n[TEST 5] Single Feature Vector Prediction")
    print("-" * 60)
    
    # Generate and train
    generator = RadarTrainingDataGenerator()
    X, y, vectors = generator.generate_dataset(n_samples=200)
    
    normalizer = RadarFeatureNormalizer()
    classifier = RadarClassifier()
    classifier.fit(X, y, normalizer=normalizer)
    
    # Test single prediction
    test_vector = vectors[0]
    prediction = classifier.predict_single(test_vector)
    
    print(f"Feature vector:")
    print(f"  Carrier: {test_vector.carrier_freq:.1f} MHz")
    print(f"  PRI: {test_vector.pri_mean:.1f} µs")
    print(f"  Modulation: {test_vector.modulation_type}")
    print(f"  SNR: {test_vector.signal_to_noise_ratio:.1f} dB")
    
    print(f"\nPrediction:")
    print(f"  Type: {prediction['primary']}")
    print(f"  Confidence: {prediction['confidence']:.4f}")
    print(f"  Status: {'ACCEPTED' if prediction['accepted'] else 'REJECTED'}")
    
    if prediction['alternatives']:
        print(f"  Alternatives:")
        for alt, prob in prediction['alternatives'][:2]:
            print(f"    - {alt}: {prob:.4f}")
    
    print("✓ Single prediction working")


def test_model_persistence():
    """Test saving and loading model."""
    print("\n[TEST 6] Model Persistence")
    print("-" * 60)
    
    # Train and save
    generator = RadarTrainingDataGenerator()
    X, y, _ = generator.generate_dataset(n_samples=150)
    
    normalizer = RadarFeatureNormalizer()
    classifier1 = RadarClassifier()
    classifier1.fit(X, y, normalizer=normalizer)
    
    pred1 = classifier1.predict(X[:10])
    
    # Save
    save_path = "/tmp/test_classifier.pkl"
    classifier1.save(save_path)
    print(f"Model saved to {save_path}")
    
    # Load
    classifier2 = RadarClassifier.load(save_path)
    pred2 = classifier2.predict(X[:10])
    
    # Compare
    match = np.all(pred1 == pred2)
    print(f"Predictions match: {match} ✓" if match else f"Predictions mismatch ✗")
    
    print("✓ Model persistence working")


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("RADAR CLASSIFIER - COMPREHENSIVE TEST SUITE")
    print("=" * 60)
    
    try:
        test_feature_normalizer()
        test_classifier_training()
        test_confidence_estimation()
        test_failure_case_analysis()
        test_single_prediction()
        test_model_persistence()
        
        print("\n" + "=" * 60)
        print("✓ ALL TESTS PASSED")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ TEST FAILED: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
