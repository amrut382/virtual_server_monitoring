"""
Process the actual Excel dataset provided for the use case
"""

import csv
import os
import sqlite3
from datetime import datetime
import json

def read_excel_with_basic_python():
    """
    Since we don't have pandas/openpyxl installed, we'll create a simple CSV converter
    This is a workaround to process the Excel file
    """
    print("Note: To process the Excel file properly, we need to convert it to CSV first.")
    print("Please manually convert 'Data Engineering Use Case Dataset.xlsx' to CSV files:")
    print("1. Open the Excel file")
    print("2. Save each sheet as CSV:")
    print("   - Server_Metadata sheet -> server_metadata.csv")
    print("   - Server_Performance_Station1 sheet -> server_performance_station1.csv") 
    print("   - Server_Performance_Station2 sheet -> server_performance_station2.csv")
    print("3. Place these CSV files in the data/raw/ directory")
    print("\nAlternatively, you can install pandas and openpyxl:")
    print("pip install pandas openpyxl")
    
    return False

def process_csv_data():
    """Process the CSV data files"""
    print("Processing CSV data files...")
    
    # Check if CSV files exist
    csv_files = [
        'data/raw/server_metadata.csv',
        'data/raw/server_performance_station1.csv', 
        'data/raw/server_performance_station2.csv'
    ]
    
    missing_files = []
    for file_path in csv_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print("Missing CSV files:")
        for file in missing_files:
            print(f"  - {file}")
        print("\nPlease convert the Excel file to CSV format first.")
        return False
    
    # Load data
    def load_csv_data(file_path):
        data = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        return data
    
    print("Loading data from CSV files...")
    metadata = load_csv_data('data/raw/server_metadata.csv')
    station1_data = load_csv_data('data/raw/server_performance_station1.csv')
    station2_data = load_csv_data('data/raw/server_performance_station2.csv')
    
    print(f"Loaded {len(metadata)} server metadata records")
    print(f"Loaded {len(station1_data)} Station 1 performance records")
    print(f"Loaded {len(station2_data)} Station 2 performance records")
    
    # Display sample data structure
    print("\n=== DATA STRUCTURE ANALYSIS ===")
    print("Server Metadata columns:")
    if metadata:
        print(f"  {list(metadata[0].keys())}")
    
    print("\nStation 1 Performance columns:")
    if station1_data:
        print(f"  {list(station1_data[0].keys())}")
    
    print("\nStation 2 Performance columns:")
    if station2_data:
        print(f"  {list(station2_data[0].keys())}")
    
    # Data quality analysis
    print("\n=== DATA QUALITY ANALYSIS ===")
    
    # Check for null values in performance data
    for station_name, data in [('Station 1', station1_data), ('Station 2', station2_data)]:
        print(f"\n{station_name} Data Quality:")
        
        # Count null values in each column
        if data:
            for col in data[0].keys():
                null_count = sum(1 for row in data if not row[col] or row[col].strip() == '')
                if null_count > 0:
                    percentage = (null_count / len(data)) * 100
                    print(f"  {col}: {null_count} null values ({percentage:.1f}%)")
    
    # Check data ranges
    print("\n=== DATA RANGES ===")
    for station_name, data in [('Station 1', station1_data), ('Station 2', station2_data)]:
        print(f"\n{station_name} Performance Ranges:")
        
        if data:
            # CPU Usage
            cpu_values = [float(row['CPU_Usage_Percent']) for row in data if row['CPU_Usage_Percent'] and row['CPU_Usage_Percent'].strip()]
            if cpu_values:
                print(f"  CPU Usage: {min(cpu_values):.1f}% - {max(cpu_values):.1f}%")
            
            # Memory Usage
            memory_values = [float(row['Memory_Usage_Percent']) for row in data if row['Memory_Usage_Percent'] and row['Memory_Usage_Percent'].strip()]
            if memory_values:
                print(f"  Memory Usage: {min(memory_values):.1f}% - {max(memory_values):.1f}%")
            
            # Disk Usage
            disk_values = [float(row['Disk_Usage_Percent']) for row in data if row['Disk_Usage_Percent'] and row['Disk_Usage_Percent'].strip()]
            if disk_values:
                print(f"  Disk Usage: {min(disk_values):.1f}% - {max(disk_values):.1f}%")
    
    # Save processed data
    os.makedirs('data/processed', exist_ok=True)
    
    def save_csv_data(data, file_path):
        if not data:
            return
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
    
    save_csv_data(metadata, 'data/processed/server_metadata_processed.csv')
    save_csv_data(station1_data, 'data/processed/station1_performance_processed.csv')
    save_csv_data(station2_data, 'data/processed/station2_performance_processed.csv')
    
    print("\nProcessed data saved to data/processed/ directory")
    
    # Create data summary
    summary = {
        'metadata': {
            'record_count': len(metadata),
            'columns': list(metadata[0].keys()) if metadata else []
        },
        'station1': {
            'record_count': len(station1_data),
            'columns': list(station1_data[0].keys()) if station1_data else []
        },
        'station2': {
            'record_count': len(station2_data),
            'columns': list(station2_data[0].keys()) if station2_data else []
        },
        'processing_date': datetime.now().isoformat()
    }
    
    with open('data/processed/data_summary.json', 'w') as f:
        json.dump(summary, f, indent=2)
    
    print("Data summary saved to data/processed/data_summary.json")
    
    return True

def main():
    """Main function"""
    print("=== PROCESSING REAL DATASET ===")
    print("Dataset: Data Engineering Use Case Dataset.xlsx")
    
    # Try to process CSV data first
    if process_csv_data():
        print("\n✅ Data processing completed successfully!")
        print("\nNext steps:")
        print("1. Run: python run_transformation.py")
        print("2. Run: python src/utils/powerbi_preparation.py")
        print("3. Create Power BI dashboard")
    else:
        print("\n❌ Data processing failed.")
        print("Please convert the Excel file to CSV format first.")

if __name__ == "__main__":
    main()
