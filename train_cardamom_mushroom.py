#!/usr/bin/env python3
"""
BME688 VOC Full Training Pipeline
Cardamom vs Mushroom Classifier
Runs all phases end-to-end:
  1. Parse .bmerawdata -> raw CSV
  2. Extract statistical features (sliding window + augmentation)
  3. Train Random Forest with GridSearchCV
  4. Evaluate and report accuracy
  5. Export C++ header for ESP32
"""

import json
import os
import pickle
import warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')   # headless – no display required
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from scipy import stats

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (classification_report, confusion_matrix,
                             accuracy_score, precision_recall_fscore_support)

# ─────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
DATA_DIR   = BASE_DIR / 'data'
OUTPUT_DIR = BASE_DIR / 'output'
OUTPUT_DIR.mkdir(exist_ok=True)

# Data files  (class_label -> filename)
DATA_FILES = {
    'Cardamom': DATA_DIR / 'cardamom1.bmerawdata',
    'Mushroom': DATA_DIR / 'Mushroom.bmerawdata',
}

# Parse settings
SENSOR_ERROR_THRESHOLD = 6_000_000   # Ω  – readings at/above this are errors
WARMUP_SAMPLES         = 30          # skip first N samples (sensor warm-up)

# Feature extraction
WINDOW_SIZE          = 10
STEP_SIZE            = 5
AUGMENTATION_COPIES  = 3    # more copies = more training variety
JITTER_PERCENT       = 0.02

# Training
TRAIN_SIZE   = 0.70
VAL_SIZE     = 0.15
TEST_SIZE    = 0.15
RANDOM_STATE = 42

# Output files
RAW_CSV_FILE     = BASE_DIR / 'voc_raw_data.csv'
FEATURES_CSV     = BASE_DIR / 'voc_features.csv'
MODEL_FILE       = BASE_DIR / 'best_model.pkl'
SCALER_FILE      = BASE_DIR / 'scaler.pkl'
REPORT_FILE      = BASE_DIR / 'training_report.json'
CPP_HEADER       = OUTPUT_DIR / 'voc_model.h'
CONFUSION_PNG    = BASE_DIR / 'confusion_matrix.png'
IMPORTANCE_PNG   = BASE_DIR / 'feature_importance.png'
TIMESERIES_PNG   = BASE_DIR / 'voc_raw_timeseries.png'


# ═══════════════════════════════════════════════════════════════
# PHASE 1 – PARSE .bmerawdata
# ═══════════════════════════════════════════════════════════════

def parse_bmerawdata(file_path: Path, class_label: str) -> pd.DataFrame:
    print(f"\n{'='*60}")
    print(f"Processing : {file_path.name}")
    print(f"Class label: {class_label}")
    print(f"{'='*60}")

    with open(file_path, 'r') as f:
        data = json.load(f)

    # BME AI Studio format: rawDataBody.dataBlock is a list of lists
    # row format: [sensor_idx, sensor_id, timestamp_ms, rtc,
    #              temperature, pressure, humidity, gas_resistance, ...]
    data_block = data['rawDataBody']['dataBlock']
    print(f"Total raw rows: {len(data_block)}")

    samples = []
    for row in data_block:
        samples.append({
            'timestamp_ms':   row[2],
            'gas_resistance': row[7],
            'class':          class_label
        })

    df = pd.DataFrame(samples)

    # Remove warmup
    df = df.iloc[WARMUP_SAMPLES:].reset_index(drop=True)
    print(f"After warmup removal : {len(df)} samples")

    # Filter sensor errors
    before = len(df)
    df = df[df['gas_resistance'] < SENSOR_ERROR_THRESHOLD].reset_index(drop=True)
    removed = before - len(df)
    if removed:
        print(f"Sensor-error rows removed (>={SENSOR_ERROR_THRESHOLD:,} Ω): {removed}")

    print(f"Clean samples: {len(df)}")
    print(f"Gas resistance  min={df['gas_resistance'].min():,.1f}  "
          f"max={df['gas_resistance'].max():,.1f}  "
          f"mean={df['gas_resistance'].mean():,.1f} Ω")
    return df


def run_phase1() -> pd.DataFrame:
    print("\n" + "="*60)
    print("PHASE 1 – PARSE .bmerawdata FILES")
    print("="*60)

    for label, path in DATA_FILES.items():
        if not path.exists():
            raise FileNotFoundError(f"Data file not found: {path}")

    all_dfs = []
    for label, path in DATA_FILES.items():
        all_dfs.append(parse_bmerawdata(path, label))

    combined = pd.concat(all_dfs, ignore_index=True)

    # Class balance check
    print(f"\nClass distribution:")
    for cls, cnt in combined['class'].value_counts().items():
        print(f"  {cls:20s}: {cnt:5d} ({cnt/len(combined)*100:.1f}%)")

    combined.to_csv(RAW_CSV_FILE, index=False)
    print(f"\n✅ Raw data saved to {RAW_CSV_FILE.name} ({len(combined)} rows)")
    return combined


# ═══════════════════════════════════════════════════════════════
# PHASE 2 – EXTRACT FEATURES
# ═══════════════════════════════════════════════════════════════

def extract_features(window: np.ndarray) -> dict:
    f = {}
    f['mean']     = np.mean(window)
    f['median']   = np.median(window)
    f['std']      = np.std(window)
    f['min']      = np.min(window)
    f['max']      = np.max(window)
    f['range']    = f['max'] - f['min']
    f['cv']       = f['std'] / f['mean'] if f['mean'] != 0 else 0.0
    f['skewness'] = stats.skew(window)
    f['kurtosis'] = stats.kurtosis(window)
    x = np.arange(len(window))
    f['slope']    = np.polyfit(x, window, 1)[0] if len(window) > 1 else 0.0
    return f


def sliding_window_features(df: pd.DataFrame) -> list:
    windows = []
    for cls in df['class'].unique():
        data = df[df['class'] == cls]['gas_resistance'].values
        count = 0
        for start in range(0, len(data) - WINDOW_SIZE + 1, STEP_SIZE):
            w = data[start:start + WINDOW_SIZE]
            if len(w) == WINDOW_SIZE:
                feat = extract_features(w)
                feat['class'] = cls
                windows.append(feat)
                count += 1
        print(f"  {cls:20s}: {count} windows")
    return windows


def augment(windows: list) -> list:
    feature_cols = ['mean','median','std','min','max','range','cv','skewness','kurtosis','slope']
    augmented = list(windows)
    for w in windows:
        for _ in range(AUGMENTATION_COPIES):
            jw = {k: w[k] * (1 + np.random.uniform(-JITTER_PERCENT, JITTER_PERCENT))
                  for k in feature_cols}
            jw['class'] = w['class']
            augmented.append(jw)
    return augmented


def run_phase2(df_raw: pd.DataFrame) -> pd.DataFrame:
    print("\n" + "="*60)
    print("PHASE 2 – FEATURE EXTRACTION")
    print("="*60)

    windows = sliding_window_features(df_raw)
    print(f"\nRaw windows: {len(windows)}")

    augmented = augment(windows)
    df_feat = pd.DataFrame(augmented)
    print(f"After augmentation (x{AUGMENTATION_COPIES+1}): {len(df_feat)} feature vectors")

    df_feat.to_csv(FEATURES_CSV, index=False)
    print(f"✅ Features saved to {FEATURES_CSV.name}")
    return df_feat


# ═══════════════════════════════════════════════════════════════
# PHASE 3 – TRAIN RANDOM FOREST
# ═══════════════════════════════════════════════════════════════

def run_phase3(df_feat: pd.DataFrame):
    print("\n" + "="*60)
    print("PHASE 3 – TRAINING RANDOM FOREST CLASSIFIER")
    print("="*60)

    feature_cols = [c for c in df_feat.columns if c != 'class']
    X = df_feat[feature_cols].values
    y = df_feat['class'].values

    print(f"Features : {len(feature_cols)}")
    print(f"Samples  : {len(X)}")
    print(f"Classes  : {list(np.unique(y))}")

    # ── Train / Val / Test split ──────────────────────────────
    X_tv, X_test, y_tv, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y)
    val_adj = VAL_SIZE / (TRAIN_SIZE + VAL_SIZE)
    X_train, X_val, y_train, y_val = train_test_split(
        X_tv, y_tv, test_size=val_adj, random_state=RANDOM_STATE, stratify=y_tv)

    print(f"\nSplit  train={len(X_train)}  val={len(X_val)}  test={len(X_test)}")

    # ── Scale ─────────────────────────────────────────────────
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_val_s   = scaler.transform(X_val)
    X_test_s  = scaler.transform(X_test)

    # ── GridSearchCV ──────────────────────────────────────────
    param_grid = {
        'n_estimators':    [50, 100, 150],
        'max_depth':       [8, 12, None],
        'min_samples_split': [2, 10],
        'min_samples_leaf':  [1, 5],
    }
    total_fits = (3*3*2*2) * 5   # combinations × CV folds
    print(f"\nGridSearchCV: {total_fits} fits – please wait…")

    rf = RandomForestClassifier(random_state=RANDOM_STATE, class_weight='balanced')
    gs = GridSearchCV(rf, param_grid, cv=5, scoring='accuracy',
                      n_jobs=-1, verbose=1)
    gs.fit(X_train_s, y_train)

    best_model  = gs.best_estimator_
    best_params = gs.best_params_
    cv_score    = gs.best_score_

    print(f"\n✅ Best CV accuracy : {cv_score*100:.2f}%")
    print(f"   Best params     : {best_params}")

    # ── Evaluate ──────────────────────────────────────────────
    def evaluate(X_s, y_true, name):
        y_pred = best_model.predict(X_s)
        acc = accuracy_score(y_true, y_pred)
        print(f"\n{'─'*50}")
        print(f"{name} Set Accuracy: {acc*100:.2f}%")
        print(classification_report(y_true, y_pred, digits=4))
        return acc, confusion_matrix(y_true, y_pred), y_pred

    train_acc, _, _       = evaluate(X_train_s, y_train, "Training")
    val_acc,   _, _       = evaluate(X_val_s,   y_val,   "Validation")
    test_acc,  test_cm, _ = evaluate(X_test_s,  y_test,  "Test")

    # ── Plots ─────────────────────────────────────────────────
    classes = best_model.classes_

    # Confusion matrix
    plt.figure(figsize=(8, 6))
    cm_pct = test_cm.astype(float) / test_cm.sum(axis=1, keepdims=True) * 100
    sns.heatmap(cm_pct, annot=True, fmt='.1f', cmap='Blues',
                xticklabels=classes, yticklabels=classes,
                cbar_kws={'label': '%'})
    plt.title('Confusion Matrix – Test Set (%)')
    plt.ylabel('True')
    plt.xlabel('Predicted')
    plt.tight_layout()
    plt.savefig(CONFUSION_PNG, dpi=200)
    plt.close()
    print(f"\n✅ Confusion matrix saved → {CONFUSION_PNG.name}")

    # Feature importance
    importances = best_model.feature_importances_
    order = np.argsort(importances)[::-1]
    plt.figure(figsize=(10, 5))
    plt.bar(range(len(importances)), importances[order])
    plt.xticks(range(len(importances)),
               [feature_cols[i] for i in order], rotation=45, ha='right')
    plt.title('Feature Importance')
    plt.tight_layout()
    plt.savefig(IMPORTANCE_PNG, dpi=200)
    plt.close()
    print(f"✅ Feature importance saved → {IMPORTANCE_PNG.name}")

    # ── Save artefacts ────────────────────────────────────────
    with open(MODEL_FILE, 'wb') as f:  pickle.dump(best_model, f)
    with open(SCALER_FILE, 'wb') as f: pickle.dump(scaler, f)
    print(f"✅ Model  → {MODEL_FILE.name}")
    print(f"✅ Scaler → {SCALER_FILE.name}")

    report = {
        'model_type':       'RandomForestClassifier',
        'classes':          classes.tolist(),
        'n_features':       len(feature_cols),
        'feature_names':    feature_cols,
        'best_params':      best_params,
        'cv_accuracy':      float(cv_score),
        'train_accuracy':   float(train_acc),
        'val_accuracy':     float(val_acc),
        'test_accuracy':    float(test_acc),
        'confusion_matrix': test_cm.tolist(),
    }
    with open(REPORT_FILE, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"✅ Report → {REPORT_FILE.name}")

    return best_model, scaler, feature_cols, report


# ═══════════════════════════════════════════════════════════════
# PHASE 4 – EXPORT C++ HEADER
# ═══════════════════════════════════════════════════════════════

def tree_to_cpp(tree, idx):
    tm        = tree.tree_
    feature   = tm.feature
    threshold = tm.threshold
    value     = tm.value

    def recurse(node, depth):
        pad = "    " * (depth + 4)
        if feature[node] == -2:          # leaf
            cls = int(np.argmax(value[node][0]))
            return f"{pad}votes[{cls}] += 1;\n"
        left  = tm.children_left[node]
        right = tm.children_right[node]
        code  = f"{pad}if (x[{feature[node]}] <= {threshold[node]:.6f}f) {{\n"
        code += recurse(left,  depth + 1)
        code += f"{pad}}} else {{\n"
        code += recurse(right, depth + 1)
        code += f"{pad}}}\n"
        return code

    return f"                // tree #{idx+1}\n" + recurse(0, 0)


def run_phase4(model, scaler, feature_names, classes):
    print("\n" + "="*60)
    print("PHASE 4 – EXPORT C++ HEADER")
    print("="*60)

    n_features = model.n_features_in_
    n_classes  = len(classes)
    n_trees    = len(model.estimators_)

    print(f"Exporting {n_trees} trees, {n_features} features, {n_classes} classes …")

    h  = "#pragma once\n"
    h += "// Auto-generated VOC classifier (Cardamom vs Mushroom)\n"
    h += "// Feature order: " + ", ".join(feature_names) + "\n\n"
    h += "namespace Eloquent { namespace ML { namespace Port {\n"
    h += "class RandomForest {\npublic:\n"
    h += "    // Predict class index (0=" + classes[0] + ", 1=" + classes[1] + ")\n"
    h += f"    int predict(float *x) {{\n"
    h += f"        uint8_t votes[{n_classes}] = {{0}};\n"

    for i, tree in enumerate(model.estimators_):
        h += tree_to_cpp(tree, i)
        if (i+1) % 10 == 0:
            print(f"  {i+1}/{n_trees} trees exported")

    h += "        uint8_t best = 0;\n"
    h += f"        for (uint8_t i = 1; i < {n_classes}; i++)\n"
    h += "            if (votes[i] > votes[best]) best = i;\n"
    h += "        return best;\n"
    h += "    }\n\n"

    h += "    const char* className(int idx) {\n"
    h += "        switch(idx) {\n"
    for i, cls in enumerate(classes):
        h += f'            case {i}: return "{cls}";\n'
    h += '            default: return "Unknown";\n'
    h += "        }\n    }\n\n"

    # Scaler parameters
    h += "    // StandardScaler parameters\n"
    h += "    void scaleFeatures(float *x) {\n"
    h += "        static const float mean[] = {"
    h += ", ".join(f"{v:.6f}f" for v in scaler.mean_) + "};\n"
    h += "        static const float scale[] = {"
    h += ", ".join(f"{v:.6f}f" for v in scaler.scale_) + "};\n"
    h += f"        for (int i = 0; i < {n_features}; i++)\n"
    h += "            x[i] = (x[i] - mean[i]) / scale[i];\n"
    h += "    }\n"
    h += "};\n}}} // namespace\n"

    CPP_HEADER.write_text(h)
    print(f"✅ C++ header saved → {CPP_HEADER}")
    return h


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    print("\n" + "★"*60)
    print("  BME688 Cardamom vs Mushroom – Full Training Pipeline")
    print("★"*60)

    # Phase 1 – Parse
    df_raw  = run_phase1()

    # Phase 2 – Features
    df_feat = run_phase2(df_raw)

    # Phase 3 – Train
    model, scaler, feature_names, report = run_phase3(df_feat)

    # Phase 4 – Export
    classes = report['classes']
    run_phase4(model, scaler, feature_names, classes)

    # ── Final Summary ─────────────────────────────────────────
    print("\n" + "★"*60)
    print("  TRAINING COMPLETE")
    print("★"*60)
    print(f"\n  Classes          : {classes}")
    print(f"  CV  Accuracy     : {report['cv_accuracy']*100:.2f}%")
    print(f"  Train Accuracy   : {report['train_accuracy']*100:.2f}%")
    print(f"  Val   Accuracy   : {report['val_accuracy']*100:.2f}%")
    print(f"  Test  Accuracy   : {report['test_accuracy']*100:.2f}%")
    target = "✅ TARGET MET" if report['test_accuracy'] >= 0.92 else "⚠️  below 92% target"
    print(f"  92% target check : {target}")
    print(f"\n  Output files:")
    print(f"    {MODEL_FILE.name}")
    print(f"    {SCALER_FILE.name}")
    print(f"    {CPP_HEADER.name}")
    print(f"    {REPORT_FILE.name}")
    print(f"    {CONFUSION_PNG.name}")
    print(f"    {IMPORTANCE_PNG.name}")
    print()


if __name__ == '__main__':
    main()
