#!/usr/bin/env python3
"""
BME688 VOC Data Parser - Phase 1
Extracts gas_resistance (VOC) data from .bmerawdata JSON files
Filters errors, removes warmup, outputs clean CSV
"""

import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Configuration
DATA_DIR = Path('../data')
OUTPUT_FILE = 'voc_raw_data.csv'
SENSOR_ERROR_THRESHOLD = 6_000_000  # Ohms
WARMUP_SAMPLES = 30  # Skip first 30 samples per file

def parse_bmerawdata(file_path, class_label):
    """Parse a .bmerawdata JSON file and extract gas_resistance"""
    print(f"\n{'='*60}")
    print(f"Processing: {file_path.name}")
    print(f"Class: {class_label}")
    print(f"{'='*60}")
    
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    # Extract dataBlock arrays
    data_block = data['rawDataBody']['dataBlock']
    total_samples = len(data_block)
    print(f"Total samples in file: {total_samples}")
    
    # Parse each sample - format: [sensor_idx, sensor_id, timestamp_ms, rtc, temp, pressure, humidity, gas_resistance, ...]
    # gas_resistance is at index 7
    samples = []
    for row in data_block:
        timestamp_ms = row[2]      # Time since power-on (ms)
        gas_resistance = row[7]    # Gas resistance in Ohms
        
        samples.append({
            'timestamp_ms': timestamp_ms,
            'gas_resistance': gas_resistance,
            'class': class_label
        })
    
    df = pd.DataFrame(samples)
    
    # Remove warmup samples
    print(f"Removing first {WARMUP_SAMPLES} warmup samples...")
    df = df.iloc[WARMUP_SAMPLES:].reset_index(drop=True)
    print(f"Samples after warmup removal: {len(df)}")
    
    # Filter sensor errors (readings >= 6M Ohms indicate sensor malfunction)
    before_filter = len(df)
    df = df[df['gas_resistance'] < SENSOR_ERROR_THRESHOLD].reset_index(drop=True)
    errors_removed = before_filter - len(df)
    if errors_removed > 0:
        print(f"⚠️  Removed {errors_removed} sensor error readings (>= {SENSOR_ERROR_THRESHOLD:,} Ω)")
    
    print(f"Clean samples: {len(df)}")
    
    # Statistics
    print(f"\nGas Resistance Statistics:")
    print(f"  Min:    {df['gas_resistance'].min():>12,.2f} Ω")
    print(f"  Max:    {df['gas_resistance'].max():>12,.2f} Ω")
    print(f"  Mean:   {df['gas_resistance'].mean():>12,.2f} Ω")
    print(f"  Median: {df['gas_resistance'].median():>12,.2f} Ω")
    print(f"  Std:    {df['gas_resistance'].std():>12,.2f} Ω")
    
    return df

def verify_data_quality(df):
    """Verify data quality and print diagnostics"""
    print(f"\n{'='*60}")
    print("DATA QUALITY VERIFICATION")
    print(f"{'='*60}")
    
    # Check for NaN values
    nan_count = df['gas_resistance'].isna().sum()
    if nan_count > 0:
        print(f"❌ Found {nan_count} NaN values!")
        return False
    else:
        print("✅ No NaN values")
    
    # Check for zero values
    zero_count = (df['gas_resistance'] == 0).sum()
    if zero_count > 0:
        print(f"⚠️  Found {zero_count} zero values")
    else:
        print("✅ No zero values")
    
    # Check reasonable range (1K - 500K Ohms is typical for BME688)
    min_val = df['gas_resistance'].min()
    max_val = df['gas_resistance'].max()
    
    if min_val < 1_000 or max_val > 500_000:
        print(f"⚠️  Values outside typical range: {min_val:.2f} - {max_val:.2f} Ω")
    else:
        print(f"✅ Values in reasonable range: {min_val:.2f} - {max_val:.2f} Ω")
    
    # Check class balance
    print(f"\n{'='*60}")
    print("CLASS DISTRIBUTION")
    print(f"{'='*60}")
    class_counts = df['class'].value_counts().sort_index()
    total = len(df)
    
    for class_name, count in class_counts.items():
        percentage = (count / total) * 100
        print(f"  {class_name:20s}: {count:4d} samples ({percentage:5.1f}%)")
    
    # Check if reasonably balanced (within 20% of each other)
    min_samples = class_counts.min()
    max_samples = class_counts.max()
    imbalance = (max_samples - min_samples) / max_samples * 100
    
    if imbalance > 20:
        print(f"\n⚠️  Class imbalance: {imbalance:.1f}% difference")
    else:
        print(f"\n✅ Classes reasonably balanced (±{imbalance:.1f}%)")
    
    print(f"\nTotal clean samples: {total}")
    
    return True

def plot_raw_time_series(df, output_path='voc_raw_timeseries.png'):
    """Plot raw gas resistance time series for visual inspection"""
    print(f"\n{'='*60}")
    print("GENERATING TIME SERIES PLOTS")
    print(f"{'='*60}")
    
    fig, axes = plt.subplots(3, 1, figsize=(14, 10))
    
    classes = df['class'].unique()
    colors = {'Clean Air': 'blue', 'Cardamom': 'green', 'Coffee Powder': 'brown'}
    
    for idx, class_name in enumerate(sorted(classes)):
        ax = axes[idx]
        class_data = df[df['class'] == class_name].copy()
        
        # Convert timestamp to seconds
        class_data['time_s'] = class_data['timestamp_ms'] / 1000
        
        ax.plot(class_data['time_s'], class_data['gas_resistance'], 
                color=colors.get(class_name, 'gray'), alpha=0.7, linewidth=0.8)
        ax.set_title(f'{class_name} - Gas Resistance Over Time', fontsize=12, fontweight='bold')
        ax.set_xlabel('Time (seconds)')
        ax.set_ylabel('Gas Resistance (Ω)')
        ax.grid(True, alpha=0.3)
        
        # Add statistics annotation
        mean_val = class_data['gas_resistance'].mean()
        std_val = class_data['gas_resistance'].std()
        ax.axhline(mean_val, color='red', linestyle='--', linewidth=1, alpha=0.5, label=f'Mean: {mean_val:,.0f} Ω')
        ax.legend(loc='upper right')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✅ Saved time series plot: {output_path}")
    
    # Also create overlay comparison plot
    fig2, ax = plt.subplots(figsize=(14, 6))
    
    for class_name in sorted(classes):
        class_data = df[df['class'] == class_name].copy()
        # Normalize time for each class to start at 0
        class_data['time_s'] = (class_data['timestamp_ms'] - class_data['timestamp_ms'].min()) / 1000
        
        ax.plot(class_data['time_s'], class_data['gas_resistance'], 
                color=colors.get(class_name, 'gray'), alpha=0.6, 
                linewidth=0.8, label=class_name)
    
    ax.set_title('Gas Resistance Comparison - All Classes', fontsize=14, fontweight='bold')
    ax.set_xlabel('Time (seconds)')
    ax.set_ylabel('Gas Resistance (Ω)')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('voc_raw_comparison.png', dpi=300, bbox_inches='tight')
    print(f"✅ Saved comparison plot: voc_raw_comparison.png")

def main():
    """Main execution"""
    print("\n" + "="*60)
    print("BME688 VOC DATA PARSER - PHASE 1")
    print("="*60)
    
    # File mapping
    files = {
        'Clean Air': DATA_DIR / 'clean air.bmerawdata',
        'Cardamom': DATA_DIR / 'cardamom.bmerawdata',
        'Coffee Powder': DATA_DIR / 'coffee powder.bmerawdata'
    }
    
    # Check files exist
    missing_files = [name for name, path in files.items() if not path.exists()]
    if missing_files:
        print(f"\n❌ ERROR: Missing files for: {', '.join(missing_files)}")
        print(f"Expected directory: {DATA_DIR.absolute()}")
        return
    
    print(f"\n✅ All 3 data files found")
    
    # Parse all files
    all_data = []
    for class_name, file_path in files.items():
        df = parse_bmerawdata(file_path, class_name)
        all_data.append(df)
    
    # Combine all data
    combined_df = pd.concat(all_data, ignore_index=True)
    
    # Verify quality
    if not verify_data_quality(combined_df):
        print("\n❌ Data quality issues detected! Please review.")
        return
    
    # Plot time series
    plot_raw_time_series(combined_df)
    
    # Save to CSV
    print(f"\n{'='*60}")
    print("SAVING TO CSV")
    print(f"{'='*60}")
    combined_df.to_csv(OUTPUT_FILE, index=False)
    print(f"✅ Saved: {OUTPUT_FILE}")
    print(f"   Columns: {', '.join(combined_df.columns)}")
    print(f"   Rows: {len(combined_df)}")
    print(f"   Size: {Path(OUTPUT_FILE).stat().st_size / 1024:.1f} KB")
    
    # Final summary
    print(f"\n{'='*60}")
    print("PHASE 1 COMPLETE ✅")
    print(f"{'='*60}")
    print("\nNext steps:")
    print("  1. Review time series plots (voc_raw_*.png)")
    print("  2. Check voc_raw_data.csv")
    print("  3. Run Phase 2: extract_voc_features.py")
    print()

if __name__ == "__main__":
    main()
