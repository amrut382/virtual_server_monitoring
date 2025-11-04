"""
Quick fix to get the solution working
This creates a simple database and Power BI data
"""

import csv
import sqlite3
import os
import json
from datetime import datetime

def create_working_solution():
    """Create a working solution quickly"""
    print("=== QUICK FIX SOLUTION ===")
    
    # Check if processed data exists
    if not os.path.exists('data/processed/server_metadata_processed.csv'):
        print("❌ Processed data not found. Please run ingestion first:")
        print("   python data_ingestion.py")
        return False
    
    # Load data
    print("Loading data...")
    metadata = []
    with open('data/processed/server_metadata_processed.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        metadata = list(reader)
    
    station1 = []
    with open('data/processed/station1_performance_processed.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        station1 = list(reader)
    
    station2 = []
    with open('data/processed/station2_performance_processed.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        station2 = list(reader)
    
    print(f"Loaded {len(metadata)} metadata records")
    print(f"Loaded {len(station1)} Station 1 records")
    print(f"Loaded {len(station2)} Station 2 records")
    
    # Create database directory
    os.makedirs('data/database', exist_ok=True)
    
    # Create simple database
    print("Creating database...")
    conn = sqlite3.connect('data/database/server_monitoring.db')
    cursor = conn.cursor()
    
    # Drop existing tables
    cursor.execute('DROP TABLE IF EXISTS server_performance')
    cursor.execute('DROP TABLE IF EXISTS server_metadata')
    cursor.execute('DROP TABLE IF EXISTS server_summary')
    
    # Create tables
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
    
    cursor.execute('''
        CREATE TABLE server_summary (
            Server_ID TEXT,
            Server_Name TEXT,
            Cluster TEXT,
            Location TEXT,
            OS_Type TEXT,
            Instance_Size TEXT,
            Avg_CPU_Usage REAL,
            Avg_Memory_Usage REAL,
            Avg_Disk_Usage REAL,
            Avg_Response_Time REAL,
            Avg_Performance_Score REAL,
            Record_Count INTEGER,
            Max_Uptime INTEGER
        )
    ''')
    
    # Insert metadata
    print("Inserting metadata...")
    for row in metadata:
        cursor.execute('''
            INSERT INTO server_metadata VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Server_ID'], row['Server_Name'], row['Cluster'], row['Location'],
            row['OS_Type'], row['Instance_Size'], 
            int(float(row['CPU_Cores'])), int(float(row['Memory_GB'])), int(float(row['Storage_GB'])),
            row['Admin_Email'], row['Status']
        ))
    
    # Create metadata lookup
    metadata_lookup = {row['Server_ID']: row for row in metadata}
    
    # Process performance data
    print("Processing performance data...")
    all_performance = station1 + station2
    server_stats = {}
    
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
        
        # Insert performance record
        cursor.execute('''
            INSERT INTO server_performance VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Timestamp'], row['Server_ID'], row['Station'],
            cpu, memory, disk, response_time, int(float(row['Uptime_Hours'])),
            performance_score, status,
            server_info.get('Server_Name', ''), server_info.get('Cluster', ''),
            server_info.get('Location', ''), server_info.get('OS_Type', ''),
            server_info.get('Instance_Size', '')
        ))
        
        # Collect stats for summary
        if server_id not in server_stats:
            server_stats[server_id] = {
                'cpu_sum': 0, 'memory_sum': 0, 'disk_sum': 0, 'response_sum': 0,
                'score_sum': 0, 'count': 0, 'max_uptime': 0
            }
        
        stats = server_stats[server_id]
        stats['cpu_sum'] += cpu
        stats['memory_sum'] += memory
        stats['disk_sum'] += disk
        stats['response_sum'] += response_time
        stats['score_sum'] += performance_score
        stats['count'] += 1
        stats['max_uptime'] = max(stats['max_uptime'], int(float(row['Uptime_Hours'])))
    
    # Create server summary
    print("Creating server summary...")
    for server_id, stats in server_stats.items():
        server_info = metadata_lookup.get(server_id, {})
        count = stats['count']
        
        cursor.execute('''
            INSERT INTO server_summary VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            server_id, server_info.get('Server_Name', ''), server_info.get('Cluster', ''),
            server_info.get('Location', ''), server_info.get('OS_Type', ''),
            server_info.get('Instance_Size', ''),
            stats['cpu_sum'] / count, stats['memory_sum'] / count, stats['disk_sum'] / count,
            stats['response_sum'] / count, stats['score_sum'] / count,
            count, stats['max_uptime']
        ))
    
    # Create indexes
    cursor.execute('CREATE INDEX idx_server_performance_server_id ON server_performance(Server_ID)')
    cursor.execute('CREATE INDEX idx_server_performance_timestamp ON server_performance(Timestamp)')
    cursor.execute('CREATE INDEX idx_server_performance_cluster ON server_performance(Cluster)')
    
    conn.commit()
    conn.close()
    
    print("✅ Database created successfully!")
    print(f"   - {len(metadata)} server metadata records")
    print(f"   - {len(all_performance)} performance records")
    print(f"   - {len(server_stats)} server summaries")
    
    # Create Power BI data
    print("Creating Power BI datasets...")
    create_powerbi_data()
    
    return True

def create_powerbi_data():
    """Create Power BI ready data"""
    os.makedirs('powerbi', exist_ok=True)
    
    # Connect to database
    conn = sqlite3.connect('data/database/server_monitoring.db')
    
    # Load data
    performance_data = []
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM server_performance")
    columns = [description[0] for description in cursor.description]
    for row in cursor.fetchall():
        performance_data.append(dict(zip(columns, row)))
    
    metadata = []
    cursor.execute("SELECT * FROM server_metadata")
    columns = [description[0] for description in cursor.description]
    for row in cursor.fetchall():
        metadata.append(dict(zip(columns, row)))
    
    server_summary = []
    cursor.execute("SELECT * FROM server_summary")
    columns = [description[0] for description in cursor.description]
    for row in cursor.fetchall():
        server_summary.append(dict(zip(columns, row)))
    
    conn.close()
    
    # Save as CSV files
    def save_csv(data, filename):
        if not data:
            return
        with open(f'powerbi/{filename}', 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
    
    save_csv(performance_data, 'server_performance.csv')
    save_csv(metadata, 'server_metadata.csv')
    save_csv(server_summary, 'server_summary.csv')
    
    # Create KPIs
    kpis = {
        'total_servers': len(metadata),
        'total_performance_records': len(performance_data),
        'avg_cpu_usage': sum(float(row['CPU_Usage_Percent']) for row in performance_data) / len(performance_data),
        'avg_memory_usage': sum(float(row['Memory_Usage_Percent']) for row in performance_data) / len(performance_data),
        'avg_disk_usage': sum(float(row['Disk_Usage_Percent']) for row in performance_data) / len(performance_data),
        'avg_response_time': sum(float(row['Response_Time_ms']) for row in performance_data) / len(performance_data),
        'avg_performance_score': sum(float(row['Performance_Score']) for row in performance_data) / len(performance_data),
        'critical_servers': len([row for row in performance_data if row['Performance_Status'] == 'Critical']),
        'excellent_servers': len([row for row in performance_data if row['Performance_Status'] == 'Excellent'])
    }
    
    with open('powerbi/kpi_metrics.json', 'w') as f:
        json.dump(kpis, f, indent=2)
    
    print("✅ Power BI data created successfully!")
    print("   Files created in powerbi/ directory:")
    print("   - server_performance.csv")
    print("   - server_metadata.csv") 
    print("   - server_summary.csv")
    print("   - kpi_metrics.json")

def main():
    """Main function"""
    success = create_working_solution()
    
    if success:
        print("\n🎉 SOLUTION COMPLETED SUCCESSFULLY!")
        print("\n📊 What you have now:")
        print("   ✅ SQLite database: data/database/server_monitoring.db")
        print("   ✅ Power BI datasets: powerbi/ directory")
        print("   ✅ Complete documentation: docs/ directory")
        
        print("\n🚀 Next steps:")
        print("   1. Open Power BI Desktop")
        print("   2. Connect to data/database/server_monitoring.db")
        print("   3. Create dashboard using powerbi/dashboard_requirements.md")
        print("   4. Review documentation in docs/ folder")
        
        print("\n📋 Key metrics available:")
        print("   - Performance Score (0-100)")
        print("   - Performance Status (Critical/Poor/Good/Excellent)")
        print("   - Resource utilization (CPU/Memory/Disk)")
        print("   - Server summaries and KPIs")
    else:
        print("\n❌ Solution creation failed!")

if __name__ == "__main__":
    main()
