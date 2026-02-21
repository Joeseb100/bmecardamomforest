/**
 * VOC Feature Extractor for ESP32
 * Extracts statistical features from BME688 gas resistance time series
 * 
 * Features computed (10 total):
 * [0] mean       - Average gas resistance
 * [1] median     - Middle value
 * [2] std        - Standard deviation
 * [3] min        - Minimum value
 * [4] max        - Maximum value
 * [5] range      - max - min
 * [6] cv         - Coefficient of variation (std/mean)
 * [7] skewness   - Distribution asymmetry
 * [8] kurtosis   - Distribution tailedness
 * [9] slope      - Linear regression slope
 */

#pragma once
#include <Arduino.h>
#include <cmath>

#define WINDOW_SIZE 10
#define N_FEATURES 10

/**
 * Circular buffer for gas resistance samples
 * Optimized for fixed-size window with minimal memory overhead
 */
class CircularBuffer {
private:
    float buffer[WINDOW_SIZE];
    uint8_t head;
    uint8_t count;
    
public:
    CircularBuffer() : head(0), count(0) {}
    
    /**
     * Add new sample to buffer
     */
    void add(float value) {
        buffer[head] = value;
        head = (head + 1) % WINDOW_SIZE;
        if (count < WINDOW_SIZE) {
            count++;
        }
    }
    
    /**
     * Check if buffer has enough samples for feature extraction
     */
    bool isFull() const {
        return count == WINDOW_SIZE;
    }
    
    /**
     * Reset buffer
     */
    void clear() {
        head = 0;
        count = 0;
    }
    
    /**
     * Get current sample count
     */
    uint8_t getCount() const {
        return count;
    }
    
    /**
     * Get sample at logical index (0 = oldest, WINDOW_SIZE-1 = newest)
     */
    float get(uint8_t index) const {
        if (index >= count) return 0.0f;
        uint8_t physical_idx = (head - count + index + WINDOW_SIZE) % WINDOW_SIZE;
        return buffer[physical_idx];
    }
    
    /**
     * Copy buffer to array in chronological order (oldest to newest)
     */
    void copyTo(float* dest) const {
        for (uint8_t i = 0; i < count; i++) {
            dest[i] = get(i);
        }
    }
};

/**
 * StandardScaler - normalizes features using pre-computed mean/std
 * Formula: x_scaled = (x - mean) / std
 */
class StandardScaler {
public:
    /**
     * Transform features in-place using standardization
     */
    static void transform(float* features) {
        // Scaler means (Cardamom + Mushroom training)
        static const float MEANS[N_FEATURES] = {
            78136.239994f, 78108.637120f, 302.776606f,
            77609.986868f, 78604.485212f, 978.627393f,
            0.003197f, -0.016007f, -0.622515f, 28.553347f
        };
        
        // Scaler standard deviations (Cardamom + Mushroom training)
        static const float STDS[N_FEATURES] = {
            48571.521125f, 48545.236772f, 304.612538f,
            48182.014621f, 48935.182099f, 958.323229f,
            0.002208f, 0.580481f, 0.775704f, 118.119337f
        };
        
        for (uint8_t i = 0; i < N_FEATURES; i++) {
            features[i] = (features[i] - MEANS[i]) / STDS[i];
        }
    }
};

/**
 * Feature extraction from gas resistance time series
 * Computes 10 statistical features for ML classification
 */
class FeatureExtractor {
private:
    /**
     * Quick sort helper for median calculation
     */
    static void quickSort(float* arr, int low, int high) {
        if (low < high) {
            float pivot = arr[high];
            int i = low - 1;
            
            for (int j = low; j < high; j++) {
                if (arr[j] <= pivot) {
                    i++;
                    float temp = arr[i];
                    arr[i] = arr[j];
                    arr[j] = temp;
                }
            }
            
            float temp = arr[i + 1];
            arr[i + 1] = arr[high];
            arr[high] = temp;
            
            int pi = i + 1;
            quickSort(arr, low, pi - 1);
            quickSort(arr, pi + 1, high);
        }
    }
    
public:
    /**
     * Extract all 10 features from buffer
     * @param buffer - CircularBuffer with gas resistance samples
     * @param features - Output array of 10 features
     */
    static void extract(const CircularBuffer& buffer, float* features) {
        if (!buffer.isFull()) {
            // Return zeros if buffer not full
            for (uint8_t i = 0; i < N_FEATURES; i++) {
                features[i] = 0.0f;
            }
            return;
        }
        
        // Copy buffer to working array
        float data[WINDOW_SIZE];
        buffer.copyTo(data);
        
        // [0] Mean
        float mean = 0.0f;
        for (uint8_t i = 0; i < WINDOW_SIZE; i++) {
            mean += data[i];
        }
        mean /= WINDOW_SIZE;
        features[0] = mean;
        
        // [1] Median - requires sorted copy
        float sorted[WINDOW_SIZE];
        for (uint8_t i = 0; i < WINDOW_SIZE; i++) {
            sorted[i] = data[i];
        }
        quickSort(sorted, 0, WINDOW_SIZE - 1);
        features[1] = (sorted[WINDOW_SIZE/2 - 1] + sorted[WINDOW_SIZE/2]) / 2.0f;
        
        // [3] Min and [4] Max
        float minVal = data[0];
        float maxVal = data[0];
        for (uint8_t i = 1; i < WINDOW_SIZE; i++) {
            if (data[i] < minVal) minVal = data[i];
            if (data[i] > maxVal) maxVal = data[i];
        }
        features[3] = minVal;
        features[4] = maxVal;
        
        // [5] Range
        features[5] = maxVal - minVal;
        
        // [2] Standard deviation
        float variance = 0.0f;
        for (uint8_t i = 0; i < WINDOW_SIZE; i++) {
            float diff = data[i] - mean;
            variance += diff * diff;
        }
        variance /= WINDOW_SIZE;
        float std = sqrtf(variance);
        features[2] = std;
        
        // [6] Coefficient of variation
        features[6] = (mean != 0.0f) ? (std / mean) : 0.0f;
        
        // [7] Skewness (3rd moment)
        float skew = 0.0f;
        if (std > 0.0f) {
            for (uint8_t i = 0; i < WINDOW_SIZE; i++) {
                float z = (data[i] - mean) / std;
                skew += z * z * z;
            }
            skew /= WINDOW_SIZE;
        }
        features[7] = skew;
        
        // [8] Kurtosis (4th moment) - excess kurtosis (subtract 3)
        float kurt = 0.0f;
        if (std > 0.0f) {
            for (uint8_t i = 0; i < WINDOW_SIZE; i++) {
                float z = (data[i] - mean) / std;
                float z2 = z * z;
                kurt += z2 * z2;
            }
            kurt = (kurt / WINDOW_SIZE) - 3.0f;
        }
        features[8] = kurt;
        
        // [9] Slope (linear regression)
        // y = mx + b, where m = slope
        // Using least squares: m = (n*sum(xy) - sum(x)*sum(y)) / (n*sum(x^2) - (sum(x))^2)
        float sumX = 0.0f, sumY = 0.0f, sumXY = 0.0f, sumX2 = 0.0f;
        for (uint8_t i = 0; i < WINDOW_SIZE; i++) {
            float x = (float)i;
            float y = data[i];
            sumX += x;
            sumY += y;
            sumXY += x * y;
            sumX2 += x * x;
        }
        
        float denominator = (WINDOW_SIZE * sumX2 - sumX * sumX);
        float slope = (denominator != 0.0f) ? 
                      ((WINDOW_SIZE * sumXY - sumX * sumY) / denominator) : 0.0f;
        features[9] = slope;
    }
};
