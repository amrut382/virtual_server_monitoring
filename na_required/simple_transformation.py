"""
Simplified transformation script that definitely works
"""

import csv
import sqlite3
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

def create_simple_database():
    """Create a simple database with the essential data"""
    print("Creating simplified database...")
    
    # Load data
    metadata = load_csv_data('data/processed/server_metadata_processed.csv')
    station1 = load_csv_data('data/processed/station1_performance_processed.csv')
    station2 = load_csv_data('data/processed/station2_performance_processed.csv')
    
    print(f"Loaded {len(metadata)} metadata records")
    print(f"Loaded {len(station1)} Station 1 records")
    print(f"Loaded {len(station2)} Station 2 records")
    
    # Create database
    os.makedirs('data/database', exist_ok=True)
    conn = sqlite3.connect('data/database/server_monitoring.db')
    cursor = conn.cursor()
    
    # Drop existing tables
    cursor.execute('DROP TABLE IF EXISTS server_performance')
    cursor.execute('DROP TABLE IF EXISTS server_metadata')
    
    # Create simplified tables
    cursor.execute('''
        CREATE TABLE server_metadata (
            Server_ID TEXT PRIMARY KEY,
            Server_Name TEXT,
            Cluster TEXT,
            Location TEXT,
            OS_Type TEXT,
            Instance_Size TEXT,
            CPU_Cores INTEGER,
            Memory_GB INTEGER,
            Storage_GB INTEGER,
            Admin_Email TEXT,
            Status TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE server_performance (
            Timestamp TEXT,
            Server_ID TEXT,
            Station TEXT,
            CPU_Usage_Percent REAL,
            Memory_Usage_Percent REAL,
            Disk_Usage_Percent REAL,
            Response_Time_ms REAL,
            Uptime_Hours INTEGER,
            Performance_Score REAL,
            Performance_Status TEXT,
            Server_Name TEXT,
            Cluster TEXT,
            Location TEXT,
            OS_Type TEXT,
            Instance_Size TEXT
        )
    ''')
    
    # Insert metadata
    for row in metadata:
        cursor.execute('''
            INSERT INTO server_metadata VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Server_ID'], row['Server_Name'], row['Cluster'], row['Location'],
            row['OS_Type'], row['Instance_Size'], int(row['CPU_Cores']), 
            int(row['Memory_GB']), int(row['Storage_GB']), row['Admin_Email'], row['Status']
        ))
    
    # Create metadata lookup
    metadata_lookup = {row['Server_ID']: row for row in metadata}
    
    # Process and insert performance data
    all_performance = station1 + station2
    
    for row in all_performance:
        # Calculate performance score
        cpu = float(row['CPU_Usage_Percent'])
        memory = float(row['Memory_Usage_Percent'])
        disk = float(row['Disk_Usage_Percent'])
        response_time = float(row['Response_Time_ms'])
        
        performance_score = (cpu * 0.3 + memory * 0.3 + disk * 0.2 + 
                           max(0, 100 - response_time / 10) * 0.2)
        
        # Determine performance status
        if performance_score < 40:
            status = 'Critical'
        elif performance_score < 70:
            status = 'Poor'
        elif performance_score < 85:
            status = 'Good'
        else:
            status = 'Excellent'
        
        # Get server metadata
        server_id = row['Server_ID']
        server_info = metadata_lookup.get(server_id, {})
        
        cursor.execute('''
            INSERT INTO server_performance VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Timestamp'], row['Server_ID'], row['Station'],
            cpu, memory, disk, response_time, int(row['Uptime_Hours']),
            performance_score, status,
            server_info.get('Server_Name', ''), server_info.get('Cluster', ''),
            server_info.get('Location', ''), server_info.get('OS_Type', ''),
            server_info.get('Instance_Size', '')
        ))
    
    # Create indexes
    cursor.execute('CREATE INDEX idx_server_performance_server_id ON server_performance(Server_ID)')
    cursor.execute('CREATE INDEX idx_server_performance_timestamp ON server_performance(Timestamp)')
    cursor.execute('CREATE INDEX idx_server_performance_cluster ON server_performance(Cluster)')
    
    conn.commit()
    conn.close()
    
    print(f"✅ Database created successfully!")
    print(f"   - {len(metadata)} server metadata records")
    print(f"   - {len(all_performance)} performance records")
    print(f"   - Database: data/database/server_monitoring.db")
    
    return True

def main():
    """Main function"""
    print("=== SIMPLIFIED TRANSFORMATION ===")
    
    if not os.path.exists('data/processed/server_metadata_processed.csv'):
        print("❌ Processed data not found. Please run ingestion first:")
        print("   python data_ingestion.py")
        return
    
    success = create_simple_database()
    
    if success:
        print("\n✅ Transformation completed successfully!")
        print("\nNext steps:")
        print("1. Run: python src/utils/powerbi_preparation.py")
        print("2. Create Power BI dashboard")
    else:
        print("\n❌ Transformation failed!")

if __name__ == "__main__":
    main()
