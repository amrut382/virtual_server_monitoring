"""
Power BI Data Preparation Script
Prepares data for Power BI dashboard consumption
"""

import pandas as pd
import sqlite3
import os
from datetime import datetime, timedelta
import json

class PowerBIPreparation:
    """
    Prepares data for Power BI dashboard
    """
    
    def __init__(self, db_path='data/database/server_monitoring.db', output_dir='powerbi'):
        self.db_path = db_path
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def load_data_from_database(self):
        """Load all data from SQLite database"""
        conn = sqlite3.connect(self.db_path)
        
        # Load all tables
        performance_data = pd.read_sql_query("SELECT * FROM server_performance", conn)
        metadata = pd.read_sql_query("SELECT * FROM server_metadata", conn)
        server_summary = pd.read_sql_query("SELECT * FROM server_summary", conn)
        cluster_summary = pd.read_sql_query("SELECT * FROM cluster_summary", conn)
        location_summary = pd.read_sql_query("SELECT * FROM location_summary", conn)
        daily_summary = pd.read_sql_query("SELECT * FROM daily_summary", conn)
        
        conn.close()
        
        return {
            'performance_data': performance_data,
            'metadata': metadata,
            'server_summary': server_summary,
            'cluster_summary': cluster_summary,
            'location_summary': location_summary,
            'daily_summary': daily_summary
        }
    
    def create_kpi_metrics(self, data):
        """Create KPI metrics for Power BI"""
        
        # Overall KPIs
        kpis = {
            'total_servers': len(data['metadata']),
            'active_servers': len(data['performance_data']['Server_ID'].unique()),
            'total_performance_records': len(data['performance_data']),
            'avg_cpu_usage': data['performance_data']['CPU_Usage_Percent'].mean(),
            'avg_memory_usage': data['performance_data']['Memory_Usage_Percent'].mean(),
            'avg_disk_usage': data['performance_data']['Disk_Usage_Percent'].mean(),
            'avg_response_time': data['performance_data']['Response_Time_ms'].mean(),
            'avg_performance_score': data['performance_data']['Performance_Score'].mean(),
            'critical_servers': len(data['performance_data'][data['performance_data']['Performance_Status'] == 'Critical']['Server_ID'].unique()),
            'excellent_servers': len(data['performance_data'][data['performance_data']['Performance_Status'] == 'Excellent']['Server_ID'].unique())
        }
        
        # Calculate uptime statistics
        uptime_stats = data['performance_data'].groupby('Server_ID')['Uptime_Hours'].max()
        kpis.update({
            'avg_uptime_hours': uptime_stats.mean(),
            'max_uptime_hours': uptime_stats.max(),
            'min_uptime_hours': uptime_stats.min()
        })
        
        # Calculate availability percentage
        total_possible_uptime = len(data['performance_data']['Date'].unique()) * 24
        kpis['avg_availability_percent'] = (kpis['avg_uptime_hours'] / total_possible_uptime) * 100
        
        return kpis
    
    def create_time_series_data(self, data):
        """Create time series data for trend analysis"""
        
        # Daily aggregations
        daily_trends = data['performance_data'].groupby('Date').agg({
            'CPU_Usage_Percent': 'mean',
            'Memory_Usage_Percent': 'mean',
            'Disk_Usage_Percent': 'mean',
            'Response_Time_ms': 'mean',
            'Performance_Score': 'mean',
            'Server_ID': 'nunique'
        }).reset_index()
        
        daily_trends.columns = ['Date', 'Avg_CPU_Usage', 'Avg_Memory_Usage', 'Avg_Disk_Usage', 
                               'Avg_Response_Time', 'Avg_Performance_Score', 'Active_Servers']
        
        # Hourly patterns
        hourly_patterns = data['performance_data'].groupby('Hour').agg({
            'CPU_Usage_Percent': 'mean',
            'Memory_Usage_Percent': 'mean',
            'Disk_Usage_Percent': 'mean',
            'Response_Time_ms': 'mean',
            'Performance_Score': 'mean'
        }).reset_index()
        
        hourly_patterns.columns = ['Hour', 'Avg_CPU_Usage', 'Avg_Memory_Usage', 'Avg_Disk_Usage',
                                  'Avg_Response_Time', 'Avg_Performance_Score']
        
        return {
            'daily_trends': daily_trends,
            'hourly_patterns': hourly_patterns
        }
    
    def create_alert_data(self, data):
        """Create alert and anomaly data"""
        
        # Performance alerts
        performance_alerts = data['performance_data'][
            (data['performance_data']['CPU_Usage_Percent'] > 90) |
            (data['performance_data']['Memory_Usage_Percent'] > 90) |
            (data['performance_data']['Disk_Usage_Percent'] > 90) |
            (data['performance_data']['Response_Time_ms'] > 1000) |
            (data['performance_data']['Performance_Status'] == 'Critical')
        ].copy()
        
        # Add alert severity
        def calculate_alert_severity(row):
            severity_score = 0
            if row['CPU_Usage_Percent'] > 90: severity_score += 1
            if row['Memory_Usage_Percent'] > 90: severity_score += 1
            if row['Disk_Usage_Percent'] > 90: severity_score += 1
            if row['Response_Time_ms'] > 1000: severity_score += 1
            if row['Performance_Status'] == 'Critical': severity_score += 2
            
            if severity_score >= 3:
                return 'High'
            elif severity_score >= 2:
                return 'Medium'
            else:
                return 'Low'
        
        performance_alerts['Alert_Severity'] = performance_alerts.apply(calculate_alert_severity, axis=1)
        
        # Resource optimization recommendations
        optimization_recommendations = []
        
        for server_id in data['performance_data']['Server_ID'].unique():
            server_data = data['performance_data'][data['performance_data']['Server_ID'] == server_id]
            avg_cpu = server_data['CPU_Usage_Percent'].mean()
            avg_memory = server_data['Memory_Usage_Percent'].mean()
            avg_disk = server_data['Disk_Usage_Percent'].mean()
            
            recommendations = []
            if avg_cpu > 80:
                recommendations.append('Consider CPU upgrade or load balancing')
            if avg_memory > 80:
                recommendations.append('Consider memory upgrade')
            if avg_disk > 80:
                recommendations.append('Consider storage expansion')
            if avg_cpu < 20 and avg_memory < 20:
                recommendations.append('Consider downsizing instance')
            
            if recommendations:
                optimization_recommendations.append({
                    'Server_ID': server_id,
                    'Avg_CPU_Usage': avg_cpu,
                    'Avg_Memory_Usage': avg_memory,
                    'Avg_Disk_Usage': avg_disk,
                    'Recommendations': '; '.join(recommendations)
                })
        
        return {
            'performance_alerts': performance_alerts,
            'optimization_recommendations': pd.DataFrame(optimization_recommendations)
        }
    
    def create_powerbi_datasets(self):
        """Create all datasets for Power BI"""
        
        print("Loading data from database...")
        data = self.load_data_from_database()
        
        print("Creating KPI metrics...")
        kpis = self.create_kpi_metrics(data)
        
        print("Creating time series data...")
        time_series = self.create_time_series_data(data)
        
        print("Creating alert data...")
        alerts = self.create_alert_data(data)
        
        # Save all datasets as CSV files for Power BI
        datasets = {
            'server_performance': data['performance_data'],
            'server_metadata': data['metadata'],
            'server_summary': data['server_summary'],
            'cluster_summary': data['cluster_summary'],
            'location_summary': data['location_summary'],
            'daily_summary': data['daily_summary'],
            'daily_trends': time_series['daily_trends'],
            'hourly_patterns': time_series['hourly_patterns'],
            'performance_alerts': alerts['performance_alerts'],
            'optimization_recommendations': alerts['optimization_recommendations']
        }
        
        # Save datasets
        for name, dataset in datasets.items():
            if not dataset.empty:
                file_path = os.path.join(self.output_dir, f'{name}.csv')
                dataset.to_csv(file_path, index=False)
                print(f"Saved {name}: {len(dataset)} records to {file_path}")
        
        # Save KPIs as JSON
        kpis_file = os.path.join(self.output_dir, 'kpi_metrics.json')
        with open(kpis_file, 'w') as f:
            json.dump(kpis, f, indent=2, default=str)
        print(f"Saved KPIs to {kpis_file}")
        
        # Create Power BI data model documentation
        self.create_data_model_documentation(datasets, kpis)
        
        return datasets, kpis
    
    def create_data_model_documentation(self, datasets, kpis):
        """Create documentation for Power BI data model"""
        
        doc = {
            'data_model': {
                'description': 'Virtual Server Monitoring Data Model for Power BI',
                'created_date': datetime.now().isoformat(),
                'tables': {}
            },
            'kpis': kpis,
            'relationships': [
                {
                    'from_table': 'server_performance',
                    'from_column': 'Server_ID',
                    'to_table': 'server_metadata',
                    'to_column': 'Server_ID',
                    'relationship_type': 'Many-to-One'
                },
                {
                    'from_table': 'server_performance',
                    'from_column': 'Cluster',
                    'to_table': 'cluster_summary',
                    'to_column': 'Cluster',
                    'relationship_type': 'Many-to-One'
                },
                {
                    'from_table': 'server_performance',
                    'from_column': 'Location',
                    'to_table': 'location_summary',
                    'to_column': 'Location',
                    'relationship_type': 'Many-to-One'
                }
            ]
        }
        
        # Add table descriptions
        table_descriptions = {
            'server_performance': 'Main performance data with metrics and derived KPIs',
            'server_metadata': 'Server configuration and metadata',
            'server_summary': 'Aggregated server-level performance summary',
            'cluster_summary': 'Cluster-level performance aggregations',
            'location_summary': 'Location-based performance aggregations',
            'daily_summary': 'Daily performance trends',
            'daily_trends': 'Time series data for trend analysis',
            'hourly_patterns': 'Hourly performance patterns',
            'performance_alerts': 'Performance alerts and anomalies',
            'optimization_recommendations': 'Resource optimization recommendations'
        }
        
        for table_name, description in table_descriptions.items():
            if table_name in datasets:
                doc['data_model']['tables'][table_name] = {
                    'description': description,
                    'record_count': len(datasets[table_name]),
                    'columns': list(datasets[table_name].columns)
                }
        
        # Save documentation
        doc_file = os.path.join(self.output_dir, 'data_model_documentation.json')
        with open(doc_file, 'w') as f:
            json.dump(doc, f, indent=2, default=str)
        print(f"Saved data model documentation to {doc_file}")

def main():
    """Main function to prepare Power BI data"""
    preparer = PowerBIPreparation()
    datasets, kpis = preparer.create_powerbi_datasets()
    
    print("\n=== POWER BI PREPARATION SUMMARY ===")
    print(f"Total datasets created: {len(datasets)}")
    print(f"Total KPIs calculated: {len(kpis)}")
    print(f"Output directory: {preparer.output_dir}")
    print("Power BI data preparation completed successfully!")

if __name__ == "__main__":
    main()
