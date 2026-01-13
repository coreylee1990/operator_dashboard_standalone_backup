import os
import pandas as pd

class AuditProcessingSystem:
    def print_debug(self):
        """Print debug information about the processor."""
        self.logger.info("\n==== DEBUG INFO ====")
        self.logger.info(f"Operator required columns: {self.operator_required_columns}")
        self.logger.info(f"Vehicle required columns: {self.vehicle_required_columns}")
        
        # Print some sample source files
        for file_type in ['operator', 'vehicle']:
            source_dir = self.config[f'{file_type}_source_dir']
            files = [f for f in os.listdir(source_dir) if f.endswith('.xlsx')]
            
            if files:
                sample_file = os.path.join(source_dir, files[0])
                try:
                    df = pd.read_excel(sample_file)
                    self.logger.info(f"\nSample {file_type} file: {files[0]}")
                    self.logger.info(f"Columns: {list(df.columns)}")
                except Exception as e:
                    self.logger.error(f"Error reading sample file {sample_file}: {e}")
        
        self.logger.info("==== END DEBUG INFO ====\n") 