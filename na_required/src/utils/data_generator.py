"""
Data Generator for Virtual Server Monitoring Project
Creates sample Excel files matching the requirements:
- Server_Metadata: 100 records
- Server_Performance_Station1: 3,000 records  
- Server_Performance_Station2: 2,000 records
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os

class ServerDataGenerator:
    def __init__(self):
        self.random_seed = 42
        np.random.seed(self.random_seed)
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
        
        return pd.DataFrame(data)
    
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
            cpu_usage = max(0, min(100, np.random.normal(45, 20)))
            
            # Memory usage (0-100%)
            memory_usage = max(0, min(100, np.random.normal(60, 15)))
            
            # Disk usage (0-100%)
            disk_usage = max(0, min(100, np.random.normal(40, 15)))
            
            # Network I/O (MB/s)
            network_in = max(0, np.random.exponential(10))
            network_out = max(0, np.random.exponential(8))
            
            # Disk I/O (IOPS)
            disk_read_iops = max(0, np.random.poisson(100))
            disk_write_iops = max(0, np.random.poisson(80))
            
            # Response time (ms)
            response_time = max(1, np.random.exponential(50))
            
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
                'Timestamp': timestamp,
                'Server_ID': server_id,
                'Station': station_name,
                'CPU_Usage_Percent': cpu_usage,
                'Memory_Usage_Percent': memory_usage,
                'Disk_Usage_Percent': disk_usage,
                'Network_In_MBps': None if 'Network_In_MBps' in null_fields else network_in,
                'Network_Out_MBps': None if 'Network_Out_MBps' in null_fields else network_out,
                'Disk_Read_IOPS': None if 'Disk_Read_IOPS' in null_fields else disk_read_iops,
                'Disk_Write_IOPS': None if 'Disk_Write_IOPS' in null_fields else disk_write_iops,
                'Response_Time_ms': response_time,
                'Uptime_Hours': uptime_hours,
                'Config_Version': config_version,
                'Last_Patch_Date': last_patch_date,
                'Deployment_Token': deployment_token
            }
            
            data.append(record)
        
        return pd.DataFrame(data)
    
    def create_excel_file(self, output_path):
        """Create Excel file with all three sheets"""
        
        print("Generating Server Metadata...")
        server_metadata = self.generate_server_metadata(100)
        server_ids = server_metadata['Server_ID'].tolist()
        
        print("Generating Station 1 Performance Data...")
        station1_data = self.generate_performance_data('Station1', 3000, server_ids)
        
        print("Generating Station 2 Performance Data...")
        station2_data = self.generate_performance_data('Station2', 2000, server_ids)
        
        # Create Excel file with multiple sheets
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            server_metadata.to_excel(writer, sheet_name='Server_Metadata', index=False)
            station1_data.to_excel(writer, sheet_name='Server_Performance_Station1', index=False)
            station2_data.to_excel(writer, sheet_name='Server_Performance_Station2', index=False)
        
        print(f"Excel file created successfully: {output_path}")
        print(f"Server Metadata: {len(server_metadata)} records")
        print(f"Station 1 Performance: {len(station1_data)} records")
        print(f"Station 2 Performance: {len(station2_data)} records")
        
        return server_metadata, station1_data, station2_data

def main():
    """Main function to generate sample data"""
    generator = ServerDataGenerator()
    
    # Ensure output directory exists
    os.makedirs('data/raw', exist_ok=True)
    
    # Generate Excel file
    output_file = 'data/raw/server_data.xlsx'
    metadata, station1, station2 = generator.create_excel_file(output_file)
    
    print("\nData generation completed successfully!")
    print(f"Files created in: {os.path.abspath('data/raw')}")

if __name__ == "__main__":
    main()
