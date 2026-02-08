# BME688 PlatformIO Project Setup Guide

## Project Overview
This project is a BME688 sensor development kit implementation designed for the Adafruit ESP32 Feather Board. It includes data logging, BSEC library integration, and BLE communication features.

## Setup Steps Completed

### 1. ✅ Project Structure
The following structure has been created:
```
bme688/
├── platformio.ini        # Project configuration
├── include/              # Header files
│   ├── bme68x_datalogger.h
│   ├── bsec_datalogger.h
│   ├── label_provider.h
│   ├── led_controller.h
│   ├── sensor_manager.h
│   ├── ble_controller.h
│   ├── utils.h
│   └── demo_app.h
├── lib/                  # Custom libraries (add here if needed)
├── src/
│   └── main.cpp         # Main BME688 application code
└── test/                 # Test files
```

### 2. ✅ PlatformIO Configuration (platformio.ini)
- **Board**: Adafruit ESP32 Feather (`featheresp32`)
- **Platform**: espressif32
- **Framework**: Arduino
- **Monitor Speed**: 115200 baud
- **Upload Speed**: 921600 baud

### 3. ✅ Library Dependencies
The following libraries will be automatically installed:
- `boschsensortec/BSEC Software Library@^1.8.1492` - Bosch BSEC algorithm library
- `boschsensortec/BME68x Sensor Library@^1.1.40407` - BME688 sensor driver
- `bblanchon/ArduinoJson@^7.2.1` - JSON serialization
- `adafruit/RTClib@^2.1.4` - Real-time clock support
- `adafruit/Adafruit BusIO@^1.16.2` - I2C/SPI communication

### 4. ✅ Header Files Created
Placeholder header files have been created for all required modules. **Note**: These contain only declarations and will need implementation files.

## ⚠️ Important Next Steps

### Step 1: Create Implementation Files
You need to create `.cpp` implementation files in the `src/` or `lib/` directory for:
- `bme68x_datalogger.cpp`
- `bsec_datalogger.cpp`
- `label_provider.cpp`
- `led_controller.cpp`
- `sensor_manager.cpp`
- `ble_controller.cpp`
- `utils.cpp`
- `demo_app.cpp` (for comm_mux functions)

### Step 2: Hardware Configuration
Make sure you have:
- **BME688 sensor(s)** connected via I2C or SPI
- **SD card module** for data logging (connected via SPI)
- **DS3231 RTC module** for timestamping (connected via I2C)
- **LED** for status indication (configure pin in led_controller)
- Proper power supply (3.3V for BME688)

### Step 3: Pin Configuration
Update pin definitions in your code for:
- **SPI CS pins** for BME688 sensors
- **I2C address** for BME688 (default: 0x77 or 0x76)
- **SD card CS pin**
- **LED pin** for status indication

### Step 4: Configuration Files on SD Card
The application expects these files on the SD card:
- `.bmeconfig` - BME688 sensor configuration
- `.config` - BSEC algorithm configuration
- `.aiconfig` - AI model configuration
- `.labelinfo` - Label information for data logging

## Building the Project

### Option 1: Using PlatformIO CLI
```bash
cd c:\Users\jophi\OneDrive\Documents\PlatformIO\Projects\bme688
platformio run
```

### Option 2: Using VS Code
1. Open the PlatformIO extension in VS Code
2. Click on "Build" in the PlatformIO toolbar
3. Or press `Ctrl+Alt+B`

### Option 3: Using VS Code Task
Press `Ctrl+Shift+P` and type "Run Build Task", then select "PlatformIO: Build"

## Uploading to ESP32

### Via USB Cable:
```bash
platformio run --target upload
```

Or use the "Upload" button in the PlatformIO toolbar.

### Monitor Serial Output:
```bash
platformio device monitor
```
Or use the "Serial Monitor" button in the PlatformIO toolbar.

## Common Issues & Solutions

### Issue 1: Library Version Not Found
**Solution**: Check library versions on PlatformIO registry and update `platformio.ini`

### Issue 2: Missing Implementation Files
**Error**: `undefined reference to` errors during compilation
**Solution**: Create `.cpp` implementation files for all header declarations

### Issue 3: BME688 Not Found
**Solution**: 
- Check I2C address (use I2C scanner)
- Verify wiring (SDA, SCL, VCC, GND)
- Check pull-up resistors (4.7kΩ on SDA/SCL)

### Issue 4: SD Card Not Detected
**Solution**:
- Format SD card as FAT32
- Check CS pin configuration
- Verify SPI connections
- Try slower SPI speed

### Issue 5: BLE Not Working
**Solution**:
- Enable BLE in ESP32 config
- Check partition scheme (must support BLE)
- Update build flags in platformio.ini

## Testing the Setup

### 1. Serial Monitor Test
After uploading, open the serial monitor (115200 baud). You should see initialization messages.

### 2. Check for Errors
Look for error codes in the serial output:
- `EDK_OK (0)` = Success
- `EDK_SD_CARD_INIT_ERROR (-5)` = SD card not detected
- `EDK_SENSOR_INITIALIZATION_FAILED (-6)` = BME688 not found
- `EDK_SENSOR_CONFIG_MISSING_ERROR (-7)` = Config file missing

### 3. BLE Connection
Use a BLE scanner app (like nRF Connect) to:
- Find the BME688 device
- Connect and send commands
- View sensor data streaming

## Where to Get Complete Implementation

This code appears to be from the official Bosch Sensortec BME688 Development Kit. You can find the complete source code including all `.cpp` implementation files at:
- **GitHub**: Search for "BME688 Development Kit" or "BSEC2 Arduino"
- **Bosch Sensortec**: https://www.bosch-sensortec.com/software-tools/software/bme688-software/

## Additional Resources

- [PlatformIO Documentation](https://docs.platformio.org/)
- [ESP32 Arduino Core](https://github.com/espressif/arduino-esp32)
- [BME688 Datasheet](https://www.bosch-sensortec.com/products/environmental-sensors/gas-sensors/bme688/)
- [BSEC Library Documentation](https://www.bosch-sensortec.com/software-tools/software/bsec/)

## Project Status

✅ Project structure created
✅ Configuration files set up
✅ Header files created
✅ Dependencies configured
⚠️ Implementation files needed
⚠️ Hardware configuration needed
⚠️ Testing required

---

**Note**: This is a complex project requiring multiple hardware components and configuration files. Make sure you have all the necessary hardware before attempting to run the code.
