"""
Simplified Data Generator for Virtual Server Monitoring Project
Creates sample Excel files using basic Python libraries
"""

import csv
import random
import json
from datetime import datetime, timedelta
import os

class SimpleDataGenerator:
    def __init__(self):
        self.random_seed = 42
        random.seed(self.random_seed)
        
    def generate_server_metadata(self, num_servers=100):
        """Generate server metadata with configurations and contact details"""
        
        # Server configurations
        os_types = ['Windows Server 2019', 'Windows Server 2022', 'Ubuntu 20.04', 'Ubuntu 22.04', 'CentOS 7', 'RHEL 8']
        instance_sizes = ['Small', 'Medium', 'Large', 'XLarge', 'XXLarge']
        clusters = [f'Cluster_{i}' for i in range(1, 11)]
        locations = ['US-East', 'US-West', 'EU-Central', 'Asia-Pacific', 'Canada-Central']
        
        # Administrator details
        first_names = ['John', 'Jane', 'Mike', 'Sarah', 'David', 'Lisa', 'Chris', 'Amy', 'Tom', 'Emma']
        last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez']
        domains = ['xyzcorp.com', 'neostats.com', 'techcorp.com']
        
        data = []
        for i in range(1, num_servers + 1):
            server_id = f'SERVER_{i:03d}'
            cluster = random.choice(clusters)
            location = random.choice(locations)
            os_type = random.choice(os_types)
            instance_size = random.choice(instance_sizes)
            
            # Administrator contact
            admin_first = random.choice(first_names)
            admin_last = random.choice(last_names)
            admin_email = f"{admin_first.lower()}.{admin_last.lower()}@{random.choice(domains)}"
            admin_phone = f"+1-{random.randint(200, 999)}-{random.randint(100, 999)}-{random.randint(1000, 9999)}"
            
            # Server specifications
            cpu_cores = {'Small': 2, 'Medium': 4, 'Large': 8, 'XLarge': 16, 'XXLarge': 32}[instance_size]
            memory_gb = {'Small': 4, 'Medium': 8, 'Large': 16, 'XLarge': 32, 'XXLarge': 64}[instance_size]
            storage_gb = {'Small': 100, 'Medium': 250, 'Large': 500, 'XLarge': 1000, 'XXLarge': 2000}[instance_size]
            
            data.append({
                'Server_ID': server_id,
                'Server_Name': f'VM-{i:03d}',
                'Cluster': cluster,
                'Location': location,
                'OS_Type': os_type,
                'Instance_Size': instance_size,
                'CPU_Cores': cpu_cores,
                'Memory_GB': memory_gb,
                'Storage_GB': storage_gb,
                'Admin_First_Name': admin_first,
                'Admin_Last_Name': admin_last,
                'Admin_Email': admin_email,
                'Admin_Phone': admin_phone,
                'Deployment_Date': (datetime.now() - timedelta(days=random.randint(30, 365))).strftime('%Y-%m-%d'),
                'Status': random.choices(['Active', 'Maintenance', 'Decommissioned'], weights=[85, 10, 5])[0]
            })
        
        return data
    
    def generate_performance_data(self, station_name, num_records, server_ids):
        """Generate performance data for a specific station"""
        
        data = []
        base_time = datetime.now() - timedelta(days=30)
        
        for i in range(num_records):
            # Random server selection
            server_id = random.choice(server_ids)
            
            # Timestamp (last 30 days)
            timestamp = base_time + timedelta(
                days=random.randint(0, 29),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
                seconds=random.randint(0, 59)
            )
            
            # Performance metrics with realistic patterns
            # CPU usage (0-100%)
            cpu_usage = max(0, min(100, random.gauss(45, 20)))
            
            # Memory usage (0-100%)
            memory_usage = max(0, min(100, random.gauss(60, 15)))
            
            # Disk usage (0-100%)
            disk_usage = max(0, min(100, random.gauss(40, 15)))
            
            # Network I/O (MB/s)
            network_in = max(0, random.expovariate(0.1))
            network_out = max(0, random.expovariate(0.125))
            
            # Disk I/O (IOPS)
            disk_read_iops = max(0, random.randint(50, 200))
            disk_write_iops = max(0, random.randint(40, 150))
            
            # Response time (ms)
            response_time = max(1, random.expovariate(0.02))
            
            # Uptime (hours)
            uptime_hours = random.randint(1, 720)  # 1 hour to 30 days
            
            # Additional fields (not relevant for visualization as per requirements)
            config_version = f"v{random.randint(1, 5)}.{random.randint(0, 9)}"
            last_patch_date = (timestamp - timedelta(days=random.randint(1, 90))).strftime('%Y-%m-%d')
            deployment_token = f"TOKEN_{random.randint(100000, 999999)}"
            
            # Introduce some null values intentionally
            null_fields = []
            if random.random() < 0.05:  # 5% chance of null values
                null_fields = random.sample(['Network_In_MBps', 'Network_Out_MBps', 'Disk_Read_IOPS', 'Disk_Write_IOPS'], 
                                          random.randint(1, 2))
            
            record = {
                'Timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'Server_ID': server_id,
                'Station': station_name,
                'CPU_Usage_Percent': round(cpu_usage, 2),
                'Memory_Usage_Percent': round(memory_usage, 2),
                'Disk_Usage_Percent': round(disk_usage, 2),
                'Network_In_MBps': None if 'Network_In_MBps' in null_fields else round(network_in, 2),
                'Network_Out_MBps': None if 'Network_Out_MBps' in null_fields else round(network_out, 2),
                'Disk_Read_IOPS': None if 'Disk_Read_IOPS' in null_fields else disk_read_iops,
                'Disk_Write_IOPS': None if 'Disk_Write_IOPS' in null_fields else disk_write_iops,
                'Response_Time_ms': round(response_time, 2),
                'Uptime_Hours': uptime_hours,
                'Config_Version': config_version,
                'Last_Patch_Date': last_patch_date,
                'Deployment_Token': deployment_token
            }
            
            data.append(record)
        
        return data
    
    def create_csv_files(self, output_dir):
        """Create CSV files for each dataset"""
        
        print("Generating Server Metadata...")
        server_metadata = self.generate_server_metadata(100)
        server_ids = [record['Server_ID'] for record in server_metadata]
        
        print("Generating Station 1 Performance Data...")
        station1_data = self.generate_performance_data('Station1', 3000, server_ids)
        
        print("Generating Station 2 Performance Data...")
        station2_data = self.generate_performance_data('Station2', 2000, server_ids)
        
        # Write CSV files
        metadata_file = os.path.join(output_dir, 'server_metadata.csv')
        station1_file = os.path.join(output_dir, 'server_performance_station1.csv')
        station2_file = os.path.join(output_dir, 'server_performance_station2.csv')
        
        # Write metadata
        with open(metadata_file, 'w', newline='', encoding='utf-8') as f:
            if server_metadata:
                writer = csv.DictWriter(f, fieldnames=server_metadata[0].keys())
                writer.writeheader()
                writer.writerows(server_metadata)
        
        # Write station 1 data
        with open(station1_file, 'w', newline='', encoding='utf-8') as f:
            if station1_data:
                writer = csv.DictWriter(f, fieldnames=station1_data[0].keys())
                writer.writeheader()
                writer.writerows(station1_data)
        
        # Write station 2 data
        with open(station2_file, 'w', newline='', encoding='utf-8') as f:
            if station2_data:
                writer = csv.DictWriter(f, fieldnames=station2_data[0].keys())
                writer.writeheader()
                writer.writerows(station2_data)
        
        print(f"CSV files created successfully in: {output_dir}")
        print(f"Server Metadata: {len(server_metadata)} records")
        print(f"Station 1 Performance: {len(station1_data)} records")
        print(f"Station 2 Performance: {len(station2_data)} records")
        
        return server_metadata, station1_data, station2_data

def main():
    """Main function to generate sample data"""
    generator = SimpleDataGenerator()
    
    # Ensure output directory exists
    os.makedirs('data/raw', exist_ok=True)
    
    # Generate CSV files
    metadata, station1, station2 = generator.create_csv_files('data/raw')
    
    print("\nData generation completed successfully!")
    print(f"Files created in: {os.path.abspath('data/raw')}")

if __name__ == "__main__":
    main()
