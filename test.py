# cleaner.py
import pandas as pd
import numpy as np
import sqlalchemy
import matplotlib.pyplot as plt
import seaborn as sns
import os

class DatasetProcessor:
  

    def __init__(self, db_connection_string):
      
        print(" Initializing Dataset Processor")
        try:
            self.engine = sqlalchemy.create_engine(db_connection_string)
            print(" Database engine created successfully.")
        except Exception as e:
            print(f" Error creating database engine: {e}")
            self.engine = None
        
        self.raw_df = None
        self.cleaned_df = None
        self.missing_data_log = None
        self.source_file_path = None

    def load_dataset(self, file_path):
      
        print(f"\nLoading dataset from: {file_path}")
        self.source_file_path = file_path
        
        try:
            if file_path.endswith('.csv'):
                self.raw_df = pd.read_csv(file_path)
            elif file_path.endswith('.json'):
                self.raw_df = pd.read_json(file_path)
            else:
                print(" Unsupported file")
                return
            
            print("Dataset loaded successfully.")
            print(f"Original shape: {self.raw_df.shape[0]} rows, {self.raw_df.shape[1]} columns.")
            
        except FileNotFoundError:
            print(f" Error: File not found at {file_path}")
        except Exception as e:
            print(f" An error occurred while loading the file: {e}")

    def clean_data(self, missing_values_strategy='drop'):

     
        if self.raw_df is None:
            print(" No dataset loaded. Please load a dataset first.")
            return

        print("\n Starting data cleaning process")
        df = self.raw_df.copy()

      
        num_duplicates = df.duplicated().sum()
        if num_duplicates > 0:
            print(f"Found and removed {num_duplicates} duplicate row(s).")
            df.drop_duplicates(inplace=True)
        else:
            print("No duplicate rows found.")

       
        self.missing_data_log = df[df.isnull().any(axis=1)]
        print(f"Found {len(self.missing_data_log)} row(s) with missing values.")

       
        if missing_values_strategy == 'drop':
            print("Dropping rows with any missing values.")
            df.dropna(inplace=True)
        elif missing_values_strategy == 'fill_mean':
            print("Filling missing numeric values with column mean.")
            for col in df.select_dtypes(include=np.number).columns:
                if df[col].isnull().sum() > 0:
                    mean_val = df[col].mean()
                    df[col].fillna(mean_val, inplace=True)
                    print(f" Filled NaNs in '{col}' with mean value: {mean_val:.2f}")
        else:
            print(f" Unknown strategy for missing values: {missing_values_strategy}")
            return
            
        self.cleaned_df = df
        print(" Data cleaning complete.")
        print(f"Cleaned shape: {self.cleaned_df.shape[0]} rows, {self.cleaned_df.shape[1]} columns.")

    def visualize_summary(self, save_path='visualizations'):
     
        if self.cleaned_df is None:
            print("No cleaned data available for visualization.")
            return

        print(f"\n Generating visualizations")
        if not os.path.exists(save_path):
            os.makedirs(save_path)

     
        print("--- Data Summary ---")
        print(self.cleaned_df.describe(include='all'))
        
        
        numeric_cols = self.cleaned_df.select_dtypes(include=np.number).columns
        if len(numeric_cols) > 0:
            plt.figure(figsize=(12, 6))
            sns.boxplot(data=self.cleaned_df[numeric_cols])
            plt.title('Outlier Detection via Box Plots')
            plt.ylabel('Values')
            plt.xlabel('Features')
            plot_file = os.path.join(save_path, 'outliers_boxplot.png')
            plt.savefig(plot_file)
            plt.close()
            print(f" Outlier boxplot saved to {plot_file}")
            

        
        self.cleaned_df[numeric_cols].hist(figsize=(12, 8), bins=15)
        plt.suptitle('Distribution of Numeric Features')
        plot_file = os.path.join(save_path, 'numeric_histograms.png')
        plt.savefig(plot_file)
        plt.close()
        print(f"Histograms saved to {plot_file}")

    def save_to_database(self, table_name):
     
        if self.cleaned_df is None or self.engine is None:
            print(" Cannot save to DB. Ensure data is cleaned and DB engine is configured.")
            return
            
        print(f"\n Saving cleaned data to database table: '{table_name}'")
        try:
            
            df_to_save = self.cleaned_df.copy()
            df_to_save['source_file'] = os.path.basename(self.source_file_path)
            
            df_to_save.to_sql(table_name, self.engine, if_exists='replace', index=False)
            print(" Data successfully saved to PostgreSQL.")
        except Exception as e:
            print(f" An error occurred while saving to the database: {e}")

    def export_cleaned_csv(self, output_path):
      
        if self.cleaned_df is None:
            print(" No cleaned data to export.")
            return

        print(f"\n Exporting cleaned data to CSV: {output_path}")
        try:
            self.cleaned_df.to_csv(output_path, index=False)
            print(" CSV export complete.")
        except Exception as e:
            print(f" An error occurred during CSV export: {e}")

    def save_error_log(self, log_path):
      
        if self.missing_data_log is None or self.missing_data_log.empty:
            print("\n No missing data was found to log.")
            return

        print(f"\n Saving missing data log to: {log_path}")
        try:
            with open(log_path, 'w') as f:
                f.write("--- Rows with Missing/Null Data ---\n")
                f.write(f"Source File: {self.source_file_path}\n\n")
                f.write(self.missing_data_log.to_string())
            print(" Log file saved.")
        except Exception as e:
            print(f" An error occurred while saving the log file: {e}")



if __name__ == "__main__":
   
    DB_CONNECTION_STRING = "postgresql://postgres:admin123@localhost:5432/dataset"
    
 
    processor = DatasetProcessor(db_connection_string=DB_CONNECTION_STRING)

    
    processor.load_dataset('raw_data.csv')

 
    processor.clean_data(missing_values_strategy='fill_mean')
    
  
    processor.visualize_summary(save_path='output_visuals')
    
    processor.save_to_database(table_name='cleaned_plant_data')
    
  
    processor.export_cleaned_csv(output_path='cleaned_output.csv')

    
    processor.save_error_log(log_path='missing_data_log.txt')
    
    print("\n All tasks completed!")