"""
Test script to verify the transformation fix
"""

import os
import sys

def test_transformation():
    """Test the transformation script"""
    print("Testing data transformation...")
    
    # Check if processed data exists
    if not os.path.exists('data/processed/server_metadata_processed.csv'):
        print("❌ Processed data not found. Please run ingestion first.")
        return False
    
    try:
        # Import and run transformation
        import subprocess
        result = subprocess.run([sys.executable, 'run_transformation.py'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Transformation completed successfully!")
            print("Output:", result.stdout[-500:])  # Last 500 chars
            return True
        else:
            print("❌ Transformation failed!")
            print("Error:", result.stderr[-500:])  # Last 500 chars
            return False
            
    except Exception as e:
        print(f"❌ Error running transformation: {str(e)}")
        return False

if __name__ == "__main__":
    test_transformation()
