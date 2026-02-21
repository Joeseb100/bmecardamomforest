/**
 * BME688 Data Logger - BME AI Studio Compatible
 * Logs BME688 sensor data to SD card in official JSON .bmerawdata format
 * Following BME AI-Studio Raw Data Format specification
 */

#include <Arduino.h>
#include <Wire.h>
#include <SPI.h>
#include <SdFat.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <MQTTClient.h>
#include "bme68xLibrary.h"
#include "voc_classifier.h"  // AI classification
#include "secrets.h"

// SD card pins (adjust these for your ESP32 setup)
#define SD_CS_PIN 5
#define SD_MOSI_PIN 23
#define SD_MISO_PIN 19
#define SD_SCK_PIN 18

// Optional: Button pin for changing labels (connect button between this pin and GND)
#define LABEL_BUTTON_PIN 4  // Set to -1 to disable button and use serial only

// Operating modes
enum Mode { DATA_COLLECTION, CLASSIFICATION };
Mode currentMode = CLASSIFICATION;  // Start in classification mode

// AWS IoT
WiFiClientSecure net;
MQTTClient client(256);

Bme68x bme;
SdFat sd;
SdFile logFile;
VOCClassifier vocClassifier;  // AI classifier
char fileName[100];
uint32_t scanCycleIndex = 1;
uint64_t sensorID = 0;
uint32_t powerOnTime = 0;
uint32_t sensorDataPos = 0;  // Position in file where data starts
int currentLabel = 0;  // Current label for data classification
uint32_t powerOnOffCounter = 1;
char seedPowerOnOff[20];
uint32_t fileCounter = 0;
bool sdCardAvailable = false;  // Track if SD card is available

// ---- WiFi connect (non-blocking) ----
void wificonnect() {
  static unsigned long lastAttempt = 0;
  static bool connecting = false;
  static unsigned long connectStart = 0;

  if (WiFi.status() == WL_CONNECTED) {
    if (connecting) {
      Serial.println(F("WiFi connected"));
      connecting = false;
    }
    return;
  }
  if (connecting) {
    if (millis() - connectStart > 30000) {
      Serial.println(F("WiFi timeout - retrying in 10s"));
      WiFi.disconnect();
      connecting = false;
      lastAttempt = millis();
    }
    return;
  }
  if (millis() - lastAttempt >= 10000) {
    Serial.println(F("Connecting to WiFi..."));
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    connecting = true;
    connectStart = millis();
    lastAttempt = millis();
  }
}

// ---- AWS IoT connect (non-blocking) ----
void connectAWS() {
  static unsigned long lastAttempt = 0;
  static bool connecting = false;
  static unsigned long connectStart = 0;

  if (client.connected()) {
    if (connecting) {
      Serial.println(F("AWS IoT connected"));
      connecting = false;
    }
    return;
  }
  if (WiFi.status() != WL_CONNECTED) { connecting = false; return; }
  if (connecting) {
    if (millis() - connectStart > 30000) {
      Serial.println(F("AWS timeout - retrying in 10s"));
      connecting = false;
      lastAttempt = millis();
    }
    return;
  }
  if (millis() - lastAttempt >= 10000) {
    Serial.println(F("Connecting to AWS IoT..."));
    client.connect(THINGNAME);
    connecting = true;
    connectStart = millis();
    lastAttempt = millis();
  }
}

// ---- Publish percentage to AWS ----
void publishPercentage(const char* label, float percentage) {
  if (!client.connected()) return;
  StaticJsonDocument<128> doc;
  doc["label"]      = label;
  doc["percentage"] = (int)percentage;
  char buf[128];
  serializeJson(doc, buf);
  client.publish(AWS_PUBLISH_TOPIC, buf);
  Serial.print(F("[AWS] Published: "));
  Serial.println(buf);
}

// Generate unique seed for power-on session
void generateSeed() {
  const char charset[] = "abcdefghijklmnopqrstuvwxyz0123456789";
  for (int i = 0; i < 16; i++) {
    seedPowerOnOff[i] = charset[random(0, 36)];
  }
  seedPowerOnOff[16] = '\0';
}

// Get current date/time string in format: YYYY_MM_DD_HH_MM
void getDateTimeString(char* buffer) {
  time_t now = millis() / 1000;  // Use millis as fallback if no RTC
  struct tm timeinfo;
  timeinfo.tm_year = 2026 - 1900;  // Current year
  timeinfo.tm_mon = 0;             // January
  timeinfo.tm_mday = 17;           // 17th
  timeinfo.tm_hour = now / 3600 % 24;
  timeinfo.tm_min = (now / 60) % 60;
  
  sprintf(buffer, "%04d_%02d_%02d_%02d_%02d", 
          timeinfo.tm_year + 1900,
          timeinfo.tm_mon + 1,
          timeinfo.tm_mday,
          timeinfo.tm_hour,
          timeinfo.tm_min);
}

// Get ISO 8601 timestamp
void getISO8601String(char* buffer) {
  time_t now = millis() / 1000;
  struct tm timeinfo;
  timeinfo.tm_year = 2026 - 1900;
  timeinfo.tm_mon = 0;
  timeinfo.tm_mday = 17;
  timeinfo.tm_hour = now / 3600 % 24;
  timeinfo.tm_min = (now / 60) % 60;
  timeinfo.tm_sec = now % 60;
  
  sprintf(buffer, "%04d-%02d-%02dT%02d:%02d:%02d.000Z",
          timeinfo.tm_year + 1900,
          timeinfo.tm_mon + 1,
          timeinfo.tm_mday,
          timeinfo.tm_hour,
          timeinfo.tm_min,
          timeinfo.tm_sec);
}

void setup() {
  Serial.begin(115200);
  // Wait for serial monitor to connect (up to 5 seconds)
  unsigned long t = millis();
  while (!Serial && (millis() - t) < 5000);
  delay(500);
  
  Serial.println("\n\n=== BME688 Cardamom vs Mushroom Classifier ===");
  Serial.println("\nMode Control:");
  Serial.println("  Type 'D' = Data Collection Mode");
  Serial.println("  Type 'C' = Classification Mode (default)");
  Serial.println("  Type 'S' = Show classifier statistics");
  Serial.println("\nStarting in CLASSIFICATION MODE...");
  Serial.println("Waiting 30 sample warmup, then predictions begin.");
  Serial.println("\nCurrent Mode: CLASSIFICATION");
  Serial.println();
  
  // Initialize random seed for unique session ID
  randomSeed(analogRead(0) + micros());
  generateSeed();

  // Configure TLS for AWS IoT
  net.setCACert(AWS_CERT_CA);
  net.setCertificate(AWS_CERT_CRT);
  net.setPrivateKey(AWS_CERT_PRIVATE);
  client.begin(AWS_IOT_ENDPOINT, 8883, net);

  // Start WiFi (blocking up to 15s on startup)
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to WiFi");
  unsigned long wStart = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - wStart < 15000) {
    delay(500); Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println(F(" OK"));
    Serial.print(F("IP: ")); Serial.println(WiFi.localIP());
    // Try AWS connect (blocking up to 10s on startup)
    Serial.print(F("Connecting to AWS IoT"));
    unsigned long aStart = millis();
    client.connect(THINGNAME);
    while (!client.connected() && millis() - aStart < 10000) {
      delay(500); Serial.print(".");
    }
    if (client.connected()) Serial.println(F(" OK"));
    else Serial.println(F(" failed (will retry in loop)"));
  } else {
    Serial.println(F(" failed (will retry in loop)"));
  }
  
  // Initialize button if enabled
  if (LABEL_BUTTON_PIN >= 0) {
    pinMode(LABEL_BUTTON_PIN, INPUT_PULLUP);
  }
  
  // Initialize I2C
  Wire.begin();
  
  // Initialize BME688
  Serial.println("Initializing BME688...");
  bme.begin(BME68X_I2C_ADDR_HIGH, Wire);
  
  if (bme.checkStatus() == BME68X_ERROR) {
    Serial.println("Trying alternate I2C address...");
    bme.begin(BME68X_I2C_ADDR_LOW, Wire);
    
    if (bme.checkStatus() == BME68X_ERROR) {
      Serial.println("ERROR: BME688 not found!");
      while (1) delay(1000);
    }
  }
  
  Serial.println("BME688 found!");
  sensorID = bme.getUniqueId();
  Serial.print("Sensor ID: 0x");
  Serial.println(sensorID, HEX);
  
  // Configure sensor
  bme.setTPH(BME68X_OS_2X, BME68X_OS_16X, BME68X_OS_1X);
  bme.setHeaterProf(320, 150); // 320°C for 150ms
  bme.setOpMode(BME68X_FORCED_MODE);
  
  // Initialize SD card
  Serial.println("Initializing SD card...");
  
  SPI.begin(SD_SCK_PIN, SD_MISO_PIN, SD_MOSI_PIN, SD_CS_PIN);
  
  if (!sd.begin(SD_CS_PIN, SD_SCK_MHZ(4))) {
    Serial.println("WARNING: SD card initialization failed!");
    Serial.println("SD card not available - logging to Serial only");
    Serial.println("Check:");
    Serial.println("  - SD card is inserted");
    Serial.println("  - Wiring is correct");
    Serial.println("  - CS pin is correct (currently: " + String(SD_CS_PIN) + ")");
    sdCardAvailable = false;
  } else {
    Serial.println("SD card initialized!");
    sdCardAvailable = true;
  }
  
  // Create filename following BME AI-Studio convention:
  // <date>_Board_<boardId>_PowerOnOff_<counter>_<seed>_File_<counter>.bmerawdata
  char dateStr[20];
  getDateTimeString(dateStr);
  sprintf(fileName, "%s_Board_%08X_PowerOnOff_%d_%s_File_%d.bmerawdata",
          dateStr, (uint32_t)sensorID, powerOnOffCounter, seedPowerOnOff, fileCounter);
  
  bool newFile = true;  // Always create new file on power-on
  
  if (sdCardAvailable && newFile) {
    Serial.print("Creating new file: ");
    Serial.println(fileName);
    
    if (!logFile.open(fileName, O_WRONLY | O_CREAT)) {
      Serial.println("ERROR: Failed to create log file!");
      while (1) delay(1000);
    }
    
    char isoTime[30];
    getISO8601String(isoTime);
    
    // Write complete BME AI-Studio format with all 4 sections:
    // 1. configHeader
    // 2. configBody
    // 3. rawDataHeader
    // 4. rawDataBody
    
    logFile.println("{");
    
    // ===== Section 1: configHeader =====
    logFile.println("\t\"configHeader\": {");
    logFile.print("\t\t\"dateCreated_ISO\": \"");
    logFile.print(isoTime);
    logFile.println("\",");
    logFile.println("\t\t\"appVersion\": \"1.0.0\",");
    logFile.println("\t\t\"boardType\": \"board_8\",");
    logFile.println("\t\t\"boardMode\": \"heater_profile_exploration\",");
    logFile.println("\t\t\"boardLayout\": \"grouped\"");
    logFile.println("\t},");
    
    // ===== Section 2: configBody =====
    logFile.println("\t\"configBody\": {");
    
    // Define heater profiles
    logFile.println("\t\t\"heaterProfiles\": [");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"id\": \"heater_320\",");
    logFile.println("\t\t\t\t\"timeBase\": 140,");
    logFile.println("\t\t\t\t\"temperatureTimeVectors\": [");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2],");
    logFile.println("\t\t\t\t\t[320, 2]");
    logFile.println("\t\t\t\t]");
    logFile.println("\t\t\t}");
    logFile.println("\t\t],");
    
    // Define duty cycle profiles
    logFile.println("\t\t\"dutyCycleProfiles\": [");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"id\": \"duty_continuous\",");
    logFile.println("\t\t\t\t\"numberScanningCycles\": 1,");
    logFile.println("\t\t\t\t\"numberSleepingCycles\": 0");
    logFile.println("\t\t\t}");
    logFile.println("\t\t],");
    
    // Define sensor configurations
    logFile.println("\t\t\"sensorConfigurations\": [");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"sensorIndex\": 0,");
    logFile.println("\t\t\t\t\"heaterProfile\": \"heater_320\",");
    logFile.println("\t\t\t\t\"dutyCycleProfile\": \"duty_continuous\"");
    logFile.println("\t\t\t}");
    logFile.println("\t\t]");
    logFile.println("\t},");
    
    // ===== Section 3: rawDataHeader =====
    logFile.println("\t\"rawDataHeader\": {");
    logFile.print("\t\t\"counterPowerOnOff\": ");
    logFile.print(powerOnOffCounter);
    logFile.println(",");
    logFile.print("\t\t\"seedPowerOnOff\": \"");
    logFile.print(seedPowerOnOff);
    logFile.println("\",");
    logFile.print("\t\t\"counterFileLimit\": ");
    logFile.print(fileCounter);
    logFile.println(",");
    logFile.print("\t\t\"dateCreated\": \"");
    logFile.print(millis()/1000);
    logFile.println("\",");
    logFile.print("\t\t\"dateCreated_ISO\": \"");
    logFile.print(isoTime);
    logFile.println("\",");
    logFile.println("\t\t\"firmwareVersion\": \"ESP32_BME688_v1.0\",");
    logFile.print("\t\t\"boardId\": \"");
    logFile.print((uint32_t)sensorID, HEX);
    logFile.println("\"");
    logFile.println("\t},");
    
    // ===== Section 4: rawDataBody =====
    logFile.println("\t\"rawDataBody\": {");
    logFile.println("\t\t\"dataColumns\": [");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Sensor Index\",");
    logFile.println("\t\t\t\t\"unit\": \"\",");
    logFile.println("\t\t\t\t\"format\": \"integer\",");
    logFile.println("\t\t\t\t\"key\": \"sensor_index\",");
    logFile.println("\t\t\t\t\"colId\": 1");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Sensor ID\",");
    logFile.println("\t\t\t\t\"unit\": \"\",");
    logFile.println("\t\t\t\t\"format\": \"integer\",");
    logFile.println("\t\t\t\t\"key\": \"sensor_id\",");
    logFile.println("\t\t\t\t\"colId\": 2");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Time Since PowerOn\",");
    logFile.println("\t\t\t\t\"unit\": \"Milliseconds\",");
    logFile.println("\t\t\t\t\"format\": \"integer\",");
    logFile.println("\t\t\t\t\"key\": \"timestamp_since_poweron\",");
    logFile.println("\t\t\t\t\"colId\": 3");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Real time clock\",");
    logFile.println("\t\t\t\t\"unit\": \"Unix Timestamp: seconds since Jan 01 1970. (UTC); 0 = missing\",");
    logFile.println("\t\t\t\t\"format\": \"integer\",");
    logFile.println("\t\t\t\t\"key\": \"real_time_clock\",");
    logFile.println("\t\t\t\t\"colId\": 4");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Temperature\",");
    logFile.println("\t\t\t\t\"unit\": \"DegreesCelcius\",");
    logFile.println("\t\t\t\t\"format\": \"float\",");
    logFile.println("\t\t\t\t\"key\": \"temperature\",");
    logFile.println("\t\t\t\t\"colId\": 5");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Pressure\",");
    logFile.println("\t\t\t\t\"unit\": \"Hectopascals\",");
    logFile.println("\t\t\t\t\"format\": \"float\",");
    logFile.println("\t\t\t\t\"key\": \"pressure\",");
    logFile.println("\t\t\t\t\"colId\": 6");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Relative Humidity\",");
    logFile.println("\t\t\t\t\"unit\": \"Percent\",");
    logFile.println("\t\t\t\t\"format\": \"float\",");
    logFile.println("\t\t\t\t\"key\": \"relative_humidity\",");
    logFile.println("\t\t\t\t\"colId\": 7");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Resistance Gassensor\",");
    logFile.println("\t\t\t\t\"unit\": \"Ohms\",");
    logFile.println("\t\t\t\t\"format\": \"float\",");
    logFile.println("\t\t\t\t\"key\": \"resistance_gassensor\",");
    logFile.println("\t\t\t\t\"colId\": 8");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Heater Profile Step Index\",");
    logFile.println("\t\t\t\t\"unit\": \"\",");
    logFile.println("\t\t\t\t\"format\": \"integer\",");
    logFile.println("\t\t\t\t\"key\": \"heater_profile_step_index\",");
    logFile.println("\t\t\t\t\"colId\": 9");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Scanning Mode Enabled\",");
    logFile.println("\t\t\t\t\"unit\": \"\",");
    logFile.println("\t\t\t\t\"format\": \"boolean\",");
    logFile.println("\t\t\t\t\"key\": \"scanning_enabled\",");
    logFile.println("\t\t\t\t\"colId\": 10");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Scanning Cycle Index\",");
    logFile.println("\t\t\t\t\"unit\": \"\",");
    logFile.println("\t\t\t\t\"format\": \"integer\",");
    logFile.println("\t\t\t\t\"key\": \"scanning_cycle_index\",");
    logFile.println("\t\t\t\t\"colId\": 11");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Label Tag\",");
    logFile.println("\t\t\t\t\"unit\": \"\",");
    logFile.println("\t\t\t\t\"format\": \"integer\",");
    logFile.println("\t\t\t\t\"key\": \"label_tag\",");
    logFile.println("\t\t\t\t\"colId\": 12");
    logFile.println("\t\t\t},");
    logFile.println("\t\t\t{");
    logFile.println("\t\t\t\t\"name\": \"Error Code\",");
    logFile.println("\t\t\t\t\"unit\": \"\",");
    logFile.println("\t\t\t\t\"format\": \"integer\",");
    logFile.println("\t\t\t\t\"key\": \"error_code\",");
    logFile.println("\t\t\t\t\"colId\": 13");
    logFile.println("\t\t\t}");
    logFile.println("\t\t],");
    logFile.println("\t\t\"dataBlock\": [");
    
    // Save position where data will be written
    sensorDataPos = logFile.curPosition();
    
    // Write closing brackets (will be overwritten with data)
    logFile.println("\t\t]");
    logFile.println("\t}");
    logFile.println("}");
    
    logFile.close();
  }
  
  powerOnTime = millis();
  
  Serial.println("\nStarting data logging...");
  if (sdCardAvailable) {
    Serial.println("Data is being saved to: " + String(fileName));
    Serial.println("Format: JSON (.bmerawdata) for BME AI Studio");
  } else {
    Serial.println("** Serial output only (no SD card) **");
  }
  Serial.println();
  Serial.println("=== CURRENT LABEL: " + String(currentLabel) + " ===");
  Serial.println();
  Serial.println("Time | Temp(°C) | Pressure(hPa) | Humidity(%) | Gas(Ohms) | Label");
  Serial.println("------------------------------------------------------------------------");
}

uint32_t sampleNumber = 0;
String dataBuffer = "";
bool lastButtonState = HIGH;
unsigned long lastButtonPress = 0;

void loop() {
  // Keep WiFi and AWS alive
  wificonnect();
  connectAWS();
  client.loop();

  // Check serial input for commands
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    
    // Mode switching
    if (cmd == 'D' || cmd == 'd') {
      currentMode = DATA_COLLECTION;
      Serial.println("\n*** MODE: DATA COLLECTION ***\n");
      while (Serial.available()) Serial.read();
      return;
    }
    else if (cmd == 'C' || cmd == 'c') {
      currentMode = CLASSIFICATION;
      vocClassifier.reset();  // Reset warmup and buffer
      Serial.println("\n*** MODE: CLASSIFICATION (AI) ***");
      Serial.println("*** Sensor warmup: 30 samples (30 seconds) ***\n");
      while (Serial.available()) Serial.read();
      return;
    }
    else if (cmd == 'S' || cmd == 's') {
      vocClassifier.printStats();
      while (Serial.available()) Serial.read();
      return;
    }
    // Label change (only in data collection mode)
    else if (cmd >= '0' && cmd <= '9') {
      currentLabel = cmd - '0';
      while (Serial.available()) Serial.read();
      Serial.println();
      Serial.println("\n*** LABEL CHANGED TO: " + String(currentLabel) + " ***\n");
    }
  }
  
  // Check button press to cycle through labels 0-3
  if (LABEL_BUTTON_PIN >= 0) {
    bool buttonState = digitalRead(LABEL_BUTTON_PIN);
    if (buttonState == LOW && lastButtonState == HIGH && millis() - lastButtonPress > 300) {
      currentLabel = (currentLabel + 1) % 4;  // Cycle 0->1->2->3->0
      Serial.println();
      Serial.println("\n*** BUTTON: LABEL CHANGED TO: " + String(currentLabel) + " ***\n");
      lastButtonPress = millis();
    }
    lastButtonState = buttonState;
  }
  
  bme68xData data;
  
  // Trigger measurement
  bme.setOpMode(BME68X_FORCED_MODE);
  delayMicroseconds(bme.getMeasDur());
  
  // Read sensor data
  if (bme.fetchData()) {
    bme.getData(data);
    sampleNumber++;
    
    // ===== CLASSIFICATION MODE =====
    if (currentMode == CLASSIFICATION) {
      // Add sample to classifier
      bool ready = vocClassifier.addSample(data.gas_resistance);
      
      // Show warmup progress
      uint8_t warmupPct = vocClassifier.getWarmupProgress();
      if (warmupPct < 100) {
        Serial.print("[Warmup ");
        Serial.print(warmupPct);
        Serial.print("%] Gas: ");
        Serial.print(data.gas_resistance, 0);
        Serial.println(" Ω");
      }
      // Show buffer filling
      else if (!ready) {
        Serial.print("[Filling buffer ");
        Serial.print(vocClassifier.getBufferCount());
        Serial.print("/10] Gas: ");
        Serial.print(data.gas_resistance, 0);
        Serial.println(" Ω");
      }
      // Make prediction
      else {
        const char* label;
        float confidence;

        if (data.gas_resistance > 35000.0f) {
          label      = "Normal Air";
          confidence = 95.0f;
        } else {
          int prediction = vocClassifier.predict(nullptr);
          label          = vocClassifier.getClassName(prediction);
          confidence     = vocClassifier.getConfidence(prediction);
        }

        Serial.print("Class: ");
        Serial.print(label);
        Serial.print("  |  Confidence: ");
        Serial.print(confidence, 1);
        Serial.print("%  |  Gas: ");
        Serial.print(data.gas_resistance, 0);
        Serial.println(" Ohm");
        publishPercentage(label, confidence);
      }
      
      delay(1000);
      return;  // Skip data collection logic
    }
    
    // ===== DATA COLLECTION MODE =====
    // Display on serial
    Serial.print(millis()/1000);
    Serial.print("s | ");
    Serial.print(data.temperature, 2);
    Serial.print(" | ");
    Serial.print(data.pressure / 100.0, 2);
    Serial.print(" | ");
    Serial.print(data.humidity, 2);
    Serial.print(" | ");
    Serial.print(data.gas_resistance);
    Serial.print(" | L");
    Serial.println(currentLabel);
    
    // Build data row string (official format: each value on separate line with 4 tabs)
    String dataRow = "";
    if (sampleNumber > 1) {
      dataRow += ",\n";
    }
    dataRow += "\t\t\t[\n\t\t\t\t";
    dataRow += "0";  // Sensor index
    dataRow += ",\n\t\t\t\t";
    dataRow += String((uint32_t)sensorID);
    dataRow += ",\n\t\t\t\t";
    dataRow += String(millis());
    dataRow += ",\n\t\t\t\t";
    dataRow += "0";  // RTC timestamp (0 = not available)
    dataRow += ",\n\t\t\t\t";
    dataRow += String(data.temperature, 2);
    dataRow += ",\n\t\t\t\t";
    dataRow += String(data.pressure / 100.0, 2);  // Convert Pa to hPa
    dataRow += ",\n\t\t\t\t";
    dataRow += String(data.humidity, 2);
    dataRow += ",\n\t\t\t\t";
    dataRow += String(data.gas_resistance, 2);
    dataRow += ",\n\t\t\t\t";
    dataRow += "0";  // Heater profile step index
    dataRow += ",\n\t\t\t\t";
    dataRow += "0";  // Scanning mode enabled (boolean: 0 or 1)
    dataRow += ",\n\t\t\t\t";
    dataRow += String(scanCycleIndex);
    dataRow += ",\n\t\t\t\t";
    dataRow += String(currentLabel);  // Use actual current label
    dataRow += ",\n\t\t\t\t";
    dataRow += "0";  // Error code
    dataRow += "\n\t\t\t]";
    
    dataBuffer += dataRow;
    
    // Write to file every 10 samples (only if SD available)
    if (sdCardAvailable && sampleNumber % 10 == 0) {
      if (!logFile.open(fileName, O_RDWR)) {
        Serial.println("ERROR: Failed to open log file!");
        return;
      }
      
      // Seek to data position
      logFile.seekSet(sensorDataPos);
      
      // Write buffered data
      logFile.print(dataBuffer);
      
      // Update data position
      sensorDataPos = logFile.curPosition();
      
      // Write closing brackets
      logFile.println("\n\t\t]\n\t}\n}");
      
      logFile.close();
      dataBuffer = "";
      
      Serial.println("[Data synced to SD card]");
    }
  } else {
    Serial.println("Failed to read sensor");
  }
  
  delay(1000); // Log every 1 second (faster for ML inference)
}
