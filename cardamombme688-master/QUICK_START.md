# Quick Start Guide - BME AI-Studio Data Logger

## 🚀 Quick Setup

### 1. Hardware Connections

**BME688 Sensor (I2C):**
```
BME688 → ESP32
───────────────
VCC    → 3.3V
GND    → GND
SDA    → GPIO21
SCL    → GPIO22
```

**SD Card Module (SPI):**
```
SD Card → ESP32
───────────────────
VCC     → 3.3V or 5V
GND     → GND
CS      → GPIO5
MOSI    → GPIO23
MISO    → GPIO19
SCK     → GPIO18
```

**Optional Button (for quick label switching):**
```
Button → ESP32
───────────────────
Pin 1  → GPIO4
Pin 2  → GND
```

### 2. Upload Firmware

```bash
cd c:\Users\jophi\OneDrive\Documents\PlatformIO\Projects\bme688
pio run -t upload
```

### 3. Monitor Serial Output

```bash
pio device monitor
```

## 📝 Recording Data

### Changing Labels

**Method 1: Serial Input**
- Open serial monitor (115200 baud)
- Type a number `0` through `9` to set label
- Example: Type `1` for "coffee", `2` for "alcohol", etc.

**Method 2: Button Press** (if connected)
- Press button to cycle through labels: 0 → 1 → 2 → 3 → 0
- Useful for quick changes during data collection

### Label Suggestions

| Label | Example Use Case |
|-------|------------------|
| 0     | Clean air / Baseline |
| 1     | Coffee |
| 2     | Alcohol (ethanol) |
| 3     | Banana (fruit) |
| 4     | Smoke |
| 5     | Perfume |
| 6     | Acetone |
| 7     | Custom gas 1 |
| 8     | Custom gas 2 |
| 9     | Custom gas 3 |

## 📊 Data Collection Workflow

### Example: Training a Coffee Detector

1. **Baseline Collection** (Label 0)
   ```
   - Power on device
   - Type '0' in serial monitor
   - Let it run for 5 minutes in clean air
   - Data saved automatically
   ```

2. **Coffee Collection** (Label 1)
   ```
   - Type '1' in serial monitor
   - Place sensor near coffee cup
   - Record for 5 minutes
   - Move sensor around for variation
   ```

3. **Other Samples** (Labels 2-9)
   ```
   - Repeat for each substance
   - Change label before each measurement
   - Collect at least 3-5 minutes per label
   ```

4. **Retrieve Data**
   ```
   - Remove SD card
   - Copy .bmerawdata file to computer
   - Import into BME AI-Studio
   ```

## 🎯 Best Practices

### For Quality Data Collection:

✅ **Warm-up Period**: Let sensor run 5-10 min before starting  
✅ **Consistent Distance**: Keep sensor same distance from source  
✅ **Multiple Sessions**: Record same label in different conditions  
✅ **Clean Air Between**: Return to baseline between samples  
✅ **Adequate Samples**: Minimum 200-300 data points per label  
✅ **Label Changes**: Change label BEFORE exposing to new substance  

### File Management:

📁 **File Naming**: Automatic with BME AI-Studio format:
```
2026_01_17_10_30_Board_1A2B3C4D_PowerOnOff_1_abc123xyz456_File_0.bmerawdata
```

📁 **File Size**: New file created at 299 MB (File_0, File_1, etc.)

📁 **Power Cycle**: New file created on each power-on (PowerOnOff counter increments)

## 🔍 Serial Monitor Output

Example of what you'll see:

```
=== BME688 Data Logger (BME AI Studio Format) ===

Label Control:
  Type 0-9 to set label (e.g., 0=clean air, 1=coffee, 2=alcohol, etc.)
  Or press button to cycle through labels 0-3

Initializing BME688...
BME688 found!
Sensor ID: 0x1A2B3C4D

Initializing SD card...
SD card initialized!
Creating new file: 2026_01_17_10_30_Board_1A2B3C4D_PowerOnOff_1_abc123xyz456_File_0.bmerawdata

Starting data logging...

=== CURRENT LABEL: 0 ===

Time | Temp(°C) | Pressure(hPa) | Humidity(%) | Gas(Ohms) | Label
------------------------------------------------------------------------
5s   | 27.15    | 995.45        | 42.30       | 182345    | L0
8s   | 27.20    | 995.48        | 42.25       | 184120    | L0
11s  | 27.18    | 995.50        | 42.20       | 185000    | L0
[Data synced to SD card]
```

## 📤 Importing to BME AI-Studio

1. Open BME AI-Studio software
2. Go to **Import Data** section
3. Select your `.bmerawdata` file(s)
4. Software auto-recognizes format
5. Proceed to **Train Algorithms**

## ⚠️ Troubleshooting

### SD Card Not Detected
- Check wiring connections
- Try different SD card (format as FAT32)
- Verify CS pin matches code (GPIO5)

### BME688 Not Found
- Check I2C connections (SDA/SCL)
- Verify 3.3V power supply
- Try alternate I2C address (code auto-tries both)

### No Serial Output
- Check baud rate is 115200
- Press ESP32 reset button
- Re-upload firmware

### File Size Issues
- Format SD card as FAT32 (not exFAT)
- Use quality SD card (Class 10 recommended)
- Check available space (>1GB recommended)

## 🔧 Configuration Options

Edit [main.cpp](src/main.cpp) to customize:

```cpp
// Change SD card pins
#define SD_CS_PIN 5
#define SD_MOSI_PIN 23
#define SD_MISO_PIN 19
#define SD_SCK_PIN 18

// Disable button
#define LABEL_BUTTON_PIN -1

// Change heater temperature (in setup)
bme.setHeaterProf(320, 150);  // 320°C for 150ms

// Change sampling interval (in loop)
delay(3000);  // 3 seconds between samples
```

## 📚 Additional Resources

- [BME_AI_STUDIO_FORMAT.md](BME_AI_STUDIO_FORMAT.md) - Detailed format specification
- [SETUP_GUIDE.md](SETUP_GUIDE.md) - Hardware setup guide
- [Bosch BME AI-Studio](https://www.bosch-sensortec.com/software-tools/software/bme-ai-studio/)

## 💡 Tips for Machine Learning

**Good Dataset Characteristics:**
- 🎯 Balanced labels (similar number of samples for each)
- 🔄 Variety in conditions (temperature, humidity variations)
- 📊 Sufficient data (300+ samples per label minimum)
- 🧹 Clean transitions (clear separation between labels)
- ⚡ Dynamic range (expose sensor to different concentrations)

**Collection Strategy:**
1. Start with 2-3 labels (easier to train)
2. Add more labels gradually
3. Test model before adding complexity
4. Re-train when adding new labels
