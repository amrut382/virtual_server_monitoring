"""
Simplified data transformation script using basic Python libraries
"""

import csv
import json
import os
import sqlite3
from datetime import datetime, timedelta
import random

def load_csv_data(file_path):
    """Load data from CSV file"""
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append(row)
    return data

def save_csv_data(data, file_path):
    """Save data to CSV file"""
    if not data:
        return
    with open(file_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

def clean_performance_data(data, station_name):
    """Clean performance data and handle null values"""
    print(f"Cleaning {station_name} performance data...")
    
    original_count = len(data)
    
    # Handle null values in network metrics
    network_cols = ['Network_In_MBps', 'Network_Out_MBps']
    for col in network_cols:
        if col in data[0].keys():
            # Calculate median for non-null values
            values = [float(row[col]) for row in data if row[col] and row[col] != 'None']
            if values:
                median_value = sorted(values)[len(values)//2]
                for row in data:
                    if not row[col] or row[col] == 'None':
                        row[col] = str(median_value)
    
    # Handle null values in disk I/O metrics
    disk_cols = ['Disk_Read_IOPS', 'Disk_Write_IOPS']
    for col in disk_cols:
        if col in data[0].keys():
            values = [float(row[col]) for row in data if row[col] and row[col] != 'None']
            if values:
                median_value = sorted(values)[len(values)//2]
                for row in data:
                    if not row[col] or row[col] == 'None':
                        row[col] = str(median_value)
    
    # Handle outliers in performance metrics
    performance_cols = ['CPU_Usage_Percent', 'Memory_Usage_Percent', 'Disk_Usage_Percent']
    for col in performance_cols:
        if col in data[0].keys():
            for row in data:
                value = float(row[col])
                if value < 0:
                    row[col] = '0'
                elif value > 100:
                    row[col] = '100'
    
    # Calculate derived metrics
    for row in data:
        cpu_usage = float(row['CPU_Usage_Percent'])
        memory_usage = float(row['Memory_Usage_Percent'])
        disk_usage = float(row['Disk_Usage_Percent'])
        response_time = float(row['Response_Time_ms'])
        
        # Performance Score
        performance_score = (cpu_usage * 0.3 + memory_usage * 0.3 + disk_usage * 0.2 + 
                           (100 - response_time / 10) * 0.2)
        row['Performance_Score'] = str(max(0, min(100, performance_score)))
        
        # Resource Efficiency
        resource_efficiency = ((100 - cpu_usage) * 0.4 + (100 - memory_usage) * 0.4 + 
                              (100 - disk_usage) * 0.2) / 100
        row['Resource_Efficiency'] = str(max(0, min(1, resource_efficiency)))
        
        # Network Throughput
        network_in = float(row.get('Network_In_MBps', 0))
        network_out = float(row.get('Network_Out_MBps', 0))
        row['Network_Throughput_MBps'] = str(network_in + network_out)
        
        # Total Disk I/O
        disk_read = float(row.get('Disk_Read_IOPS', 0))
        disk_write = float(row.get('Disk_Write_IOPS', 0))
        row['Total_Disk_IOPS'] = str(disk_read + disk_write)
        
        # Performance Status
        if performance_score < 40:
            row['Performance_Status'] = 'Critical'
        elif performance_score < 70:
            row['Performance_Status'] = 'Poor'
        elif performance_score < 85:
            row['Performance_Status'] = 'Good'
        else:
            row['Performance_Status'] = 'Excellent'
        
        # Resource Status
        if resource_efficiency < 0.3:
            row['Resource_Status'] = 'Overloaded'
        elif resource_efficiency < 0.6:
            row['Resource_Status'] = 'High'
        elif resource_efficiency < 0.8:
            row['Resource_Status'] = 'Moderate'
        else:
            row['Resource_Status'] = 'Low'
        
        # Time-based features
        timestamp = datetime.strptime(row['Timestamp'], '%Y-%m-%d %H:%M:%S')
        row['Hour'] = str(timestamp.hour)
        row['Day_of_Week'] = timestamp.strftime('%A')
        row['Date'] = timestamp.strftime('%Y-%m-%d')
    
    print(f"{station_name} cleaning completed: {original_count} records")
    return data

def enrich_with_metadata(performance_data, metadata):
    """Enrich performance data with server metadata"""
    print("Enriching performance data with server metadata...")
    
    # Create metadata lookup
    metadata_lookup = {}
    for server in metadata:
        metadata_lookup[server['Server_ID']] = server
    
    # Enrich performance data
    for row in performance_data:
        server_id = row['Server_ID']
        if server_id in metadata_lookup:
            server_info = metadata_lookup[server_id]
            row.update({
                'Server_Name': server_info['Server_Name'],
                'Cluster': server_info['Cluster'],
                'Location': server_info['Location'],
                'OS_Type': server_info['OS_Type'],
                'Instance_Size': server_info['Instance_Size'],
                'CPU_Cores': server_info['CPU_Cores'],
                'Memory_GB': server_info['Memory_GB'],
                'Storage_GB': server_info['Storage_GB'],
                'Admin_Email': server_info['Admin_Email'],
                'Status': server_info['Status']
            })
            
            # Calculate additional metrics
            cpu_cores = int(server_info['CPU_Cores'])
            memory_gb = int(server_info['Memory_GB'])
            storage_gb = int(server_info['Storage_GB'])
            
            cpu_usage = float(row['CPU_Usage_Percent'])
            memory_usage = float(row['Memory_Usage_Percent'])
            disk_usage = float(row['Disk_Usage_Percent'])
            
            row['CPU_Utilization_vs_Capacity'] = str(cpu_usage / 100 * cpu_cores)
            row['Memory_Utilization_GB'] = str(memory_usage / 100 * memory_gb)
            row['Storage_Utilization_GB'] = str(disk_usage / 100 * storage_gb)
            row['CPU_Efficiency'] = str((cpu_usage / 100 * cpu_cores) / cpu_cores)
            row['Memory_Efficiency'] = str((memory_usage / 100 * memory_gb) / memory_gb)
            row['Storage_Efficiency'] = str((disk_usage / 100 * storage_gb) / storage_gb)
    
    print("Data enrichment completed")
    return performance_data

def create_summary_metrics(performance_data, metadata):
    """Create summary metrics"""
    print("Creating summary metrics...")
    
    # Server-level summary
    server_summary = {}
    for row in performance_data:
        server_id = row['Server_ID']
        if server_id not in server_summary:
            server_summary[server_id] = {
                'Server_ID': server_id,
                'CPU_Usage_Sum': 0,
                'Memory_Usage_Sum': 0,
                'Disk_Usage_Sum': 0,
                'Response_Time_Sum': 0,
                'Performance_Score_Sum': 0,
                'Record_Count': 0,
                'Max_Uptime': 0
            }
        
        summary = server_summary[server_id]
        summary['CPU_Usage_Sum'] += float(row['CPU_Usage_Percent'])
        summary['Memory_Usage_Sum'] += float(row['Memory_Usage_Percent'])
        summary['Disk_Usage_Sum'] += float(row['Disk_Usage_Percent'])
        summary['Response_Time_Sum'] += float(row['Response_Time_ms'])
        summary['Performance_Score_Sum'] += float(row['Performance_Score'])
        summary['Record_Count'] += 1
        summary['Max_Uptime'] = max(summary['Max_Uptime'], int(row['Uptime_Hours']))
    
    # Calculate averages
    for server_id, summary in server_summary.items():
        count = summary['Record_Count']
        summary['Avg_CPU_Usage'] = summary['CPU_Usage_Sum'] / count
        summary['Avg_Memory_Usage'] = summary['Memory_Usage_Sum'] / count
        summary['Avg_Disk_Usage'] = summary['Disk_Usage_Sum'] / count
        summary['Avg_Response_Time'] = summary['Response_Time_Sum'] / count
        summary['Avg_Performance_Score'] = summary['Performance_Score_Sum'] / count
        del summary['CPU_Usage_Sum']
        del summary['Memory_Usage_Sum']
        del summary['Disk_Usage_Sum']
        del summary['Response_Time_Sum']
        del summary['Performance_Score_Sum']
    
    # Add server metadata to summary
    metadata_lookup = {server['Server_ID']: server for server in metadata}
    for server_id, summary in server_summary.items():
        if server_id in metadata_lookup:
            server_info = metadata_lookup[server_id]
            summary.update({
                'Server_Name': server_info['Server_Name'],
                'Cluster': server_info['Cluster'],
                'Location': server_info['Location'],
                'OS_Type': server_info['OS_Type'],
                'Instance_Size': server_info['Instance_Size']
            })
    
    return list(server_summary.values())

def store_in_database(performance_data, metadata, server_summary):
    """Store data in SQLite database"""
    print("Storing data in database...")
    
    # Create database directory
    os.makedirs('data/database', exist_ok=True)
    
    # Connect to database
    conn = sqlite3.connect('data/database/server_monitoring.db')
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS server_performance (
            Timestamp TEXT,
            Server_ID TEXT,
            Station TEXT,
            CPU_Usage_Percent REAL,
            Memory_Usage_Percent REAL,
            Disk_Usage_Percent REAL,
            Network_In_MBps REAL,
            Network_Out_MBps REAL,
            Disk_Read_IOPS INTEGER,
            Disk_Write_IOPS INTEGER,
            Response_Time_ms REAL,
            Uptime_Hours INTEGER,
            Performance_Score REAL,
            Resource_Efficiency REAL,
            Network_Throughput_MBps REAL,
            Total_Disk_IOPS REAL,
            Performance_Status TEXT,
            Resource_Status TEXT,
            Hour INTEGER,
            Day_of_Week TEXT,
            Date TEXT,
            Server_Name TEXT,
            Cluster TEXT,
            Location TEXT,
            OS_Type TEXT,
            Instance_Size TEXT,
            CPU_Cores INTEGER,
            Memory_GB INTEGER,
            Storage_GB INTEGER,
            Admin_Email TEXT,
            Status TEXT,
            CPU_Utilization_vs_Capacity REAL,
            Memory_Utilization_GB REAL,
            Storage_Utilization_GB REAL,
            CPU_Efficiency REAL,
            Memory_Efficiency REAL,
            Storage_Efficiency REAL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS server_metadata (
            Server_ID TEXT PRIMARY KEY,
            Server_Name TEXT,
            Cluster TEXT,
            Location TEXT,
            OS_Type TEXT,
            Instance_Size TEXT,
            CPU_Cores INTEGER,
            Memory_GB INTEGER,
            Storage_GB INTEGER,
            Admin_First_Name TEXT,
            Admin_Last_Name TEXT,
            Admin_Email TEXT,
            Admin_Phone TEXT,
            Deployment_Date TEXT,
            Status TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS server_summary (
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
    
    # Insert data
    for row in performance_data:
        cursor.execute('''
            INSERT INTO server_performance VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Timestamp'], row['Server_ID'], row['Station'],
            float(row['CPU_Usage_Percent']), float(row['Memory_Usage_Percent']), float(row['Disk_Usage_Percent']),
            float(row.get('Network_In_MBps', 0)), float(row.get('Network_Out_MBps', 0)),
            int(float(row.get('Disk_Read_IOPS', 0))), int(float(row.get('Disk_Write_IOPS', 0))),
            float(row['Response_Time_ms']), int(float(row['Uptime_Hours'])),
            float(row['Performance_Score']), float(row['Resource_Efficiency']),
            float(row['Network_Throughput_MBps']), float(row['Total_Disk_IOPS']),
            row['Performance_Status'], row['Resource_Status'],
            int(float(row['Hour'])), row['Day_of_Week'], row['Date'],
            row.get('Server_Name', ''), row.get('Cluster', ''), row.get('Location', ''),
            row.get('OS_Type', ''), row.get('Instance_Size', ''),
            int(float(row.get('CPU_Cores', 0))), int(float(row.get('Memory_GB', 0))), int(float(row.get('Storage_GB', 0))),
            row.get('Admin_Email', ''), row.get('Status', ''),
            float(row.get('CPU_Utilization_vs_Capacity', 0)), float(row.get('Memory_Utilization_GB', 0)),
            float(row.get('Storage_Utilization_GB', 0)), float(row.get('CPU_Efficiency', 0)),
            float(row.get('Memory_Efficiency', 0)), float(row.get('Storage_Efficiency', 0))
        ))
    
    for row in metadata:
        cursor.execute('''
            INSERT OR REPLACE INTO server_metadata VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Server_ID'], row['Server_Name'], row['Cluster'], row['Location'],
            row['OS_Type'], row['Instance_Size'],             int(float(row['CPU_Cores'])), int(float(row['Memory_GB'])),
            int(float(row['Storage_GB'])), row['Admin_First_Name'], row['Admin_Last_Name'],
            row['Admin_Email'], row['Admin_Phone'], row['Deployment_Date'], row['Status']
        ))
    
    for row in server_summary:
        cursor.execute('''
            INSERT INTO server_summary VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Server_ID'], row['Server_Name'], row['Cluster'], row['Location'],
            row['OS_Type'], row['Instance_Size'], row['Avg_CPU_Usage'], row['Avg_Memory_Usage'],
            row['Avg_Disk_Usage'], row['Avg_Response_Time'], row['Avg_Performance_Score'],
            row['Record_Count'], row['Max_Uptime']
        ))
    
    conn.commit()
    conn.close()
    
    print("Database storage completed")

def main():
    """Main function to run data transformation"""
    print("Starting data transformation pipeline...")
    
    # Load processed data
    print("Loading processed data...")
    metadata = load_csv_data('data/processed/server_metadata_processed.csv')
    station1_data = load_csv_data('data/processed/station1_performance_processed.csv')
    station2_data = load_csv_data('data/processed/station2_performance_processed.csv')
    
    print(f"Loaded {len(metadata)} metadata records")
    print(f"Loaded {len(station1_data)} Station 1 records")
    print(f"Loaded {len(station2_data)} Station 2 records")
    
    # Clean and transform data
    station1_cleaned = clean_performance_data(station1_data, 'Station 1')
    station2_cleaned = clean_performance_data(station2_data, 'Station 2')
    
    # Combine performance data
    combined_data = station1_cleaned + station2_cleaned
    print(f"Combined performance data: {len(combined_data)} records")
    
    # Enrich with metadata
    enriched_data = enrich_with_metadata(combined_data, metadata)
    
    # Create summary metrics
    server_summary = create_summary_metrics(enriched_data, metadata)
    
    # Store in database
    store_in_database(enriched_data, metadata, server_summary)
    
    print("Data transformation pipeline completed successfully!")
    print(f"Final dataset: {len(enriched_data)} performance records")
    print(f"Server summary: {len(server_summary)} server summaries")
    print("Database: data/database/server_monitoring.db")

if __name__ == "__main__":
    main()
