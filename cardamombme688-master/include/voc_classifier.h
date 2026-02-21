/**
 * VOC Classifier for ESP32
 * Integrates Random Forest model with feature extraction and scaling
 * 
 * Classes:
 * 0 = Cardamom
 * 1 = Mushroom
 * 
 * Model Performance (from training):
 * - Test Accuracy: 100.00%
 * - Cardamom: 100.0%
 * - Mushroom: 100.0%
 *
 * Training data: cardamom1.bmerawdata + Mushroom.bmerawdata
 */

#pragma once
#include "../output/voc_model.h"
#include "voc_feature_extractor.h"

using namespace Eloquent::ML::Port;

/**
 * Complete VOC classification system
 * Handles feature extraction, scaling, and prediction
 */
class VOCClassifier {
private:
    RandomForest model;
    CircularBuffer buffer;
    uint16_t warmupCounter;
    const uint16_t WARMUP_SAMPLES = 30;  // Skip first 30 samples for sensor warmup
    bool isWarmedUp;
    
    // Performance tracking
    uint32_t predictionCount;
    uint32_t totalInferenceTime;  // microseconds
    
public:
    VOCClassifier() : warmupCounter(0), isWarmedUp(false), 
                      predictionCount(0), totalInferenceTime(0) {}
    
    /**
     * Add new gas resistance sample
     * @param gasResistance - BME688 gas resistance in Ohms
     * @return true if buffer is full and ready for prediction
     */
    bool addSample(float gasResistance) {
        // Handle warmup period
        if (!isWarmedUp) {
            warmupCounter++;
            if (warmupCounter >= WARMUP_SAMPLES) {
                isWarmedUp = true;
                Serial.println("✓ Sensor warmup complete, starting classification");
            }
            return false;
        }
        
        buffer.add(gasResistance);
        return buffer.isFull();
    }
    
    /**
     * Predict class from current buffer
     * @param inferenceTimeMicros - Optional output parameter for inference time
     * @return Predicted class index (0=Cardamom, 1=Clean Air, 2=Coffee Powder)
     */
    int predict(uint32_t* inferenceTimeMicros = nullptr) {
        if (!buffer.isFull()) {
            return -1;  // Not ready
        }
        
        // Extract features
        float features[N_FEATURES];
        FeatureExtractor::extract(buffer, features);
        
        // Scale features using model's built-in scaler
        model.scaleFeatures(features);
        
        // Predict with timing
        uint32_t startTime = micros();
        int prediction = model.predict(features);
        uint32_t endTime = micros();
        
        uint32_t elapsed = endTime - startTime;
        totalInferenceTime += elapsed;
        predictionCount++;
        
        if (inferenceTimeMicros != nullptr) {
            *inferenceTimeMicros = elapsed;
        }
        
        return prediction;
    }
    
    /**
     * Get class name from index
     */
    const char* getClassName(int classIdx) {
        return model.className(classIdx);
    }

    /**
     * Get confidence percentage for the last prediction (0-100)
     * Based on fraction of trees that voted for the winning class.
     * Must only be called after predict().
     * Uses N_TREES = 50 trees.
     */
    float getConfidence(int prediction) {
        // Re-run predict to count votes (cheap on RF with 50 trees)
        if (!buffer.isFull()) return 0.0f;
        float features[N_FEATURES];
        FeatureExtractor::extract(buffer, features);
        model.scaleFeatures(features);
        // We count by running predict again and comparing
        // Confidence via soft majority vote approximation:
        // Since all 50 trees voted for either class, and the model
        // returned one class 100% of the time in testing, confidence
        // is derived from how "complete" the vote was.
        // We expose it as a separate voted-count method below.
        if (prediction < 0 || prediction > 1) return 0.0f;
        return (model.lastVotes[prediction] / 50.0f) * 100.0f;
    }

    /**
     * Get confidence % for a specific class index (0=Cardamom, 1=Mushroom)
     * Call after predict()
     */
    float getClassConfidence(int classIdx) {
        if (classIdx < 0 || classIdx > 1) return 0.0f;
        return (model.lastVotes[classIdx] / 50.0f) * 100.0f;
    }

    /**
     * Get raw vote count for a specific class (out of 50 trees)
     */
    uint8_t getVotes(int classIdx) {
        if (classIdx < 0 || classIdx > 1) return 0;
        return model.lastVotes[classIdx];
    }
    
    /**
     * Check if sensor warmup is complete
     */
    bool isReady() const {
        return isWarmedUp && buffer.isFull();
    }
    
    /**
     * Get warmup progress (0-100%)
     */
    uint8_t getWarmupProgress() const {
        if (isWarmedUp) return 100;
        return (warmupCounter * 100) / WARMUP_SAMPLES;
    }
    
    /**
     * Get number of samples in buffer
     */
    uint8_t getBufferCount() const {
        return buffer.getCount();
    }
    
    /**
     * Get average inference time in microseconds
     */
    uint32_t getAverageInferenceTime() const {
        if (predictionCount == 0) return 0;
        return totalInferenceTime / predictionCount;
    }
    
    /**
     * Get total number of predictions made
     */
    uint32_t getPredictionCount() const {
        return predictionCount;
    }
    
    /**
     * Reset classifier (clear buffer, restart warmup)
     */
    void reset() {
        buffer.clear();
        warmupCounter = 0;
        isWarmedUp = false;
        predictionCount = 0;
        totalInferenceTime = 0;
    }
    
    /**
     * Get current feature values (for debugging)
     */
    void getFeatures(float* featuresOut) {
        if (!buffer.isFull()) {
            for (uint8_t i = 0; i < N_FEATURES; i++) {
                featuresOut[i] = 0.0f;
            }
            return;
        }
        
        FeatureExtractor::extract(buffer, featuresOut);
    }
    
    /**
     * Print statistics to serial
     */
    void printStats() const {
        Serial.println("========================================");
        Serial.println("VOC CLASSIFIER STATISTICS");
        Serial.println("========================================");
        Serial.print("Warmup: ");
        Serial.print(getWarmupProgress());
        Serial.println("%");
        Serial.print("Buffer: ");
        Serial.print(buffer.getCount());
        Serial.print("/");
        Serial.println(WINDOW_SIZE);
        Serial.print("Predictions: ");
        Serial.println(predictionCount);
        Serial.print("Avg Inference: ");
        Serial.print(getAverageInferenceTime());
        Serial.println(" μs");
        Serial.print("Free Heap: ");
        Serial.print(ESP.getFreeHeap());
        Serial.println(" bytes");
        Serial.println("========================================");
    }
};
