"""
Simple script to run data ingestion using basic Python libraries
"""

import csv
import os
from datetime import datetime

def load_csv_data(file_path):
    """Load data from CSV file"""
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append(row)
    return data

def main():
    """Main function to run data ingestion"""
    print("Starting data ingestion pipeline...")
    
    # Check if raw data exists
    raw_data_dir = 'data/raw'
    if not os.path.exists(raw_data_dir):
        print("Raw data directory not found. Please run the data generator first.")
        return
    
    # Load data
    try:
        print("Loading server metadata...")
        metadata = load_csv_data(os.path.join(raw_data_dir, 'server_metadata.csv'))
        print(f"Loaded {len(metadata)} server metadata records")
        
        print("Loading Station 1 performance data...")
        station1 = load_csv_data(os.path.join(raw_data_dir, 'server_performance_station1.csv'))
        print(f"Loaded {len(station1)} Station 1 performance records")
        
        print("Loading Station 2 performance data...")
        station2 = load_csv_data(os.path.join(raw_data_dir, 'server_performance_station2.csv'))
        print(f"Loaded {len(station2)} Station 2 performance records")
        
        # Create processed directory
        os.makedirs('data/processed', exist_ok=True)
        
        # Save processed data
        def save_csv_data(data, file_path):
            if not data:
                return
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)
        
        save_csv_data(metadata, 'data/processed/server_metadata_processed.csv')
        save_csv_data(station1, 'data/processed/station1_performance_processed.csv')
        save_csv_data(station2, 'data/processed/station2_performance_processed.csv')
        
        # Create ingestion log
        log_entries = [
            f"[{datetime.now()}] INFO: Data ingestion pipeline started",
            f"[{datetime.now()}] INFO: Loaded server metadata: {len(metadata)} records",
            f"[{datetime.now()}] INFO: Loaded Station 1 performance data: {len(station1)} records",
            f"[{datetime.now()}] INFO: Loaded Station 2 performance data: {len(station2)} records",
            f"[{datetime.now()}] INFO: Data ingestion pipeline completed successfully"
        ]
        
        with open('data/processed/ingestion_log.txt', 'w') as f:
            f.write('\n'.join(log_entries))
        
        print("Data ingestion completed successfully!")
        print("Processed data saved in data/processed/ directory")
        
    except Exception as e:
        print(f"Error during data ingestion: {str(e)}")

if __name__ == "__main__":
    main()
