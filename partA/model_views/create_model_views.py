"""
Data Model Views Creation and Export Module

This module creates all data cleaning and transformation views and exports them to CSV files.
Views standardize dates, normalize fund codes, convert birth dates, and prepare data for analysis.

Views created and exported:
- vw_Fact_Contribution_Cleaned -> fact_contribution_cleaned.csv
- vw_Fact_AssetSnapshot_Cleaned -> fact_assetsnapshot_cleaned.csv
- vw_AssetSnapshot_LatestPerYear -> assetsnapshot_latestperyear.csv
- vw_Dim_Member_Cleaned -> dim_member_cleaned.csv

Usage:
    # Direct execution: python create_model_views.py
    # This will create views and export to CSV files in the same directory
    
    # Or import as module:
    from create_model_views import create_all_views
    conn = duckdb.connect()
    # Load CSV files first...
    create_all_views(conn)
"""

import duckdb
import os


def create_all_views(conn):
    """
    Create all data model views required for Part A analysis.
    
    This function creates the following views:
    1. vw_Fact_Contribution_Cleaned - Cleaned contribution data
    2. vw_Fact_AssetSnapshot_Cleaned - Cleaned asset snapshot data
    3. vw_AssetSnapshot_LatestPerYear - Latest snapshot per year
    4. vw_Dim_Member_Cleaned - Cleaned member dimension
    
    Args:
        conn: DuckDB connection object
        
    Note:
        CSV files must be loaded as views first (Fact_Contribution, Fact_AssetSnapshot,
        Fact_Plan_DTL, Dim_Member) before calling this function.
    """
    
    # View 1: Cleaned Contribution Data
    # Standardizes date formats (M/DD/YYYY and MM-DD-YYYY) and normalizes fund codes
    conn.execute("""
    CREATE OR REPLACE VIEW vw_Fact_Contribution_Cleaned AS
    SELECT 
        Unique_ID,
        UPPER(fund_short) AS fund_code,
        CASE 
            WHEN contrib_eff_date LIKE '%/%' THEN 
                TRY_CAST(strptime(contrib_eff_date, '%m/%d/%Y') AS DATE)
            WHEN contrib_eff_date LIKE '%-%' THEN 
                TRY_CAST(strptime(REPLACE(contrib_eff_date, '-', '/'), '%m/%d/%Y') AS DATE)
            ELSE NULL
        END AS contrib_date,
        contribution_amount,
        EXTRACT(YEAR FROM 
            CASE 
                WHEN contrib_eff_date LIKE '%/%' THEN 
                    TRY_CAST(strptime(contrib_eff_date, '%m/%d/%Y') AS DATE)
                WHEN contrib_eff_date LIKE '%-%' THEN 
                    TRY_CAST(strptime(REPLACE(contrib_eff_date, '-', '/'), '%m/%d/%Y') AS DATE)
                ELSE NULL
            END
        ) AS contrib_year
    FROM Fact_Contribution
    WHERE contribution_amount IS NOT NULL;
    """)
    
    # View 2: Cleaned Asset Snapshot Data
    # Standardizes date formats and normalizes fund codes
    conn.execute("""
    CREATE OR REPLACE VIEW vw_Fact_AssetSnapshot_Cleaned AS
    SELECT 
        Unique_ID,
        UPPER(FUND_SHORT) AS fund_code,
        CASE 
            WHEN BALANCE_PROCESS_DATE LIKE '%/%' THEN 
                TRY_CAST(strptime(BALANCE_PROCESS_DATE, '%m/%d/%Y') AS DATE)
            WHEN BALANCE_PROCESS_DATE LIKE '%-%' THEN 
                TRY_CAST(strptime(REPLACE(BALANCE_PROCESS_DATE, '-', '/'), '%m/%d/%Y') AS DATE)
            ELSE NULL
        END AS balance_date,
        FUND_BALANCE,
        EXTRACT(YEAR FROM 
            CASE 
                WHEN BALANCE_PROCESS_DATE LIKE '%/%' THEN 
                    TRY_CAST(strptime(BALANCE_PROCESS_DATE, '%m/%d/%Y') AS DATE)
                WHEN BALANCE_PROCESS_DATE LIKE '%-%' THEN 
                    TRY_CAST(strptime(REPLACE(BALANCE_PROCESS_DATE, '-', '/'), '%m/%d/%Y') AS DATE)
                ELSE NULL
            END
        ) AS balance_year
    FROM Fact_AssetSnapshot
    WHERE FUND_BALANCE IS NOT NULL;
    """)
    
    # View 3: Latest Asset Snapshot per Year
    # Uses window function to get the most recent snapshot for each Unique_ID + fund + year combination
    conn.execute("""
    CREATE OR REPLACE VIEW vw_AssetSnapshot_LatestPerYear AS
    WITH RankedSnapshots AS (
        SELECT 
            Unique_ID,
            fund_code,
            balance_date,
            balance_year,
            FUND_BALANCE,
            ROW_NUMBER() OVER (
                PARTITION BY Unique_ID, fund_code, balance_year
                ORDER BY balance_date DESC
            ) AS rn
        FROM vw_Fact_AssetSnapshot_Cleaned
        WHERE balance_date IS NOT NULL
    )
    SELECT 
        Unique_ID,
        fund_code,
        balance_date,
        balance_year,
        FUND_BALANCE
    FROM RankedSnapshots
    WHERE rn = 1;
    """)
    
    # View 4: Cleaned Member Dimension
    # Converts Excel serial date (Birth_Dt) to standard DATE format
    # Excel serial dates start from 1899-12-30
    conn.execute("""
    CREATE OR REPLACE VIEW vw_Dim_Member_Cleaned AS
    SELECT 
        Participant_ID,
        CAST('1899-12-30' AS DATE) + CAST(Birth_Dt AS INTEGER) AS birth_date,
        Birth_Dt AS birth_dt_serial
    FROM Dim_Member
    WHERE Birth_Dt IS NOT NULL;
    """)


def create_base_views(conn):
    """
    Create only the base cleaned views (without derived views).
    
    This creates:
    - vw_Fact_Contribution_Cleaned
    - vw_Fact_AssetSnapshot_Cleaned
    - vw_Dim_Member_Cleaned
    
    Does NOT create vw_AssetSnapshot_LatestPerYear (which depends on vw_Fact_AssetSnapshot_Cleaned).
    
    Args:
        conn: DuckDB connection object
    """
    # View 1: Cleaned Contribution Data
    conn.execute("""
    CREATE OR REPLACE VIEW vw_Fact_Contribution_Cleaned AS
    SELECT 
        Unique_ID,
        UPPER(fund_short) AS fund_code,
        CASE 
            WHEN contrib_eff_date LIKE '%/%' THEN 
                TRY_CAST(strptime(contrib_eff_date, '%m/%d/%Y') AS DATE)
            WHEN contrib_eff_date LIKE '%-%' THEN 
                TRY_CAST(strptime(REPLACE(contrib_eff_date, '-', '/'), '%m/%d/%Y') AS DATE)
            ELSE NULL
        END AS contrib_date,
        contribution_amount,
        EXTRACT(YEAR FROM 
            CASE 
                WHEN contrib_eff_date LIKE '%/%' THEN 
                    TRY_CAST(strptime(contrib_eff_date, '%m/%d/%Y') AS DATE)
                WHEN contrib_eff_date LIKE '%-%' THEN 
                    TRY_CAST(strptime(REPLACE(contrib_eff_date, '-', '/'), '%m/%d/%Y') AS DATE)
                ELSE NULL
            END
        ) AS contrib_year
    FROM Fact_Contribution
    WHERE contribution_amount IS NOT NULL;
    """)
    
    # View 2: Cleaned Asset Snapshot Data
    conn.execute("""
    CREATE OR REPLACE VIEW vw_Fact_AssetSnapshot_Cleaned AS
    SELECT 
        Unique_ID,
        UPPER(FUND_SHORT) AS fund_code,
        CASE 
            WHEN BALANCE_PROCESS_DATE LIKE '%/%' THEN 
                TRY_CAST(strptime(BALANCE_PROCESS_DATE, '%m/%d/%Y') AS DATE)
            WHEN BALANCE_PROCESS_DATE LIKE '%-%' THEN 
                TRY_CAST(strptime(REPLACE(BALANCE_PROCESS_DATE, '-', '/'), '%m/%d/%Y') AS DATE)
            ELSE NULL
        END AS balance_date,
        FUND_BALANCE,
        EXTRACT(YEAR FROM 
            CASE 
                WHEN BALANCE_PROCESS_DATE LIKE '%/%' THEN 
                    TRY_CAST(strptime(BALANCE_PROCESS_DATE, '%m/%d/%Y') AS DATE)
                WHEN BALANCE_PROCESS_DATE LIKE '%-%' THEN 
                    TRY_CAST(strptime(REPLACE(BALANCE_PROCESS_DATE, '-', '/'), '%m/%d/%Y') AS DATE)
                ELSE NULL
            END
        ) AS balance_year
    FROM Fact_AssetSnapshot
    WHERE FUND_BALANCE IS NOT NULL;
    """)
    
    # View 3: Cleaned Member Dimension
    conn.execute("""
    CREATE OR REPLACE VIEW vw_Dim_Member_Cleaned AS
    SELECT 
        Participant_ID,
        CAST('1899-12-30' AS DATE) + CAST(Birth_Dt AS INTEGER) AS birth_date,
        Birth_Dt AS birth_dt_serial
    FROM Dim_Member
    WHERE Birth_Dt IS NOT NULL;
    """)


def create_derived_views(conn):
    """
    Create only the derived views (that depend on base views).
    
    This creates:
    - vw_AssetSnapshot_LatestPerYear (depends on vw_Fact_AssetSnapshot_Cleaned)
    
    Args:
        conn: DuckDB connection object
        
    Note:
        Base views must be created first using create_base_views() or create_all_views().
    """
    # View: Latest Asset Snapshot per Year
    conn.execute("""
    CREATE OR REPLACE VIEW vw_AssetSnapshot_LatestPerYear AS
    WITH RankedSnapshots AS (
        SELECT 
            Unique_ID,
            fund_code,
            balance_date,
            balance_year,
            FUND_BALANCE,
            ROW_NUMBER() OVER (
                PARTITION BY Unique_ID, fund_code, balance_year
                ORDER BY balance_date DESC
            ) AS rn
        FROM vw_Fact_AssetSnapshot_Cleaned
        WHERE balance_date IS NOT NULL
    )
    SELECT 
        Unique_ID,
        fund_code,
        balance_date,
        balance_year,
        FUND_BALANCE
    FROM RankedSnapshots
    WHERE rn = 1;
    """)


def export_views_to_csv(conn, output_dir=None):
    """
    Export all data model views to CSV files.
    
    Args:
        conn: DuckDB connection object
        output_dir: Directory to save CSV files (default: current script directory)
    """
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    
    views_to_export = [
        'vw_Fact_Contribution_Cleaned',
        'vw_Fact_AssetSnapshot_Cleaned',
        'vw_AssetSnapshot_LatestPerYear',
        'vw_Dim_Member_Cleaned'
    ]
    
    print(f"\n[Step 3] Exporting views to CSV files in: {output_dir}")
    print("-" * 60)
    
    exported_count = 0
    for view_name in views_to_export:
        try:
            # Get row count first
            count_result = conn.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()
            row_count = count_result[0]
            
            # Create CSV filename (remove 'vw_' prefix and convert to lowercase with underscores)
            csv_filename = view_name.replace('vw_', '').lower() + '.csv'
            csv_path = os.path.join(output_dir, csv_filename)
            
            # Export to CSV
            conn.execute(f"""
                COPY (SELECT * FROM {view_name}) 
                TO '{csv_path}' (HEADER, DELIMITER ',');
            """)
            
            print(f"  [OK] {view_name}")
            print(f"    -> {csv_filename} ({row_count:,} rows)")
            exported_count += 1
            
        except Exception as e:
            print(f"  [ERROR] {view_name}: Error - {e}")
    
    print("-" * 60)
    print(f"\n[Step 4] Export Summary")
    print(f"  Successfully exported: {exported_count}/{len(views_to_export)} views")
    print(f"  Output directory: {output_dir}")


if __name__ == "__main__":
    """
    Main execution: Load CSV files, create views, and export to CSV.
    Run this script directly: python create_model_views.py
    """
    print("=" * 60)
    print("Data Model Views Creation and Export")
    print("=" * 60)
    
    # Connect to DuckDB
    conn = duckdb.connect()
    
    # Step 1: Load CSV files
    print("\n[Step 1] Loading CSV files...")
    conn.execute("CREATE VIEW Fact_Contribution AS SELECT * FROM read_csv_auto('data/Fact_Contribution.csv')")
    conn.execute("CREATE VIEW Fact_AssetSnapshot AS SELECT * FROM read_csv_auto('data/Fact_AssetSnapshot.csv')")
    conn.execute("CREATE VIEW Fact_Plan_DTL AS SELECT * FROM read_csv_auto('data/Fact_Plan_DTL.csv')")
    conn.execute("CREATE VIEW Dim_Member AS SELECT * FROM read_csv_auto('data/Dim_Member.csv')")
    print("[OK] CSV files loaded")
    
    # Step 2: Create all views
    print("\n[Step 2] Creating data model views...")
    create_all_views(conn)
    print("[OK] All views created successfully")
    
    # Step 3: Export views to CSV
    export_views_to_csv(conn)
    
    print("\n" + "=" * 60)
    print("Process completed successfully!")
    print("=" * 60)
