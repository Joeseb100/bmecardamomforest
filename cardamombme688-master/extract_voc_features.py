#!/usr/bin/env python3
"""
BME688 VOC Feature Extractor - Phase 2
Extracts statistical features from VOC time-series windows
Implements sliding window + data augmentation
"""

import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path

# Configuration
INPUT_FILE = 'voc_raw_data.csv'
OUTPUT_FILE = 'voc_features.csv'
WINDOW_SIZE = 10  # Number of samples per window
STEP_SIZE = 5     # Sliding window step (50% overlap)
AUGMENTATION_COPIES = 2  # Number of jittered copies per window
JITTER_PERCENT = 0.02    # ±2% random noise for augmentation

def extract_features(window):
    """
    Extract 10 statistical features from a gas resistance window
    
    Args:
        window: numpy array of gas_resistance values (size=WINDOW_SIZE)
    
    Returns:
        dict of features
    """
    features = {}
    
    # Basic statistics
    features['mean'] = np.mean(window)
    features['median'] = np.median(window)
    features['std'] = np.std(window)
    features['min'] = np.min(window)
    features['max'] = np.max(window)
    
    # Distribution features
    features['range'] = features['max'] - features['min']
    features['cv'] = features['std'] / features['mean'] if features['mean'] != 0 else 0  # Coefficient of variation
    
    # Shape features
    features['skewness'] = stats.skew(window)
    features['kurtosis'] = stats.kurtosis(window)
    
    # Trend feature (slope of linear regression)
    x = np.arange(len(window))
    if len(window) > 1:
        slope, _ = np.polyfit(x, window, 1)
        features['slope'] = slope
    else:
        features['slope'] = 0
    
    return features

def apply_sliding_window(df, window_size, step_size):
    """
    Apply sliding window to extract feature windows from time series
    
    Args:
        df: DataFrame with gas_resistance and class columns
        window_size: Number of samples per window
        step_size: Step size for sliding window
    
    Returns:
        List of (feature_dict, class_label) tuples
    """
    print(f"\n{'='*60}")
    print(f"Applying sliding window (size={window_size}, step={step_size})")
    print(f"{'='*60}")
    
    feature_windows = []
    
    for class_name in df['class'].unique():
        class_data = df[df['class'] == class_name]['gas_resistance'].values
        
        # Apply sliding window
        num_windows = 0
        for start_idx in range(0, len(class_data) - window_size + 1, step_size):
            window = class_data[start_idx:start_idx + window_size]
            
            if len(window) == window_size:
                features = extract_features(window)
                features['class'] = class_name
                feature_windows.append(features)
                num_windows += 1
        
        print(f"  {class_name:20s}: {num_windows:4d} windows extracted")
    
    return feature_windows

def augment_data(feature_windows, num_copies, jitter_percent):
    """
    Augment data by adding jittered copies of feature windows
    
    Args:
        feature_windows: List of feature dictionaries
        num_copies: Number of jittered copies to create per window
        jitter_percent: Percentage of jitter to apply (e.g., 0.02 = ±2%)
    
    Returns:
        Augmented list of feature windows
    """
    print(f"\n{'='*60}")
    print(f"Applying data augmentation (copies={num_copies}, jitter=±{jitter_percent*100:.0f}%)")
    print(f"{'='*60}")
    
    original_count = len(feature_windows)
    augmented_windows = feature_windows.copy()
    
    feature_cols = ['mean', 'median', 'std', 'min', 'max', 'range', 'cv', 'skewness', 'kurtosis', 'slope']
    
    for window in feature_windows:
        class_name = window['class']
        
        for copy_idx in range(num_copies):
            # Create jittered copy
            jittered_window = {}
            
            for feat_name in feature_cols:
                original_value = window[feat_name]
                # Add random jitter: ±jitter_percent
                jitter = original_value * np.random.uniform(-jitter_percent, jitter_percent)
                jittered_window[feat_name] = original_value + jitter
            
            jittered_window['class'] = class_name
            augmented_windows.append(jittered_window)
    
    augmented_count = len(augmented_windows)
    print(f"  Original windows: {original_count}")
    print(f"  Augmented windows: {augmented_count}")
    print(f"  Multiplier: {augmented_count / original_count:.1f}x")
    
    return augmented_windows

def verify_features(df):
    """Verify extracted features are valid"""
    print(f"\n{'='*60}")
    print("FEATURE QUALITY VERIFICATION")
    print(f"{'='*60}")
    
    feature_cols = [col for col in df.columns if col != 'class']
    
    # Check for NaN/inf
    nan_counts = df[feature_cols].isna().sum()
    inf_counts = np.isinf(df[feature_cols]).sum()
    
    total_issues = nan_counts.sum() + inf_counts.sum()
    
    if total_issues > 0:
        print(f"❌ Found {total_issues} invalid values!")
        for col in feature_cols:
            if nan_counts[col] > 0:
                print(f"  {col}: {nan_counts[col]} NaN values")
            if inf_counts[col] > 0:
                print(f"  {col}: {inf_counts[col]} inf values")
        return False
    else:
        print("✅ All features are finite (no NaN/inf)")
    
    # Check feature ranges
    print(f"\nFeature value ranges:")
    for col in feature_cols:
        min_val = df[col].min()
        max_val = df[col].max()
        mean_val = df[col].mean()
        print(f"  {col:12s}: [{min_val:12.4f}, {max_val:12.4f}], mean={mean_val:12.4f}")
    
    # Check class distribution
    print(f"\n{'='*60}")
    print("CLASS DISTRIBUTION AFTER AUGMENTATION")
    print(f"{'='*60}")
    class_counts = df['class'].value_counts().sort_index()
    total = len(df)
    
    for class_name, count in class_counts.items():
        percentage = (count / total) * 100
        print(f"  {class_name:20s}: {count:4d} samples ({percentage:5.1f}%)")
    
    print(f"\nTotal feature vectors: {total}")
    
    return True

def print_feature_summary(df):
    """Print summary statistics for each feature by class"""
    print(f"\n{'='*60}")
    print("FEATURE SUMMARY BY CLASS")
    print(f"{'='*60}")
    
    feature_cols = [col for col in df.columns if col != 'class']
    classes = sorted(df['class'].unique())
    
    for feature in feature_cols:
        print(f"\n{feature.upper()}:")
        for class_name in classes:
            class_data = df[df['class'] == class_name][feature]
            print(f"  {class_name:20s}: μ={class_data.mean():>12.4f}, σ={class_data.std():>10.4f}")

def main():
    """Main execution"""
    print("\n" + "="*60)
    print("BME688 VOC FEATURE EXTRACTOR - PHASE 2")
    print("="*60)
    
    # Load raw data
    print(f"\nLoading: {INPUT_FILE}")
    if not Path(INPUT_FILE).exists():
        print(f"❌ ERROR: {INPUT_FILE} not found!")
        print("Please run parse_voc_data.py first (Phase 1)")
        return
    
    df_raw = pd.read_csv(INPUT_FILE)
    print(f"✅ Loaded {len(df_raw)} raw samples")
    print(f"   Classes: {', '.join(df_raw['class'].unique())}")
    
    # Apply sliding window
    feature_windows = apply_sliding_window(df_raw, WINDOW_SIZE, STEP_SIZE)
    
    # Convert to DataFrame
    df_features = pd.DataFrame(feature_windows)
    print(f"\n✅ Extracted features from {len(df_features)} windows")
    
    # Apply data augmentation
    augmented_windows = augment_data(feature_windows, AUGMENTATION_COPIES, JITTER_PERCENT)
    df_augmented = pd.DataFrame(augmented_windows)
    
    # Verify features
    if not verify_features(df_augmented):
        print("\n❌ Feature verification failed!")
        return
    
    # Print summary
    print_feature_summary(df_augmented)
    
    # Save to CSV
    print(f"\n{'='*60}")
    print("SAVING TO CSV")
    print(f"{'='*60}")
    df_augmented.to_csv(OUTPUT_FILE, index=False)
    print(f"✅ Saved: {OUTPUT_FILE}")
    print(f"   Columns: {len(df_augmented.columns)} features + class")
    print(f"   Rows: {len(df_augmented)}")
    print(f"   Size: {Path(OUTPUT_FILE).stat().st_size / 1024:.1f} KB")
    
    # Feature list
    feature_cols = [col for col in df_augmented.columns if col != 'class']
    print(f"\nFeature columns ({len(feature_cols)}):")
    for idx, col in enumerate(feature_cols, 1):
        print(f"  {idx:2d}. {col}")
    
    # Final summary
    print(f"\n{'='*60}")
    print("PHASE 2 COMPLETE ✅")
    print(f"{'='*60}")
    print("\nNext steps:")
    print("  1. Review voc_features.csv")
    print("  2. Run Phase 3: analyze_voc_features.py (EDA)")
    print("  3. Run Phase 4: train_voc_classifier.py (Model training)")
    print()

if __name__ == "__main__":
    main()
