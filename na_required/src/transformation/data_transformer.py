"""
Data Transformation Pipeline for Virtual Server Monitoring
Handles data cleaning, transformation, and enrichment
"""

import pandas as pd
import numpy as np
import sqlite3
import os
from datetime import datetime, timedelta
import json

class DataTransformer:
    """
    Data transformation pipeline for virtual server monitoring system
    """
    
    def __init__(self, processed_data_dir='data/processed', db_path='data/database/server_monitoring.db'):
        self.processed_data_dir = processed_data_dir
        self.db_path = db_path
        self.server_metadata = None
        self.station1_data = None
        self.station2_data = None
        self.combined_data = None
        self.transformation_log = []
        
        # Create database directory if it doesn't exist
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    def log_transformation(self, message, level='INFO'):
        """Log transformation activities"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {level}: {message}"
        self.transformation_log.append(log_entry)
        print(log_entry)
    
    def load_processed_data(self):
        """Load processed data from CSV files"""
        try:
            # Load server metadata
            metadata_path = os.path.join(self.processed_data_dir, 'server_metadata_processed.csv')
            self.server_metadata = pd.read_csv(metadata_path)
            self.log_transformation(f"Loaded server metadata: {len(self.server_metadata)} records")
            
            # Load performance data
            station1_path = os.path.join(self.processed_data_dir, 'station1_performance_processed.csv')
            station2_path = os.path.join(self.processed_data_dir, 'station2_performance_processed.csv')
            
            self.station1_data = pd.read_csv(station1_path)
            self.station1_data['Timestamp'] = pd.to_datetime(self.station1_data['Timestamp'])
            self.log_transformation(f"Loaded Station 1 data: {len(self.station1_data)} records")
            
            self.station2_data = pd.read_csv(station2_path)
            self.station2_data['Timestamp'] = pd.to_datetime(self.station2_data['Timestamp'])
            self.log_transformation(f"Loaded Station 2 data: {len(self.station2_data)} records")
            
            return True
            
        except Exception as e:
            self.log_transformation(f"Error loading processed data: {str(e)}", 'ERROR')
            return False
    
    def clean_performance_data(self, data, station_name):
        """Clean performance data and handle null values"""
        self.log_transformation(f"Cleaning {station_name} performance data...")
        
        original_count = len(data)
        
        # Handle null values in network metrics
        network_cols = ['Network_In_MBps', 'Network_Out_MBps']
        for col in network_cols:
            if col in data.columns:
                # Fill null values with median
                median_value = data[col].median()
                data[col] = data[col].fillna(median_value)
                null_count = data[col].isnull().sum()
                self.log_transformation(f"{station_name} - {col}: Filled {null_count} null values with median {median_value:.2f}")
        
        # Handle null values in disk I/O metrics
        disk_cols = ['Disk_Read_IOPS', 'Disk_Write_IOPS']
        for col in disk_cols:
            if col in data.columns:
                # Fill null values with median
                median_value = data[col].median()
                data[col] = data[col].fillna(median_value)
                null_count = data[col].isnull().sum()
                self.log_transformation(f"{station_name} - {col}: Filled {null_count} null values with median {median_value:.2f}")
        
        # Handle outliers in performance metrics
        performance_cols = ['CPU_Usage_Percent', 'Memory_Usage_Percent', 'Disk_Usage_Percent']
        for col in performance_cols:
            if col in data.columns:
                # Cap values at 0 and 100
                outliers_low = (data[col] < 0).sum()
                outliers_high = (data[col] > 100).sum()
                
                if outliers_low > 0 or outliers_high > 0:
                    data[col] = data[col].clip(0, 100)
                    self.log_transformation(f"{station_name} - {col}: Capped {outliers_low + outliers_high} outliers to 0-100% range")
        
        # Remove duplicate records
        duplicates = data.duplicated().sum()
        if duplicates > 0:
            data = data.drop_duplicates()
            self.log_transformation(f"{station_name}: Removed {duplicates} duplicate records")
        
        final_count = len(data)
        self.log_transformation(f"{station_name} cleaning completed: {original_count} -> {final_count} records")
        
        return data
    
    def calculate_derived_metrics(self, data, station_name):
        """Calculate derived metrics and KPIs"""
        self.log_transformation(f"Calculating derived metrics for {station_name}...")
        
        # Performance Score (weighted combination of key metrics)
        data['Performance_Score'] = (
            data['CPU_Usage_Percent'] * 0.3 +
            data['Memory_Usage_Percent'] * 0.3 +
            data['Disk_Usage_Percent'] * 0.2 +
            (100 - data['Response_Time_ms'] / 10) * 0.2  # Invert response time
        ).clip(0, 100)
        
        # Resource Utilization Efficiency
        data['Resource_Efficiency'] = (
            (100 - data['CPU_Usage_Percent']) * 0.4 +
            (100 - data['Memory_Usage_Percent']) * 0.4 +
            (100 - data['Disk_Usage_Percent']) * 0.2
        ) / 100
        
        # Network Throughput (MB/s)
        data['Network_Throughput_MBps'] = data['Network_In_MBps'] + data['Network_Out_MBps']
        
        # Total Disk I/O
        data['Total_Disk_IOPS'] = data['Disk_Read_IOPS'] + data['Disk_Write_IOPS']
        
        # Performance Status
        data['Performance_Status'] = pd.cut(
            data['Performance_Score'],
            bins=[0, 40, 70, 85, 100],
            labels=['Critical', 'Poor', 'Good', 'Excellent']
        )
        
        # Resource Status
        data['Resource_Status'] = pd.cut(
            data['Resource_Efficiency'],
            bins=[0, 0.3, 0.6, 0.8, 1.0],
            labels=['Overloaded', 'High', 'Moderate', 'Low']
        )
        
        # Time-based features
        data['Hour'] = data['Timestamp'].dt.hour
        data['Day_of_Week'] = data['Timestamp'].dt.day_name()
        data['Date'] = data['Timestamp'].dt.date
        
        self.log_transformation(f"{station_name}: Calculated {len([col for col in data.columns if col.startswith(('Performance_', 'Resource_', 'Network_', 'Total_'))])} derived metrics")
        
        return data
    
    def combine_performance_data(self):
        """Combine performance data from both stations"""
        self.log_transformation("Combining performance data from both stations...")
        
        # Clean both datasets
        self.station1_data = self.clean_performance_data(self.station1_data, 'Station 1')
        self.station2_data = self.clean_performance_data(self.station2_data, 'Station 2')
        
        # Calculate derived metrics
        self.station1_data = self.calculate_derived_metrics(self.station1_data, 'Station 1')
        self.station2_data = self.calculate_derived_metrics(self.station2_data, 'Station 2')
        
        # Combine datasets
        self.combined_data = pd.concat([self.station1_data, self.station2_data], ignore_index=True)
        
        # Sort by timestamp
        self.combined_data = self.combined_data.sort_values('Timestamp')
        
        self.log_transformation(f"Combined performance data: {len(self.combined_data)} total records")
        
        return self.combined_data
    
    def enrich_with_metadata(self):
        """Enrich performance data with server metadata"""
        self.log_transformation("Enriching performance data with server metadata...")
        
        # Join with server metadata
        self.combined_data = self.combined_data.merge(
            self.server_metadata,
            on='Server_ID',
            how='left'
        )
        
        # Calculate additional metrics based on server specifications
        self.combined_data['CPU_Utilization_vs_Capacity'] = (
            self.combined_data['CPU_Usage_Percent'] / 100 * self.combined_data['CPU_Cores']
        )
        
        self.combined_data['Memory_Utilization_GB'] = (
            self.combined_data['Memory_Usage_Percent'] / 100 * self.combined_data['Memory_GB']
        )
        
        self.combined_data['Storage_Utilization_GB'] = (
            self.combined_data['Disk_Usage_Percent'] / 100 * self.combined_data['Storage_GB']
        )
        
        # Calculate efficiency ratios
        self.combined_data['CPU_Efficiency'] = (
            self.combined_data['CPU_Utilization_vs_Capacity'] / self.combined_data['CPU_Cores']
        )
        
        self.combined_data['Memory_Efficiency'] = (
            self.combined_data['Memory_Utilization_GB'] / self.combined_data['Memory_GB']
        )
        
        self.combined_data['Storage_Efficiency'] = (
            self.combined_data['Storage_Utilization_GB'] / self.combined_data['Storage_GB']
        )
        
        # Add server age
        self.combined_data['Deployment_Date'] = pd.to_datetime(self.combined_data['Deployment_Date'])
        self.combined_data['Server_Age_Days'] = (
            self.combined_data['Timestamp'].dt.date - self.combined_data['Deployment_Date'].dt.date
        ).dt.days
        
        self.log_transformation(f"Data enrichment completed: {len(self.combined_data)} enriched records")
        
        return self.combined_data
    
    def create_summary_metrics(self):
        """Create summary metrics and KPIs"""
        self.log_transformation("Creating summary metrics and KPIs...")
        
        # Server-level summary
        server_summary = self.combined_data.groupby('Server_ID').agg({
            'CPU_Usage_Percent': ['mean', 'max', 'std'],
            'Memory_Usage_Percent': ['mean', 'max', 'std'],
            'Disk_Usage_Percent': ['mean', 'max', 'std'],
            'Response_Time_ms': ['mean', 'max', 'std'],
            'Performance_Score': ['mean', 'min'],
            'Resource_Efficiency': ['mean', 'min'],
            'Uptime_Hours': 'max',
            'Timestamp': ['min', 'max', 'count']
        }).round(2)
        
        # Flatten column names
        server_summary.columns = ['_'.join(col).strip() for col in server_summary.columns]
        server_summary = server_summary.reset_index()
        
        # Add server metadata to summary
        server_summary = server_summary.merge(
            self.server_metadata[['Server_ID', 'Server_Name', 'Cluster', 'Location', 'OS_Type', 'Instance_Size']],
            on='Server_ID',
            how='left'
        )
        
        # Cluster-level summary
        cluster_summary = self.combined_data.groupby('Cluster').agg({
            'CPU_Usage_Percent': 'mean',
            'Memory_Usage_Percent': 'mean',
            'Disk_Usage_Percent': 'mean',
            'Performance_Score': 'mean',
            'Server_ID': 'nunique'
        }).round(2)
        cluster_summary.columns = ['Avg_CPU_Usage', 'Avg_Memory_Usage', 'Avg_Disk_Usage', 'Avg_Performance_Score', 'Server_Count']
        cluster_summary = cluster_summary.reset_index()
        
        # Location-level summary
        location_summary = self.combined_data.groupby('Location').agg({
            'CPU_Usage_Percent': 'mean',
            'Memory_Usage_Percent': 'mean',
            'Disk_Usage_Percent': 'mean',
            'Performance_Score': 'mean',
            'Server_ID': 'nunique'
        }).round(2)
        location_summary.columns = ['Avg_CPU_Usage', 'Avg_Memory_Usage', 'Avg_Disk_Usage', 'Avg_Performance_Score', 'Server_Count']
        location_summary = location_summary.reset_index()
        
        # Time-based summary (daily)
        daily_summary = self.combined_data.groupby('Date').agg({
            'CPU_Usage_Percent': 'mean',
            'Memory_Usage_Percent': 'mean',
            'Disk_Usage_Percent': 'mean',
            'Performance_Score': 'mean',
            'Server_ID': 'nunique'
        }).round(2)
        daily_summary.columns = ['Avg_CPU_Usage', 'Avg_Memory_Usage', 'Avg_Disk_Usage', 'Avg_Performance_Score', 'Active_Servers']
        daily_summary = daily_summary.reset_index()
        
        self.log_transformation("Summary metrics created successfully")
        
        return {
            'server_summary': server_summary,
            'cluster_summary': cluster_summary,
            'location_summary': location_summary,
            'daily_summary': daily_summary
        }
    
    def store_in_database(self, summary_metrics):
        """Store transformed data in SQLite database"""
        self.log_transformation("Storing transformed data in database...")
        
        try:
            # Connect to database
            conn = sqlite3.connect(self.db_path)
            
            # Store main performance data
            self.combined_data.to_sql('server_performance', conn, if_exists='replace', index=False)
            self.log_transformation(f"Stored {len(self.combined_data)} performance records")
            
            # Store server metadata
            self.server_metadata.to_sql('server_metadata', conn, if_exists='replace', index=False)
            self.log_transformation(f"Stored {len(self.server_metadata)} metadata records")
            
            # Store summary metrics
            summary_metrics['server_summary'].to_sql('server_summary', conn, if_exists='replace', index=False)
            summary_metrics['cluster_summary'].to_sql('cluster_summary', conn, if_exists='replace', index=False)
            summary_metrics['location_summary'].to_sql('location_summary', conn, if_exists='replace', index=False)
            summary_metrics['daily_summary'].to_sql('daily_summary', conn, if_exists='replace', index=False)
            
            # Create indexes for better performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_server_performance_server_id ON server_performance(Server_ID)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_server_performance_timestamp ON server_performance(Timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_server_performance_cluster ON server_performance(Cluster)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_server_performance_location ON server_performance(Location)")
            
            conn.commit()
            conn.close()
            
            self.log_transformation("Database storage completed successfully")
            return True
            
        except Exception as e:
            self.log_transformation(f"Error storing data in database: {str(e)}", 'ERROR')
            return False
    
    def run_transformation(self):
        """Run the complete data transformation pipeline"""
        self.log_transformation("Starting data transformation pipeline...")
        
        # Load processed data
        if not self.load_processed_data():
            return False
        
        # Combine and clean performance data
        self.combine_performance_data()
        
        # Enrich with metadata
        self.enrich_with_metadata()
        
        # Create summary metrics
        summary_metrics = self.create_summary_metrics()
        
        # Store in database
        if not self.store_in_database(summary_metrics):
            return False
        
        self.log_transformation("Data transformation pipeline completed successfully!")
        return True

def main():
    """Main function to run data transformation"""
    transformer = DataTransformer()
    success = transformer.run_transformation()
    
    if success:
        print("\n=== TRANSFORMATION SUMMARY ===")
        print(f"Combined Performance Data: {len(transformer.combined_data)} records")
        print(f"Server Metadata: {len(transformer.server_metadata)} records")
        print(f"Database: {transformer.db_path}")
        print("Transformation completed successfully!")
    else:
        print("Data transformation failed. Please check the logs above.")

if __name__ == "__main__":
    main()
