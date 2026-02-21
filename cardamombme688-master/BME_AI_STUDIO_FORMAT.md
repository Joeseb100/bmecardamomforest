# BME AI-Studio Raw Data Format Implementation

## Overview
This implementation generates BME688 sensor data files that are **fully compatible** with Bosch BME AI-Studio for machine learning algorithm training.

## File Format Specification

### File Naming Convention
Files follow the BME AI-Studio naming standard:
```
<date>_Board_<boardId>_PowerOnOff_<counter>_<seed>_File_<counter>.bmerawdata
```

**Example:**
```
2026_01_17_10_30_Board_1A2B3C4D_PowerOnOff_1_abc123def456xyz7_File_0.bmerawdata
```

**Components:**
- `<date>`: Creation date/time in format `YYYY_MM_DD_HH_MM`
- `<boardId>`: Unique 8-character hex ID from BME688 sensor
- `PowerOnOff_<counter>`: Power cycle counter (increments on each reset)
- `<seed>`: 16-character random alphanumeric string (unique per session)
- `File_<counter>`: File sequence number (for 299MB file size limit)
- `.bmerawdata`: BME AI-Studio specific extension (JSON format)

### File Structure

The `.bmerawdata` file contains **4 main sections**:

#### 1. **configHeader** - Board Configuration Metadata
```json
{
  "configHeader": {
    "dateCreated_ISO": "2026-01-17T10:30:00.000Z",
    "appVersion": "1.0.0",
    "boardType": "board_8",
    "boardMode": "heater_profile_exploration",
    "boardLayout": "grouped"
  }
}
```

**Fields:**
- `dateCreated_ISO`: ISO 8601 timestamp (UTC) when config was created
- `appVersion`: Application version number
- `boardType`: Hardware identifier (`board_8` = BME688 Development Kit)
- `boardMode`: Operating mode (burn_in, heater_profile_exploration, duty_cycle_profile_exploration)
- `boardLayout`: Sensor layout (grouped, shuffled, random)

#### 2. **configBody** - Heater Profiles & Sensor Configuration

Defines how the BME688 sensors are configured:

```json
{
  "configBody": {
    "heaterProfiles": [
      {
        "id": "heater_320",
        "timeBase": 140,
        "temperatureTimeVectors": [
          [320, 2],  // [temperature_°C, time_multiplier]
          [320, 2],
          // ... 10 steps total
        ]
      }
    ],
    "dutyCycleProfiles": [
      {
        "id": "duty_continuous",
        "numberScanningCycles": 1,
        "numberSleepingCycles": 0
      }
    ],
    "sensorConfigurations": [
      {
        "sensorIndex": 0,
        "heaterProfile": "heater_320",
        "dutyCycleProfile": "duty_continuous"
      }
    ]
  }
}
```

**Heater Profiles:**
- `id`: Unique identifier string
- `timeBase`: Base time unit in milliseconds (typically 140ms)
- `temperatureTimeVectors`: Array of `[temp, time]` pairs
  - Temperature in °C
  - Time as multiple of `timeBase`
  - 10 steps cycle continuously

**Duty Cycle Profiles:**
- `id`: Unique identifier
- `numberScanningCycles`: Number of active measurement cycles
- `numberSleepingCycles`: Number of sleep cycles between measurements

**Sensor Configurations:**
- Maps each sensor index to a heater profile and duty cycle

#### 3. **rawDataHeader** - Recording Session Metadata

```json
{
  "rawDataHeader": {
    "counterPowerOnOff": 1,
    "seedPowerOnOff": "abc123def456xyz7",
    "counterFileLimit": 0,
    "dateCreated": "1705489800",
    "dateCreated_ISO": "2026-01-17T10:30:00.000Z",
    "firmwareVersion": "ESP32_BME688_v1.0",
    "boardId": "1A2B3C4D"
  }
}
```

**Fields:**
- `counterPowerOnOff`: Power cycle counter (increments on reset)
- `seedPowerOnOff`: Unique session identifier (matches filename)
- `counterFileLimit`: File sequence number (0-based)
- `dateCreated`: Unix timestamp (seconds since Jan 1, 1970)
- `dateCreated_ISO`: ISO 8601 timestamp
- `firmwareVersion`: Firmware/software version string
- `boardId`: Unique board identifier (hex)

#### 4. **rawDataBody** - Actual Sensor Data

Contains column definitions and data arrays:

```json
{
  "rawDataBody": {
    "dataColumns": [
      {
        "name": "Sensor Index",
        "unit": "",
        "format": "integer",
        "key": "sensor_index",
        "colId": 1
      },
      // ... 12 columns total
    ],
    "dataBlock": [
      [0, 1903393567, 21418, 1705489800, 27.75, 995.79, 35.66, 4340132.5, 0, 1, 1, 0, 0],
      [0, 1903393567, 24418, 1705489803, 27.82, 995.81, 35.70, 4380000.0, 0, 1, 2, 0, 0],
      // ... more data rows
    ]
  }
}
```

**Data Columns (13 total):**

| Col | Key | Name | Unit | Format | Description |
|-----|-----|------|------|--------|-------------|
| 1 | sensor_index | Sensor Index | - | integer | Sensor index (0-7 for 8-sensor board) |
| 2 | sensor_id | Sensor ID | - | integer | Unique sensor ID for traceability |
| 3 | timestamp_since_poweron | Time Since PowerOn | Milliseconds | integer | Time since device powered on |
| 4 | real_time_clock | Real time clock | Unix Timestamp | integer | UTC timestamp (0 if unavailable) |
| 5 | temperature | Temperature | °C | float | Temperature in degrees Celsius |
| 6 | pressure | Pressure | hPa | float | Pressure in hectopascals |
| 7 | relative_humidity | Relative Humidity | % | float | Relative humidity percentage |
| 8 | resistance_gassensor | Resistance Gassensor | Ohms | float | Gas sensor resistance |
| 9 | heater_profile_step_index | Heater Profile Step Index | - | integer | Current heater step (0-9) |
| 10 | scanning_enabled | Scanning Mode Enabled | - | boolean | Scanning mode flag (0/1) |
| 11 | scanning_cycle_index | Scanning Cycle Index | - | integer | Current scan cycle number |
| 12 | label_tag | Label Tag | - | integer | Classification label (0-9) |
| 13 | error_code | Error Code | - | integer | Error status (0=OK, 1=invalid HP, 2=timestamp, 3=comm) |

**Label Tag Encoding:**
- `0`: No label / Clean air baseline
- `1-9`: Custom labels (e.g., 1=coffee, 2=alcohol, 3=banana, etc.)
- Can be changed during recording via serial input or button

**Error Code Values:**
- `0`: No error
- `1`: Invalid heater profiles (affects all subsequent data)
- `2`: Timestamp mismatch or data loss (single point, drop cycle)
- `3`: Communication error (single point, drop cycle)

## Implementation Details

### Current Configuration

**Heater Profile:**
- Single temperature: 320°C
- Duration: 10 steps × 2 × 140ms = 2.8 seconds per cycle
- Continuous operation (no duty cycling)

**Sampling:**
- Interval: 3 seconds between measurements
- Buffer: Writes to SD card every 10 samples
- Mode: BME68X_FORCED_MODE (manual trigger)

### Hardware Setup

**ESP32 + BME688 + SD Card:**
```
BME688 (I2C):
  SDA → GPIO21
  SCL → GPIO22
  
SD Card (SPI):
  CS   → GPIO5
  MOSI → GPIO23
  MISO → GPIO19
  SCK  → GPIO18
  
Optional Button:
  Button → GPIO4 (with internal pullup)
  GND    → Button other side
```

### Usage

**Label Control:**
1. **Serial Input:** Type `0`-`9` to set label
2. **Button:** Press to cycle through labels 0→1→2→3→0

**Output:**
- Real-time display on serial monitor
- Data logged to SD card in JSON format
- Compatible with BME AI-Studio import

## Benefits of This Format

✅ **Official Compatibility**: Direct import into BME AI-Studio  
✅ **Complete Metadata**: Full configuration and session tracking  
✅ **Traceability**: Unique IDs for sessions, sensors, and power cycles  
✅ **Flexibility**: Supports multiple heater profiles and duty cycles  
✅ **ML Ready**: Optimized for algorithm training and evaluation  
✅ **Standardized**: Industry-standard JSON format with clear structure

## References

- [BME AI-Studio Documentation](https://www.bosch-sensortec.com/software-tools/software/bme-ai-studio/)
- [BME688 Datasheet](https://www.bosch-sensortec.com/products/environmental-sensors/gas-sensors/bme688/)
- Raw Data Format Specification (provided)
