#!/usr/bin/env python3
"""
BME688 VOC Live Classifier - Phase 6
Real-time classification using trained model and live sensor data
Connects to ESP32 via serial and predicts gas classes
"""

import serial
import time
import pickle
import numpy as np
import pandas as pd
from collections import deque
from scipy import stats
from datetime import datetime
from pathlib import Path

# Configuration
SERIAL_PORT = 'COM6'
BAUD_RATE = 115200
MODEL_FILE = 'best_model.pkl'
SCALER_FILE = 'scaler.pkl'
WINDOW_SIZE = 5  # Reduced for faster response (5 sec vs 10 sec)
PREDICTION_INTERVAL = 1  # Predict every second once buffer is full

# Output
VALIDATION_LOG = 'live_validation_results.csv'

class VOCFeatureExtractor:
    """Extract VOC features from time-series windows"""
    
    def __init__(self, window_size=10):
        self.window_size = window_size
        self.buffer = deque(maxlen=window_size)
    
    def add_sample(self, gas_resistance):
        """Add a new sample to the buffer"""
        self.buffer.append(gas_resistance)
    
    def is_ready(self):
        """Check if buffer has enough samples"""
        return len(self.buffer) == self.window_size
    
    def extract_features(self):
        """Extract 10 statistical features from current window"""
        if not self.is_ready():
            return None
        
        window = np.array(self.buffer)
        features = {}
        
        # Basic statistics
        features['mean'] = np.mean(window)
        features['median'] = np.median(window)
        features['std'] = np.std(window)
        features['min'] = np.min(window)
        features['max'] = np.max(window)
        
        # Distribution features
        features['range'] = features['max'] - features['min']
        features['cv'] = features['std'] / features['mean'] if features['mean'] != 0 else 0
        
        # Shape features
        features['skewness'] = stats.skew(window)
        features['kurtosis'] = stats.kurtosis(window)
        
        # Trend feature
        x = np.arange(len(window))
        slope, _ = np.polyfit(x, window, 1)
        features['slope'] = slope
        
        # Return as array in correct order
        return np.array([
            features['mean'], features['median'], features['std'],
            features['min'], features['max'], features['range'],
            features['cv'], features['skewness'], features['kurtosis'],
            features['slope']
        ])
    
    def get_buffer_stats(self):
        """Get current buffer statistics for display"""
        if len(self.buffer) == 0:
            return {'mean': 0, 'std': 0, 'count': 0}
        
        window = np.array(self.buffer)
        return {
            'mean': np.mean(window),
            'std': np.std(window),
            'count': len(self.buffer)
        }

class SerialReader:
    """Read sensor data from ESP32 serial port"""
    
    def __init__(self, port, baud_rate):
        self.port = port
        self.baud_rate = baud_rate
        self.ser = None
    
    def connect(self):
        """Connect to serial port"""
        try:
            self.ser = serial.Serial(self.port, self.baud_rate, timeout=1)
            time.sleep(2)  # Wait for connection to stabilize
            # Flush any existing data
            self.ser.reset_input_buffer()
            return True
        except serial.SerialException as e:
            print(f"❌ Error connecting to {self.port}: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from serial port"""
        if self.ser and self.ser.is_open:
            self.ser.close()
    
    def read_line(self):
        """Read one line from serial"""
        if not self.ser or not self.ser.is_open:
            return None
        
        try:
            if self.ser.in_waiting > 0:
                line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                return line
        except Exception as e:
            print(f"⚠️  Read error: {e}")
        
        return None
    
    def parse_sensor_data(self, line):
        """
        Parse sensor data from serial line
        Expected format: "95s | 27.83 | 1004.33 | 57.14 | 16343.21 | L0"
        Returns: (timestamp_s, temperature, pressure, humidity, gas_resistance, label)
        """
        try:
            # Split by pipe character
            parts = [p.strip() for p in line.split('|')]
            
            if len(parts) >= 5:
                # Extract values
                time_str = parts[0].replace('s', '')
                timestamp_s = float(time_str)
                temperature = float(parts[1])
                pressure = float(parts[2])
                humidity = float(parts[3])
                gas_resistance = float(parts[4])
                
                # Extract label if present
                label = None
                if len(parts) >= 6:
                    label_str = parts[5].strip()
                    if label_str.startswith('L'):
                        label = int(label_str[1:])
                
                return {
                    'timestamp_s': timestamp_s,
                    'temperature': temperature,
                    'pressure': pressure,
                    'humidity': humidity,
                    'gas_resistance': gas_resistance,
                    'label': label
                }
        except (ValueError, IndexError) as e:
            pass  # Ignore unparseable lines
        
        return None

class LiveClassifier:
    """Real-time VOC classifier"""
    
    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_extractor = VOCFeatureExtractor(WINDOW_SIZE)
        self.serial_reader = None
        self.predictions = []
        self.start_time = None
    
    def load_model(self):
        """Load trained model and scaler"""
        print(f"\n{'='*60}")
        print("LOADING MODEL")
        print(f"{'='*60}")
        
        if not Path(MODEL_FILE).exists():
            print(f"❌ ERROR: {MODEL_FILE} not found!")
            print("Please run train_voc_classifier.py first (Phase 4)")
            return False
        
        if not Path(SCALER_FILE).exists():
            print(f"❌ ERROR: {SCALER_FILE} not found!")
            return False
        
        with open(MODEL_FILE, 'rb') as f:
            self.model = pickle.load(f)
        
        with open(SCALER_FILE, 'rb') as f:
            self.scaler = pickle.load(f)
        
        print(f"✅ Loaded model: {self.model.__class__.__name__}")
        print(f"   Trees: {self.model.n_estimators}")
        print(f"   Max depth: {self.model.max_depth}")
        print(f"   Classes: {', '.join(self.model.classes_)}")
        
        return True
    
    def connect_serial(self):
        """Connect to ESP32 serial port"""
        print(f"\n{'='*60}")
        print("CONNECTING TO ESP32")
        print(f"{'='*60}")
        
        self.serial_reader = SerialReader(SERIAL_PORT, BAUD_RATE)
        
        if self.serial_reader.connect():
            print(f"✅ Connected to {SERIAL_PORT} @ {BAUD_RATE} baud")
            return True
        else:
            print(f"❌ Failed to connect to {SERIAL_PORT}")
            print(f"\nTroubleshooting:")
            print(f"  1. Check ESP32 is connected via USB")
            print(f"  2. Verify correct COM port (check Device Manager)")
            print(f"  3. Close any other programs using the serial port")
            print(f"  4. Try unplugging and replugging the ESP32")
            return False
    
    def predict(self, features):
        """Make prediction using trained model"""
        # Scale features
        features_scaled = self.scaler.transform(features.reshape(1, -1))
        
        # Predict class
        prediction = self.model.predict(features_scaled)[0]
        
        # Get probabilities
        probabilities = self.model.predict_proba(features_scaled)[0]
        confidence = np.max(probabilities)
        
        # Get per-class probabilities
        class_probs = dict(zip(self.model.classes_, probabilities))
        
        return prediction, confidence, class_probs
    
    def display_prediction(self, prediction, confidence, class_probs, gas_resistance):
        """Display prediction results"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        print(f"\n{'='*60}")
        print(f"PREDICTION @ {timestamp}")
        print(f"{'='*60}")
        print(f"  Gas Resistance: {gas_resistance:>12,.2f} Ω")
        print(f"\n  Predicted Class: {prediction}")
        print(f"  Confidence:      {confidence*100:>6.2f}%")
        print(f"\n  Class Probabilities:")
        for cls in sorted(class_probs.keys()):
            prob = class_probs[cls]
            bar_length = int(prob * 40)
            bar = '█' * bar_length
            print(f"    {cls:20s}: {prob*100:>6.2f}% {bar}")
    
    def run(self):
        """Main execution loop"""
        print("\n" + "="*60)
        print("BME688 VOC LIVE CLASSIFIER - PHASE 6")
        print("="*60)
        
        # Load model
        if not self.load_model():
            return
        
        # Connect to serial
        if not self.connect_serial():
            return
        
        print(f"\n{'='*60}")
        print("LIVE CLASSIFICATION MODE")
        print(f"{'='*60}")
        print(f"  Window size: {WINDOW_SIZE} samples")
        print(f"  Prediction interval: {PREDICTION_INTERVAL}s")
        print(f"\n  Instructions:")
        print(f"    - Wait for buffer to fill ({WINDOW_SIZE} samples)")
        print(f"    - Predictions will display automatically")
        print(f"    - Press Ctrl+C to stop and save results")
        print(f"\n  Collecting samples...")
        
        self.start_time = time.time()
        last_prediction_time = 0
        sample_count = 0
        
        try:
            while True:
                # Read serial data
                line = self.serial_reader.read_line()
                
                if line:
                    # Try to parse sensor data
                    data = self.serial_reader.parse_sensor_data(line)
                    
                    if data:
                        # Add to buffer
                        self.feature_extractor.add_sample(data['gas_resistance'])
                        sample_count += 1
                        
                        # Display progress
                        buffer_stats = self.feature_extractor.get_buffer_stats()
                        status = f"  [{buffer_stats['count']:2d}/{WINDOW_SIZE}] Gas: {data['gas_resistance']:>12,.2f} Ω"
                        
                        if self.feature_extractor.is_ready():
                            status += " [READY]"
                        
                        print(status, end='\r')
                        
                        # Check if ready to predict
                        current_time = time.time()
                        if (self.feature_extractor.is_ready() and 
                            current_time - last_prediction_time >= PREDICTION_INTERVAL):
                            
                            # Extract features
                            features = self.feature_extractor.extract_features()
                            
                            # Make prediction
                            prediction, confidence, class_probs = self.predict(features)
                            
                            # Display prediction
                            self.display_prediction(prediction, confidence, class_probs, 
                                                   data['gas_resistance'])
                            
                            # Record prediction
                            self.predictions.append({
                                'timestamp': datetime.now().isoformat(),
                                'elapsed_s': current_time - self.start_time,
                                'gas_resistance': data['gas_resistance'],
                                'predicted_class': prediction,
                                'confidence': confidence,
                                **{f'prob_{cls}': class_probs[cls] for cls in self.model.classes_}
                            })
                            
                            last_prediction_time = current_time
                            
                            print()  # New line after prediction
                
                time.sleep(0.1)  # Small delay to prevent CPU spinning
        
        except KeyboardInterrupt:
            print("\n\n⚠️  Stopped by user")
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Cleanup and save results"""
        print(f"\n{'='*60}")
        print("CLEANUP & RESULTS")
        print(f"{'='*60}")
        
        # Disconnect serial
        if self.serial_reader:
            self.serial_reader.disconnect()
            print(f"✅ Disconnected from serial port")
        
        # Save predictions
        if self.predictions:
            df = pd.DataFrame(self.predictions)
            df.to_csv(VALIDATION_LOG, index=False)
            print(f"✅ Saved {len(self.predictions)} predictions to {VALIDATION_LOG}")
            
            # Summary statistics
            print(f"\n{'='*60}")
            print("PREDICTION SUMMARY")
            print(f"{'='*60}")
            print(f"  Total predictions: {len(self.predictions)}")
            print(f"  Average confidence: {df['confidence'].mean()*100:.2f}%")
            print(f"\n  Class distribution:")
            class_counts = df['predicted_class'].value_counts()
            for cls, count in class_counts.items():
                percentage = (count / len(df)) * 100
                print(f"    {cls:20s}: {count:3d} ({percentage:5.1f}%)")
        else:
            print(f"⚠️  No predictions recorded")
        
        print(f"\n{'='*60}")
        print("PHASE 6 COMPLETE ✅")
        print(f"{'='*60}")
        print(f"\nNext steps:")
        print(f"  1. Review {VALIDATION_LOG}")
        print(f"  2. Manually validate predictions against known substances")
        print(f"  3. If accuracy ≥90%, proceed to Phase 7 (C++ export)")
        print()

def main():
    """Main entry point"""
    classifier = LiveClassifier()
    classifier.run()

if __name__ == "__main__":
    main()
