"""
Data Cleaning Script for Part B - Canada Life Case Study
========================================================
This script cleans and prepares the 4 CSV files for Power BI import.

Input: Raw CSV files in ../data/
Output: Cleaned CSV files in data_cleaned/

Author: Data Analyst
Date: 2024-12-19
"""

import pandas as pd
import numpy as np
import os
from pathlib import Path
from datetime import datetime

# Configuration
BASE_DIR = Path(__file__).parent
# Try partB/data first, fallback to ../data
DATA_DIR = BASE_DIR / "data"
if not DATA_DIR.exists():
    DATA_DIR = BASE_DIR.parent / "data"
OUTPUT_DIR = BASE_DIR / "data_cleaned"

# Create output directory if it doesn't exist
OUTPUT_DIR.mkdir(exist_ok=True)

# Initialize cleaning report
cleaning_report = []
cleaning_report.append("=" * 60)
cleaning_report.append("Data Cleaning Report")
cleaning_report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
cleaning_report.append("=" * 60)
cleaning_report.append("")


def log_message(message):
    """Add message to cleaning report"""
    print(message)
    cleaning_report.append(message)


def clean_aum_file():
    """Clean AUM by age & asset class.csv"""
    log_message("\n1. Cleaning: AUM by age & asset class.csv")
    log_message("-" * 60)
    
    input_file = DATA_DIR / "AUM by age & asset class.csv"
    output_file = OUTPUT_DIR / "AUM_by_age_asset_class_cleaned.csv"
    
    # Read data
    df = pd.read_csv(input_file)
    original_rows = len(df)
    log_message(f"   Original rows: {original_rows}")
    
    # Clean column names (remove leading/trailing spaces)
    df.columns = df.columns.str.strip()
    log_message(f"   Cleaned column names: {list(df.columns)}")
    
    # Convert AUM to numeric (remove commas)
    if 'AUM' in df.columns:
        df['AUM'] = df['AUM'].astype(str).str.replace(',', '').astype(float)
        log_message(f"   Converted AUM to numeric")
        log_message(f"   AUM range: ${df['AUM'].min():,.2f} - ${df['AUM'].max():,.2f}")
    
    # Ensure Year is integer
    if 'Year' in df.columns:
        df['Year'] = df['Year'].astype(int)
        log_message(f"   Year range: {df['Year'].min()} - {df['Year'].max()}")
    
    # Validate data
    assert df['AUM'].notna().all(), "AUM contains null values"
    assert df['Year'].notna().all(), "Year contains null values"
    
    # Save cleaned data
    df.to_csv(output_file, index=False)
    log_message(f"   [OK] Saved cleaned file: {output_file.name}")
    log_message(f"   Final rows: {len(df)}")
    
    return df


def clean_fund_transfers_file():
    """Clean Fund to fund transfers.csv"""
    log_message("\n2. Cleaning: Fund to fund transfers.csv")
    log_message("-" * 60)
    
    input_file = DATA_DIR / "Fund to fund transfers.csv"
    output_file = OUTPUT_DIR / "Fund_to_fund_transfers_cleaned.csv"
    
    # Read data
    df = pd.read_csv(input_file)
    original_rows = len(df)
    log_message(f"   Original rows: {original_rows}")
    
    # Handle NaN values in From Amount and To Amount
    # Replace NaN with 0 for easier handling in Power BI
    df['From Amount'] = df['From Amount'].fillna(0)
    df['To Amount'] = df['To Amount'].fillna(0)
    
    # Convert to numeric
    df['From Amount'] = pd.to_numeric(df['From Amount'], errors='coerce').fillna(0)
    df['To Amount'] = pd.to_numeric(df['To Amount'], errors='coerce').fillna(0)
    
    log_message(f"   Handled NaN values in From Amount and To Amount")
    log_message(f"   From Amount: {df['From Amount'].sum():,.2f} total")
    log_message(f"   To Amount: {df['To Amount'].sum():,.2f} total")
    
    # Create Transfer_Direction column for easier analysis
    df['Transfer_Direction'] = df.apply(
        lambda row: 'Out' if row['From Amount'] > 0 else 'In', axis=1
    )
    log_message(f"   Created Transfer_Direction column")
    log_message(f"   Transfer directions: {df['Transfer_Direction'].value_counts().to_dict()}")
    
    # Normalize Fund code (uppercase, strip spaces)
    if 'Fund code' in df.columns:
        df['Fund code'] = df['Fund code'].astype(str).str.upper().str.strip()
        log_message(f"   Normalized Fund code (uppercase, trimmed)")
        log_message(f"   Unique funds: {df['Fund code'].nunique()}")
    
    # Validate data
    assert df['From Amount'].notna().all(), "From Amount contains null values"
    assert df['To Amount'].notna().all(), "To Amount contains null values"
    
    # Save cleaned data
    df.to_csv(output_file, index=False)
    log_message(f"   [OK] Saved cleaned file: {output_file.name}")
    log_message(f"   Final rows: {len(df)}")
    
    return df


def clean_grs_file():
    """Clean GRS client classification.csv"""
    log_message("\n3. Cleaning: GRS client classification.csv")
    log_message("-" * 60)
    
    input_file = DATA_DIR / "GRS client classification.csv"
    output_file = OUTPUT_DIR / "GRS_client_classification_cleaned.csv"
    
    # Read data
    df = pd.read_csv(input_file)
    original_rows = len(df)
    log_message(f"   Original rows: {original_rows}")
    
    # Rename key columns first (before cleaning column names)
    # Note: Cashflow column has 3 leading spaces, Assets has 1 leading space
    column_mapping = {
        '  2020 Cashflow ($) ': 'Cashflow_2020',  # 3 leading spaces
        ' Dec 31/20 Assets ': 'Assets_Dec_2020'   # 1 leading space
    }
    # Only rename columns that exist
    existing_mapping = {k: v for k, v in column_mapping.items() if k in df.columns}
    if existing_mapping:
        df.rename(columns=existing_mapping, inplace=True)
        log_message(f"   Renamed columns: {existing_mapping}")
    
    # Clean column names (remove leading/trailing spaces)
    df.columns = df.columns.str.strip()
    log_message(f"   Cleaned column names")
    
    # Clean numeric columns (remove commas, handle " - " as 0)
    numeric_columns = ['Cashflow_2020', 'Assets_Dec_2020']
    
    for col in numeric_columns:
        if col in df.columns:
            # Replace " - " with 0
            df[col] = df[col].astype(str).str.replace(' - ', '0')
            # Remove commas and convert to numeric
            df[col] = df[col].str.replace(',', '').replace('nan', '0')
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            log_message(f"   Cleaned {col}: range ${df[col].min():,.2f} - ${df[col].max():,.2f}")
    
    # Convert member counts to integer
    member_columns = ['Dec 31/20 Members', 'Unique lives @ Dec 31/20']
    for col in member_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
            log_message(f"   Converted {col} to integer")
    
    # Validate data
    if 'Assets_Dec_2020' not in df.columns:
        log_message(f"   [WARNING] Assets_Dec_2020 column not found after renaming")
        log_message(f"   Available columns: {list(df.columns)}")
    else:
        assert df['Assets_Dec_2020'].notna().all(), "Assets_Dec_2020 contains null values"
    
    # Save cleaned data
    df.to_csv(output_file, index=False)
    log_message(f"   [OK] Saved cleaned file: {output_file.name}")
    log_message(f"   Final rows: {len(df)}")
    log_message(f"   Unique policies: {df['POLICY'].nunique()}")
    log_message(f"   Unique offices: {df['OFFICE'].nunique()}")
    
    return df


def clean_income_members_file():
    """Clean Income plan members.csv"""
    log_message("\n4. Cleaning: Income plan members.csv")
    log_message("-" * 60)
    
    input_file = DATA_DIR / "Income plan members.csv"
    output_file = OUTPUT_DIR / "Income_plan_members_cleaned.csv"
    
    # Read data
    df = pd.read_csv(input_file)
    original_rows = len(df)
    log_message(f"   Original rows: {original_rows}")
    
    # Parse FIRST_PAYMENT_DT (DD-MM-YYYY format)
    if 'FIRST_PAYMENT_DT' in df.columns:
        df['FIRST_PAYMENT_DT'] = pd.to_datetime(
            df['FIRST_PAYMENT_DT'], 
            format='%d-%m-%Y', 
            errors='coerce'
        )
        log_message(f"   Parsed FIRST_PAYMENT_DT to datetime")
        log_message(f"   Date range: {df['FIRST_PAYMENT_DT'].min()} to {df['FIRST_PAYMENT_DT'].max()}")
        log_message(f"   Null dates: {df['FIRST_PAYMENT_DT'].isna().sum()}")
    
    # Ensure AGE is integer
    if 'AGE' in df.columns:
        df['AGE'] = pd.to_numeric(df['AGE'], errors='coerce').astype('Int64')
        log_message(f"   Converted AGE to integer")
        log_message(f"   Age range: {df['AGE'].min()} - {df['AGE'].max()}")
        log_message(f"   Average age: {df['AGE'].mean():.1f}")
    
    # Create age band column for easier analysis
    def assign_age_band(age):
        if pd.isna(age):
            return 'Unknown'
        elif age < 20:
            return '<20'
        elif age < 30:
            return '20-30'
        elif age < 40:
            return '30-40'
        elif age < 50:
            return '40-50'
        elif age < 65:
            return '50-65'
        else:
            return '65+'
    
    df['AGE_BAND'] = df['AGE'].apply(assign_age_band)
    log_message(f"   Created AGE_BAND column")
    log_message(f"   Age band distribution: {df['AGE_BAND'].value_counts().to_dict()}")
    
    # Validate data
    assert df['AGE'].notna().sum() > 0, "AGE column is empty"
    
    # Save cleaned data
    df.to_csv(output_file, index=False)
    log_message(f"   [OK] Saved cleaned file: {output_file.name}")
    log_message(f"   Final rows: {len(df)}")
    log_message(f"   Unique provinces: {df['PROV'].nunique()}")
    log_message(f"   Unique plans: {df['PLAN'].nunique()}")
    
    return df


def save_cleaning_report():
    """Save cleaning report to file"""
    report_file = OUTPUT_DIR / "data_cleaning_report.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(cleaning_report))
    log_message(f"\n[OK] Cleaning report saved: {report_file.name}")


def main():
    """Main execution function"""
    log_message("Starting data cleaning process...")
    log_message(f"Input directory: {DATA_DIR}")
    log_message(f"Output directory: {OUTPUT_DIR}")
    
    try:
        # Clean each file
        df_aum = clean_aum_file()
        df_transfers = clean_fund_transfers_file()
        df_grs = clean_grs_file()
        df_income = clean_income_members_file()
        
        # Summary
        log_message("\n" + "=" * 60)
        log_message("CLEANING SUMMARY")
        log_message("=" * 60)
        log_message(f"[OK] AUM file: {len(df_aum)} rows")
        log_message(f"[OK] Fund transfers file: {len(df_transfers)} rows")
        log_message(f"[OK] GRS file: {len(df_grs)} rows")
        log_message(f"[OK] Income members file: {len(df_income)} rows")
        log_message("\nAll files cleaned successfully!")
        log_message(f"Cleaned files saved to: {OUTPUT_DIR}")
        
        # Save report
        save_cleaning_report()
        
    except FileNotFoundError as e:
        log_message(f"\n[ERROR] File not found - {e}")
        log_message("Please ensure all input files exist in the data/ directory")
        raise
    except Exception as e:
        log_message(f"\n[ERROR] {type(e).__name__} - {e}")
        raise


if __name__ == "__main__":
    main()
