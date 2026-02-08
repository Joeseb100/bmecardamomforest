#!/usr/bin/env python3
"""
BME688 VOC Classifier Training - Phase 4
Trains Random Forest classifier on extracted VOC features
Optimizes hyperparameters and validates performance
"""

import pandas as pd
import numpy as np
import pickle
import json
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (classification_report, confusion_matrix, 
                             accuracy_score, precision_recall_fscore_support)
import matplotlib.pyplot as plt
import seaborn as sns

# Configuration
INPUT_FILE = 'voc_features.csv'
MODEL_FILE = 'best_model.pkl'
SCALER_FILE = 'scaler.pkl'
REPORT_FILE = 'training_report.json'

# Train/Val/Test split
TRAIN_SIZE = 0.70
VAL_SIZE = 0.15
TEST_SIZE = 0.15

# Random seed for reproducibility
RANDOM_STATE = 42

def load_data():
    """Load feature data"""
    print(f"\n{'='*60}")
    print("LOADING DATA")
    print(f"{'='*60}")
    
    if not Path(INPUT_FILE).exists():
        print(f"❌ ERROR: {INPUT_FILE} not found!")
        print("Please run extract_voc_features.py first (Phase 2)")
        return None, None
    
    df = pd.read_csv(INPUT_FILE)
    print(f"✅ Loaded {len(df)} feature vectors")
    
    # Split features and labels
    feature_cols = [col for col in df.columns if col != 'class']
    X = df[feature_cols].values
    y = df['class'].values
    
    print(f"   Features: {len(feature_cols)}")
    print(f"   Classes: {len(np.unique(y))}")
    
    # Show class distribution
    print(f"\nClass distribution:")
    for class_name in np.unique(y):
        count = np.sum(y == class_name)
        percentage = (count / len(y)) * 100
        print(f"  {class_name:20s}: {count:3d} ({percentage:5.1f}%)")
    
    return X, y, feature_cols, df

def split_data(X, y):
    """Split data into train/val/test sets"""
    print(f"\n{'='*60}")
    print(f"SPLITTING DATA (Train:{TRAIN_SIZE*100:.0f}% / Val:{VAL_SIZE*100:.0f}% / Test:{TEST_SIZE*100:.0f}%)")
    print(f"{'='*60}")
    
    # First split: train+val vs test
    X_temp, X_test, y_temp, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    
    # Second split: train vs val
    val_size_adjusted = VAL_SIZE / (TRAIN_SIZE + VAL_SIZE)
    X_train, X_val, y_train, y_val = train_test_split(
        X_temp, y_temp, test_size=val_size_adjusted, 
        random_state=RANDOM_STATE, stratify=y_temp
    )
    
    print(f"  Training set:   {len(X_train):3d} samples ({len(X_train)/len(X)*100:.1f}%)")
    print(f"  Validation set: {len(X_val):3d} samples ({len(X_val)/len(X)*100:.1f}%)")
    print(f"  Test set:       {len(X_test):3d} samples ({len(X_test)/len(X)*100:.1f}%)")
    
    return X_train, X_val, X_test, y_train, y_val, y_test

def scale_features(X_train, X_val, X_test):
    """Scale features using StandardScaler"""
    print(f"\n{'='*60}")
    print("SCALING FEATURES")
    print(f"{'='*60}")
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)
    
    print(f"✅ Features scaled using StandardScaler")
    print(f"   Mean: {scaler.mean_[:3]} ...")
    print(f"   Std:  {scaler.scale_[:3]} ...")
    
    return X_train_scaled, X_val_scaled, X_test_scaled, scaler

def train_with_grid_search(X_train, y_train):
    """Train Random Forest with hyperparameter tuning"""
    print(f"\n{'='*60}")
    print("HYPERPARAMETER TUNING (GridSearchCV)")
    print(f"{'='*60}")
    
    # Define hyperparameter grid
    param_grid = {
        'n_estimators': [30, 50, 70],
        'max_depth': [8, 10, 12],
        'min_samples_split': [10, 20],
        'min_samples_leaf': [5, 10]
    }
    
    print("Parameter grid:")
    for param, values in param_grid.items():
        print(f"  {param:20s}: {values}")
    
    total_combinations = np.prod([len(v) for v in param_grid.values()])
    print(f"\nTotal combinations: {total_combinations}")
    print(f"Cross-validation folds: 5")
    print(f"Total fits: {total_combinations * 5}\n")
    
    # Grid search with cross-validation
    rf = RandomForestClassifier(random_state=RANDOM_STATE)
    grid_search = GridSearchCV(
        rf, param_grid, cv=5, 
        scoring='accuracy', 
        n_jobs=-1, 
        verbose=1
    )
    
    print("Training in progress...")
    grid_search.fit(X_train, y_train)
    
    print(f"\n✅ Grid search complete!")
    print(f"\nBest parameters:")
    for param, value in grid_search.best_params_.items():
        print(f"  {param:20s}: {value}")
    
    print(f"\nBest cross-validation score: {grid_search.best_score_:.4f} ({grid_search.best_score_*100:.2f}%)")
    
    return grid_search.best_estimator_, grid_search.best_params_, grid_search.best_score_

def evaluate_model(model, X, y, set_name="Test"):
    """Evaluate model on a dataset"""
    print(f"\n{'='*60}")
    print(f"EVALUATING ON {set_name.upper()} SET")
    print(f"{'='*60}")
    
    # Predictions
    y_pred = model.predict(X)
    y_proba = model.predict_proba(X)
    
    # Overall accuracy
    accuracy = accuracy_score(y, y_pred)
    print(f"\nOverall Accuracy: {accuracy:.4f} ({accuracy*100:.2f}%)")
    
    # Per-class metrics
    print(f"\nClassification Report:")
    print(classification_report(y, y_pred, digits=4))
    
    # Confusion matrix
    cm = confusion_matrix(y, y_pred)
    classes = model.classes_
    
    print(f"Confusion Matrix:")
    print(f"{'':20s}", end='')
    for cls in classes:
        print(f"{cls[:8]:>10s}", end='')
    print()
    for i, cls in enumerate(classes):
        print(f"{cls:20s}", end='')
        for j in range(len(classes)):
            print(f"{cm[i][j]:10d}", end='')
        print()
    
    # Per-class accuracy
    print(f"\nPer-class metrics:")
    precision, recall, f1, support = precision_recall_fscore_support(y, y_pred)
    for i, cls in enumerate(classes):
        print(f"  {cls:20s}: Precision={precision[i]:.4f}, Recall={recall[i]:.4f}, F1={f1[i]:.4f}, Support={support[i]}")
    
    return accuracy, cm, y_pred, y_proba

def plot_confusion_matrix(cm, classes, output_path='confusion_matrix.png'):
    """Plot confusion matrix"""
    plt.figure(figsize=(10, 8))
    
    # Normalize confusion matrix
    cm_percent = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis] * 100
    
    sns.heatmap(cm_percent, annot=True, fmt='.1f', cmap='Blues',
                xticklabels=classes, yticklabels=classes,
                cbar_kws={'label': 'Percentage (%)'})
    
    plt.title('Confusion Matrix (%)', fontsize=14, fontweight='bold')
    plt.ylabel('True Label', fontsize=12)
    plt.xlabel('Predicted Label', fontsize=12)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\n✅ Saved confusion matrix: {output_path}")

def plot_feature_importance(model, feature_names, output_path='feature_importance.png'):
    """Plot feature importance"""
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1]
    
    plt.figure(figsize=(12, 6))
    plt.title('Feature Importance', fontsize=14, fontweight='bold')
    plt.bar(range(len(importances)), importances[indices])
    plt.xticks(range(len(importances)), [feature_names[i] for i in indices], rotation=45, ha='right')
    plt.ylabel('Importance')
    plt.xlabel('Feature')
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✅ Saved feature importance: {output_path}")
    
    # Print feature importance rankings
    print(f"\nFeature Importance Rankings:")
    for i, idx in enumerate(indices, 1):
        print(f"  {i:2d}. {feature_names[idx]:15s}: {importances[idx]:.4f}")

def save_results(model, scaler, best_params, cv_score, train_acc, val_acc, test_acc, 
                 test_cm, feature_names, classes):
    """Save model, scaler, and training report"""
    print(f"\n{'='*60}")
    print("SAVING RESULTS")
    print(f"{'='*60}")
    
    # Save model
    with open(MODEL_FILE, 'wb') as f:
        pickle.dump(model, f)
    model_size = Path(MODEL_FILE).stat().st_size / 1024
    print(f"✅ Saved model: {MODEL_FILE} ({model_size:.1f} KB)")
    
    # Save scaler
    with open(SCALER_FILE, 'wb') as f:
        pickle.dump(scaler, f)
    scaler_size = Path(SCALER_FILE).stat().st_size / 1024
    print(f"✅ Saved scaler: {SCALER_FILE} ({scaler_size:.1f} KB)")
    
    # Save training report
    report = {
        'model_type': 'RandomForestClassifier',
        'best_params': best_params,
        'feature_names': feature_names,
        'classes': classes.tolist(),
        'n_features': len(feature_names),
        'n_classes': len(classes),
        'cv_score': float(cv_score),
        'train_accuracy': float(train_acc),
        'val_accuracy': float(val_acc),
        'test_accuracy': float(test_acc),
        'confusion_matrix': test_cm.tolist(),
        'model_size_kb': float(model_size),
        'random_state': RANDOM_STATE
    }
    
    with open(REPORT_FILE, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"✅ Saved report: {REPORT_FILE}")

def check_targets(test_acc):
    """Check if model meets target accuracy"""
    print(f"\n{'='*60}")
    print("TARGET VERIFICATION")
    print(f"{'='*60}")
    
    target_met = True
    
    # Target: ≥92% test accuracy
    print(f"\nTest Accuracy Target: ≥92.0%")
    print(f"  Achieved: {test_acc*100:.2f}%")
    if test_acc >= 0.92:
        print(f"  ✅ TARGET MET!")
    else:
        print(f"  ❌ Target not met (need {(0.92-test_acc)*100:.2f}% more)")
        target_met = False
    
    return target_met

def main():
    """Main execution"""
    print("\n" + "="*60)
    print("BME688 VOC CLASSIFIER TRAINING - PHASE 4")
    print("="*60)
    
    # Load data
    result = load_data()
    if result[0] is None:
        return
    X, y, feature_names, df = result
    
    # Split data
    X_train, X_val, X_test, y_train, y_val, y_test = split_data(X, y)
    
    # Scale features
    X_train_scaled, X_val_scaled, X_test_scaled, scaler = scale_features(X_train, X_val, X_test)
    
    # Train with grid search
    best_model, best_params, cv_score = train_with_grid_search(X_train_scaled, y_train)
    
    # Evaluate on all sets
    train_acc, _, _, _ = evaluate_model(best_model, X_train_scaled, y_train, "Training")
    val_acc, _, _, _ = evaluate_model(best_model, X_val_scaled, y_val, "Validation")
    test_acc, test_cm, y_pred, y_proba = evaluate_model(best_model, X_test_scaled, y_test, "Test")
    
    # Plot results
    plot_confusion_matrix(test_cm, best_model.classes_)
    plot_feature_importance(best_model, feature_names)
    
    # Save results
    save_results(best_model, scaler, best_params, cv_score, train_acc, val_acc, 
                 test_acc, test_cm, feature_names, best_model.classes_)
    
    # Check targets
    target_met = check_targets(test_acc)
    
    # Final summary
    print(f"\n{'='*60}")
    print("PHASE 4 COMPLETE " + ("✅" if target_met else "⚠️"))
    print(f"{'='*60}")
    print(f"\nModel Performance Summary:")
    print(f"  Training Accuracy:   {train_acc*100:.2f}%")
    print(f"  Validation Accuracy: {val_acc*100:.2f}%")
    print(f"  Test Accuracy:       {test_acc*100:.2f}%")
    
    if target_met:
        print(f"\n✅ Model ready for deployment!")
        print(f"\nNext steps:")
        print(f"  1. Review confusion_matrix.png and feature_importance.png")
        print(f"  2. Run Phase 6: live_voc_classifier.py (Real-time validation)")
        print(f"  3. Run Phase 7: export_rf_to_cpp.py (Convert to C++)")
    else:
        print(f"\n⚠️  Model needs improvement")
        print(f"\nSuggestions:")
        print(f"  - Collect more training data")
        print(f"  - Add more features")
        print(f"  - Try different hyperparameters")
    
    print()

if __name__ == "__main__":
    main()
