"""
Verify trained model integrity and extract parameters for ESP32 deployment
Phase 7 - Step 1: Model Verification
"""

import pickle
import numpy as np

print("=" * 60)
print("MODEL VERIFICATION FOR ESP32 DEPLOYMENT")
print("=" * 60)

# Load trained model
print("\n1. Loading best_model.pkl...")
try:
    with open('best_model.pkl', 'rb') as f:
        model = pickle.load(f)
    print("   ✓ Model loaded successfully")
    print(f"   - Model type: {type(model).__name__}")
    print(f"   - Number of features: {model.n_features_in_}")
    print(f"   - Number of estimators: {model.n_estimators}")
    print(f"   - Number of classes: {len(model.classes_)}")
    print(f"   - Classes: {model.classes_}")
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    exit(1)

# Load scaler
print("\n2. Loading scaler.pkl...")
try:
    with open('scaler.pkl', 'rb') as f:
        scaler = pickle.load(f)
    print("   ✓ Scaler loaded successfully")
    print(f"   - Scaler type: {type(scaler).__name__}")
    print(f"   - Number of features: {len(scaler.mean_)}")
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    exit(1)

# Verify consistency
print("\n3. Verifying consistency...")
if model.n_features_in_ != len(scaler.mean_):
    print(f"   ✗ ERROR: Model expects {model.n_features_in_} features but scaler has {len(scaler.mean_)}")
    exit(1)
else:
    print(f"   ✓ Feature count matches: {model.n_features_in_} features")

# Extract scaler parameters for C++
print("\n4. Extracting scaler parameters for C++...")
print("\n   Copy these arrays to your C++ code:")
print("\n   // Scaler means (subtract before scaling)")
print("   const float SCALER_MEANS[{}] = {{".format(len(scaler.mean_)))
print("       ", end="")
for i, val in enumerate(scaler.mean_):
    print(f"{val:.6f}f", end="")
    if i < len(scaler.mean_) - 1:
        print(", ", end="")
        if (i + 1) % 3 == 0:
            print("\n       ", end="")
print("\n   };")

print("\n   // Scaler standard deviations (divide by these after subtracting mean)")
print("   const float SCALER_STDS[{}] = {{".format(len(scaler.scale_)))
print("       ", end="")
for i, val in enumerate(scaler.scale_):
    print(f"{val:.6f}f", end="")
    if i < len(scaler.scale_) - 1:
        print(", ", end="")
        if (i + 1) % 3 == 0:
            print("\n       ", end="")
print("\n   };")

# Document feature order
print("\n5. Feature ordering (CRITICAL - must match training)...")
feature_names = ['mean', 'median', 'std', 'min', 'max', 'range', 'cv', 'skewness', 'kurtosis', 'slope']
print("\n   Feature indices for C++ arrays:")
for i, name in enumerate(feature_names):
    print(f"   [{i}] = {name}")

# Test with sample data
print("\n6. Testing model prediction with sample data...")
# Use zeros as a simple test
test_features = np.zeros((1, model.n_features_in_))
test_scaled = scaler.transform(test_features)
test_prediction = model.predict(test_scaled)
test_proba = model.predict_proba(test_scaled)
pred_idx = test_prediction[0]
pred_class = model.classes_[pred_idx]

print(f"   Test input (all zeros): {test_features[0]}")
print(f"   After scaling: {test_scaled[0]}")
print(f"   Prediction: {pred_class}")
print(f"   Probabilities: {test_proba[0]}")

# Model statistics
print("\n7. Model structure for ESP32 sizing...")
print(f"   - Number of trees: {len(model.estimators_)}")
print(f"   - Max depth configured: {model.max_depth}")

total_nodes = 0
max_tree_depth = 0
for i, tree in enumerate(model.estimators_):
    n_nodes = tree.tree_.node_count
    depth = tree.tree_.max_depth
    total_nodes += n_nodes
    max_tree_depth = max(max_tree_depth, depth)

print(f"   - Total nodes across all trees: {total_nodes}")
print(f"   - Maximum tree depth observed: {max_tree_depth}")
print(f"   - Estimated memory: ~{total_nodes * 40} bytes for tree nodes")
print(f"   - Estimated memory: ~{model.n_features_in_ * 4} bytes for feature array")
print(f"   - Estimated memory: ~{len(scaler.mean_) * 8} bytes for scaler params")

# Check feature importances
print("\n8. Feature importance (for optimization reference)...")
importances = model.feature_importances_
sorted_idx = np.argsort(importances)[::-1]
print("   Top features:")
for i in range(min(5, len(sorted_idx))):
    idx = sorted_idx[i]
    print(f"   {i+1}. {feature_names[idx]:12s} = {importances[idx]:.1%}")

print("\n" + "=" * 60)
print("VERIFICATION COMPLETE ✓")
print("=" * 60)
print("\nNext steps:")
print("1. Copy scaler arrays to voc_classifier.h")
print("2. Verify model.h uses correct feature indices [0-9]")
print("3. Implement feature extraction in C++")
print("=" * 60)
