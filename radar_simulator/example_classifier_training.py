"""
Example: Training Radar Classifier
===================================

Demonstrates complete workflow:
1. Generate synthetic training data
2. Normalize features
3. Train classifier
4. Evaluate performance
5. Analyze failure modes
6. Save model for deployment
"""

import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix, classification_report, accuracy_score
import sys

from training_data_generator import RadarTrainingDataGenerator
from radar_classifier import (
    RadarClassifier,
    RadarFeatureNormalizer,
    FailureCaseAnalyzer,
    RadarFeatureVector
)


def main():
    """Run complete training pipeline."""
    
    print("=" * 80)
    print("RADAR CLASSIFIER TRAINING PIPELINE")
    print("=" * 80)
    
    # ========================================================================
    # STEP 1: GENERATE TRAINING DATA
    # ========================================================================
    print("\n[STEP 1] Generating synthetic training data...")
    
    generator = RadarTrainingDataGenerator(random_seed=42)
    
    # Generate balanced dataset: 100 samples per radar type
    features, labels, vectors = generator.generate_dataset(
        n_samples=500,
        radar_types=['SEARCH', 'FIRE_CONTROL', 'TRACKING', 'SAM_GUIDANCE', 'AIRBORNE'],
        snr_range=(0, 25)  # SNR 0-25 dB
    )
    
    print(f"Generated {len(features)} samples across 5 radar types")
    print(f"Feature matrix shape: {features.shape}")
    print(f"Radar type distribution:")
    unique, counts = np.unique(labels, return_counts=True)
    for radar_type, count in zip(unique, counts):
        print(f"  {radar_type:20s}: {count:3d} samples")
    
    # ========================================================================
    # STEP 2: SPLIT DATA
    # ========================================================================
    print("\n[STEP 2] Splitting data into train/val/test...")
    
    # 60% train, 20% val, 20% test
    X_train, X_temp, y_train, y_temp = train_test_split(
        features, labels, test_size=0.4, random_state=42, stratify=labels
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.5, random_state=42, stratify=y_temp
    )
    
    print(f"Training set:   {len(X_train)} samples")
    print(f"Validation set: {len(X_val)} samples")
    print(f"Test set:       {len(X_test)} samples")
    
    # ========================================================================
    # STEP 3: FEATURE NORMALIZATION
    # ========================================================================
    print("\n[STEP 3] Normalizing features...")
    
    normalizer = RadarFeatureNormalizer(method='robust')
    X_train_normalized = normalizer.fit_transform(X_train)
    X_val_normalized = normalizer.transform(X_val)
    X_test_normalized = normalizer.transform(X_test)
    
    print(f"Normalizer fitted on {len(X_train)} training samples")
    print(f"Feature scaling method: Robust (median/IQR)")
    print(f"  Mean of normalized training features: {np.mean(X_train_normalized):.4f}")
    print(f"  Std of normalized training features:  {np.std(X_train_normalized):.4f}")
    
    # ========================================================================
    # STEP 4: TRAIN CLASSIFIER
    # ========================================================================
    print("\n[STEP 4] Training Random Forest classifier...")
    
    classifier = RadarClassifier(
        n_estimators=100,
        confidence_threshold=0.60
    )
    
    classifier.fit(X_train, y_train, normalizer=normalizer)
    
    print(f"Trained {classifier.n_estimators} decision trees")
    print(f"Confidence threshold: {classifier.confidence_threshold}")
    
    # ========================================================================
    # STEP 5: VALIDATION & PERFORMANCE
    # ========================================================================
    print("\n[STEP 5] Evaluating on validation set...")
    
    val_preds = classifier.predict(X_val)
    val_accuracy = accuracy_score(y_val, val_preds)
    
    print(f"Validation Accuracy: {val_accuracy:.4f} ({val_accuracy*100:.1f}%)")
    
    # Get predictions with confidence
    val_results = classifier.predict_with_confidence(X_val)
    if isinstance(val_results, list):
        confidences = [r['confidence'] for r in val_results]
    else:
        confidences = [val_results['confidence']]
    
    print(f"Mean confidence: {np.mean(confidences):.4f}")
    print(f"Min confidence:  {np.min(confidences):.4f}")
    print(f"Max confidence:  {np.max(confidences):.4f}")
    
    # ========================================================================
    # STEP 6: TEST SET PERFORMANCE
    # ========================================================================
    print("\n[STEP 6] Evaluating on test set...")
    
    test_preds = classifier.predict(X_test)
    test_accuracy = accuracy_score(y_test, test_preds)
    
    print(f"Test Accuracy: {test_accuracy:.4f} ({test_accuracy*100:.1f}%)")
    
    # Per-class accuracy
    confusion_analysis = classifier.get_confusion_analysis(X_test, y_test)
    print(f"\nPer-class accuracy (test set):")
    for radar_type, acc in confusion_analysis['class_accuracy'].items():
        print(f"  {radar_type:20s}: {acc:.4f}")
    
    # ========================================================================
    # STEP 7: FEATURE IMPORTANCE
    # ========================================================================
    print("\n[STEP 7] Analyzing feature importance...")
    
    importance = classifier.get_feature_importance(top_n=10)
    print(f"Top 10 features for radar classification:")
    for i, (feature_name, score) in enumerate(importance, 1):
        print(f"  {i:2d}. {feature_name:30s}: {score:.4f}")
    
    # ========================================================================
    # STEP 8: CONFIDENCE CALIBRATION
    # ========================================================================
    print("\n[STEP 8] Analyzing confidence calibration...")
    
    test_proba = classifier.predict_proba(X_test)
    max_proba = np.max(test_proba, axis=1)
    
    # Calibration: accuracy should match confidence
    confidence_bins = np.linspace(0, 1, 6)
    print(f"Confidence calibration (test set):")
    print(f"{'Confidence Range':<20} {'Accuracy':<12} {'# Samples':<12}")
    print("-" * 44)
    
    for i in range(len(confidence_bins) - 1):
        lower = confidence_bins[i]
        upper = confidence_bins[i + 1]
        mask = (max_proba >= lower) & (max_proba < upper)
        
        if np.sum(mask) > 0:
            acc = accuracy_score(y_test[mask], test_preds[mask])
            print(f"[{lower:.1f}, {upper:.1f})      {acc:.4f}         {np.sum(mask):3d}")
    
    # ========================================================================
    # STEP 9: FAILURE MODE ANALYSIS
    # ========================================================================
    print("\n[STEP 9] Analyzing failure modes...")
    
    # Get uncertain predictions
    uncertain_mask = FailureCaseAnalyzer.identify_uncertain_predictions(
        test_proba, threshold=0.1
    )
    n_uncertain = np.sum(uncertain_mask)
    
    print(f"Uncertain predictions (margin < 0.1): {n_uncertain} ({n_uncertain/len(test_preds)*100:.1f}%)")
    
    if n_uncertain > 0:
        uncertain_accuracy = accuracy_score(y_test[uncertain_mask], test_preds[uncertain_mask])
        print(f"  Accuracy on uncertain: {uncertain_accuracy:.4f}")
        print(f"  Accuracy on certain:  {accuracy_score(y_test[~uncertain_mask], test_preds[~uncertain_mask]):.4f}")
    
    # Feature saturation
    saturation = FailureCaseAnalyzer.detect_feature_saturation(
        X_test,
        RadarFeatureVector.feature_names()
    )
    if saturation:
        print(f"\nFeature saturation detected:")
        for feature, pct in saturation.items():
            print(f"  {feature}: {pct:.1f}% outside range")
    
    # SNR-limited cases
    snr_limited = FailureCaseAnalyzer.identify_snr_limited_cases(X_test, snr_threshold=5.0)
    n_snr_limited = np.sum(snr_limited)
    if n_snr_limited > 0:
        snr_accuracy = accuracy_score(y_test[snr_limited], test_preds[snr_limited])
        print(f"\nSNR-limited cases (SNR < 5 dB): {n_snr_limited} ({n_snr_limited/len(test_preds)*100:.1f}%)")
        print(f"  Accuracy on SNR-limited: {snr_accuracy:.4f}")
        print(f"  Accuracy on good SNR:    {accuracy_score(y_test[~snr_limited], test_preds[~snr_limited]):.4f}")
    
    # Feature overlap
    overlap_analysis = FailureCaseAnalyzer.analyze_feature_overlap(
        X_train, y_train, classifier
    )
    print(f"\nMost confused radar type pairs:")
    for radar1, radar2, distance in overlap_analysis['most_confused_pairs'][:3]:
        print(f"  {radar1} <-> {radar2}: distance = {distance:.4f}")
    
    # ========================================================================
    # STEP 10: CONFUSION MATRIX
    # ========================================================================
    print("\n[STEP 10] Confusion matrix (test set)...")
    
    cm = confusion_analysis['confusion_matrix']
    print(f"\nConfusion Matrix:")
    print(f"{'Actual \\ Predicted':<20}", end='')
    for label in confusion_analysis['class_names']:
        print(f"{label[0:10]:<15}", end='')
    print()
    print("-" * 80)
    
    for i, true_label in enumerate(confusion_analysis['class_names']):
        print(f"{true_label[0:19]:<20}", end='')
        for j in range(len(confusion_analysis['class_names'])):
            print(f"{cm[i, j]:<15d}", end='')
        print()
    
    # ========================================================================
    # STEP 11: SAVE MODEL
    # ========================================================================
    print("\n[STEP 11] Saving trained model...")
    
    model_path = "/home/nikhil/PycharmProjects/COGNITIVE EW-AI/radar_simulator/radar_classifier_model.pkl"
    classifier.save(model_path)
    print(f"Model saved to: {model_path}")
    
    # ========================================================================
    # STEP 12: EXAMPLE PREDICTIONS
    # ========================================================================
    print("\n[STEP 12] Example predictions on test set...")
    
    for i in range(min(5, len(X_test))):
        feature = X_test[i]
        true_label = y_test[i]
        
        result = classifier.predict_with_confidence(feature.reshape(1, -1))
        # Handle both dict and list returns
        result = result if isinstance(result, dict) else result[0]
        
        print(f"\nSample {i+1}:")
        print(f"  True type:      {true_label}")
        print(f"  Predicted type: {result['primary']}")
        print(f"  Confidence:     {result['confidence']:.4f}")
        print(f"  Status:         {'✓ ACCEPTED' if result['accepted'] else '✗ REJECTED'}")
        print(f"  Reasoning:      {result['reasoning']}")
        if result['alternatives']:
            print(f"  Alternatives:")
            for alt_type, alt_prob in result['alternatives']:
                print(f"    - {alt_type}: {alt_prob:.4f}")
    
    # ========================================================================
    # SUMMARY
    # ========================================================================
    print("\n" + "=" * 80)
    print("TRAINING COMPLETE")
    print("=" * 80)
    print(f"\nFinal Performance Metrics:")
    print(f"  Test Accuracy:        {test_accuracy:.4f} ({test_accuracy*100:.1f}%)")
    print(f"  Mean Confidence:      {np.mean(confidences):.4f}")
    print(f"  Uncertain Predictions: {n_uncertain}/{len(test_preds)} ({n_uncertain/len(test_preds)*100:.1f}%)")
    
    if n_snr_limited > 0:
        print(f"  SNR-limited cases:    {n_snr_limited}/{len(test_preds)} ({n_snr_limited/len(test_preds)*100:.1f}%)")
    
    print(f"\nModel saved and ready for deployment!")
    print("=" * 80)


if __name__ == '__main__':
    main()
