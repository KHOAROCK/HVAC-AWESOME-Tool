import pandas as pd
import os
import sys

# Set encoding for terminal
sys.stdout.reconfigure(encoding='utf-8')

file_path = r"d:\01.ANTIGRAVITY_SKILLS\05_MEP\Projects\01.DUCT_CALCULATOR\1. HTS EM02 - BANG TINH HUT KHOI-2023 v2.xlsx"

if os.path.exists(file_path):
    try:
        xl = pd.ExcelFile(file_path)
        print(f"Sheets available: {xl.sheet_names}")
        
        target_sheet = 'Hút khói hành lang'
        if target_sheet in xl.sheet_names:
            print(f"\n--- Analysis of {target_sheet} ---")
            df = pd.read_excel(file_path, sheet_name=target_sheet, header=None, nrows=50)
            
            # Print columns and some data rows carefully
            for i, row in df.iterrows():
                row_str = " | ".join([str(val).replace('\n', ' ') for val in row.values])
                print(f"Row {i}: {row_str}")
                
    except Exception as e:
        print(f"Error: {e}")
else:
    print("File not found.")
