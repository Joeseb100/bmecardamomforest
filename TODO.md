# BME688 VOC Classifier - Implementation Checklist

## 📋 Progress Tracking

**Target**: Build Random Forest classifier using VOC (gas resistance) data only
**Goal**: ≥92% laptop accuracy, ≥87% ESP32 accuracy, <30ms inference

---

## Phase 1: Data Preparation

- [ ] **1.1** Create `parse_voc_data.py` script
- [ ] **1.2** Load all 3 .bmerawdata JSON files
- [ ] **1.3** Extract gas_resistance + label columns only
- [ ] **1.4** Filter sensor errors (>= 6M Ohms)
- [ ] **1.5** Remove warmup samples (first 30 per file)
- [ ] **1.6** Save to `voc_raw_data.csv`
- [ ] **1.7** Verify: ~250 samples per class ± 10%
- [ ] **1.8** Verify: No NaN, all values 1K-200K Ohms range
- [ ] **1.9** Plot raw time series per class (sanity check)

---

## Phase 2: Feature Engineering

- [ ] **2.1** Create `extract_voc_features.py` script
- [ ] **2.2** Implement sliding window (size=10, step=5)
- [ ] **2.3** Implement feature extractors: mean, median, std, min, max
- [ ] **2.4** Implement feature extractors: CV, range, skewness, kurtosis, slope
- [ ] **2.5** Apply to all clean samples
- [ ] **2.6** Implement data augmentation (±2% jitter)
- [ ] **2.7** Save to `voc_features.csv`
- [ ] **2.8** Verify: ~1500 windows after augmentation
- [ ] **2.9** Verify: All features finite, no inf/NaN
- [ ] **2.10** Check feature distributions (should be reasonable ranges)

---

## Phase 3: Exploratory Analysis

- [ ] **3.1** Create `analyze_voc_features.py` script
- [ ] **3.2** Generate time series plots (3 classes overlaid)
- [ ] **3.3** Generate feature distribution histograms (10 features × 3 classes)
- [ ] **3.4** Generate correlation heatmap
- [ ] **3.5** Generate box plots per feature per class
- [ ] **3.6** Calculate ANOVA F-statistics for each feature
- [ ] **3.7** Save all plots to `eda_report/` folder
- [ ] **3.8** Identify top 5 most discriminative features
- [ ] **3.9** Decision: Keep features with F-stat >10
- [ ] **3.10** Document findings in `eda_summary.txt`

---

## Phase 4: Model Training

- [ ] **4.1** Create `train_voc_classifier.py` script
- [ ] **4.2** Load `voc_features.csv`
- [ ] **4.3** Split: 70% train, 15% validation, 15% test (stratified)
- [ ] **4.4** Setup StandardScaler
- [ ] **4.5** Define hyperparameter grid
- [ ] **4.6** Run GridSearchCV with 5-fold CV
- [ ] **4.7** Train best model on train+validation
- [ ] **4.8** Evaluate on test set
- [ ] **4.9** Save `best_model.pkl`, `scaler.pkl`
- [ ] **4.10** Save `training_report.json` with all metrics
- [ ] **4.11** Verify: Test accuracy ≥92%
- [ ] **4.12** Verify: All classes ≥90% recall
- [ ] **4.13** If failed: Iterate features or collect more data

---

## Phase 5: Model Analysis

- [ ] **5.1** Create `analyze_model.py` script
- [ ] **5.2** Load best model and test set
- [ ] **5.3** Generate confusion matrix
- [ ] **5.4** Calculate per-class metrics
- [ ] **5.5** Extract feature importance
- [ ] **5.6** Plot top 10 important features
- [ ] **5.7** Analyze misclassified samples
- [ ] **5.8** Test quantization (float32 → float16)
- [ ] **5.9** Save `model_analysis_report.pdf`
- [ ] **5.10** Decision: Acceptable for deployment?

---

## Phase 6: Live Laptop Validation

- [ ] **6.1** Create `live_voc_classifier.py` script
- [ ] **6.2** Implement serial port reader (COM6 @ 115200)
- [ ] **6.3** Implement VOC data parser from serial
- [ ] **6.4** Implement circular buffer (size=10)
- [ ] **6.5** Integrate feature extraction
- [ ] **6.6** Integrate model prediction
- [ ] **6.7** Display: class, confidence, gas_resistance
- [ ] **6.8** Test baseline: 2 min clean air
- [ ] **6.9** Test cardamom: 5 repetitions
- [ ] **6.10** Test coffee: 5 repetitions
- [ ] **6.11** Record all results to CSV
- [ ] **6.12** Calculate live accuracy
- [ ] **6.13** Verify: ≥90% live accuracy
- [ ] **6.14** Measure average response time
- [ ] **6.15** Verify: <40 second response time
- [ ] **6.16** If failed: Retrain with problematic samples

---

## Phase 7: C++ Model Export

- [ ] **7.1** Create `export_rf_to_cpp.py` script
- [ ] **7.2** Load best_model.pkl
- [ ] **7.3** Extract all decision trees
- [ ] **7.4** Convert trees to C array format
- [ ] **7.5** Extract scaler parameters (mean, std)
- [ ] **7.6** Generate `voc_classifier.h` header
- [ ] **7.7** Generate `voc_features.h` with feature functions
- [ ] **7.8** Implement int16 quantization (×1000 scaling)
- [ ] **7.9** Create C++ test harness
- [ ] **7.10** Verify: C++ predictions match Python (100 test samples)
- [ ] **7.11** Verify: Max error <1%
- [ ] **7.12** Estimate model size in bytes
- [ ] **7.13** Document scaling factors in header comments

---

## Phase 8: ESP32 Feature Extractor

- [ ] **8.1** Create `include/voc_feature_extractor.h`
- [ ] **8.2** Create `src/voc_feature_extractor.cpp`
- [ ] **8.3** Implement CircularBuffer class
- [ ] **8.4** Implement 10 feature extraction functions
- [ ] **8.5** Optimize: use fast approximations for sqrt/log
- [ ] **8.6** Implement StandardScaler::transform()
- [ ] **8.7** Add classification mode to main.cpp
- [ ] **8.8** Add mode toggle (button or serial command)
- [ ] **8.9** Compile firmware
- [ ] **8.10** Verify: No compile errors/warnings
- [ ] **8.11** Check binary size fits in flash

---

## Phase 9: ESP32 Integration & Testing

- [ ] **9.1** Include `voc_classifier.h` in main.cpp
- [ ] **9.2** Initialize feature extractor in setup()
- [ ] **9.3** Implement prediction loop in classification mode
- [ ] **9.4** Display predictions on Serial with timestamp
- [ ] **9.5** Upload firmware to ESP32
- [ ] **9.6** Test baseline: monitor 5 min clean air predictions
- [ ] **9.7** Test cardamom: expose sensor, record predictions
- [ ] **9.8** Test coffee: expose sensor, record predictions
- [ ] **9.9** Measure inference time (add millis() timers)
- [ ] **9.10** Check free heap memory
- [ ] **9.11** Save serial log to `esp32_validation_log.txt`
- [ ] **9.12** Calculate ESP32 accuracy vs true labels
- [ ] **9.13** Verify: ≥87% accuracy (within 5% of laptop)
- [ ] **9.14** Verify: Inference <30ms
- [ ] **9.15** Verify: No memory leaks over 10 min test
- [ ] **9.16** If failed: Debug quantization or feature extraction

---

## Phase 10: Final Optimization

- [ ] **10.1** Compare laptop vs ESP32 confusion matrices
- [ ] **10.2** Identify largest accuracy gaps
- [ ] **10.3** Optimize tree traversal (cache nodes)
- [ ] **10.4** Implement prediction smoothing (3-of-5 vote)
- [ ] **10.5** Add confidence threshold (70%)
- [ ] **10.6** Integrate LED status indicator
- [ ] **10.7** Add serial command: calibrate baseline
- [ ] **10.8** Create user documentation
- [ ] **10.9** Final test: 100 predictions (33 per class)
- [ ] **10.10** Generate final confusion matrix
- [ ] **10.11** Archive all files: models, reports, code
- [ ] **10.12** Verify: Production ready ✅

---

## Verification Checkpoints

- **After Step 1**: CSV has 3 columns, ~750 rows, no NaN, labels balanced
- **After Step 2**: Feature CSV has 10 feature columns, ~1500 windows, all finite values
- **After Step 3**: Can visually distinguish classes in plots, F-stat >10 for key features
- **After Step 4**: Model achieves ≥92% test accuracy, no class <85% recall
- **After Step 5**: Understand why model fails, top 5 features account for 80%+ importance
- **After Step 6**: Live testing shows ≥90% accuracy, clean response to substance changes
- **After Step 7**: C++ predictions match Python predictions (all test samples within 1% error)
- **After Step 8**: ESP32 compiles without errors, feature extraction verified on known data
- **After Step 9**: ESP32 achieves ≥87% accuracy, inference <30ms, no memory leaks
- **After Step 10**: Production-ready firmware, documented, validated on 100+ real samples

---

## Key Decisions

- ✅ **VOC-only features**: Excludes temp/pressure/humidity to reduce noise
- ✅ **10-sample window**: 30s response time, optimal stability
- ✅ **10 statistical features**: Comprehensive without redundancy
- ✅ **Data augmentation**: Triples dataset to ~1500 samples
- ✅ **Laptop validation first**: De-risks ESP32 deployment
- ✅ **Integer quantization**: 50% memory reduction, 2-3× faster inference

---

**Model Target**: Random Forest (50 trees, max_depth=10)
- Memory: ~75KB
- Inference: 15-25ms
- Accuracy: 92%+ (laptop), 87%+ (ESP32)
