"""
Part A - A1.1: Find the annual asset balance for each Product
This script loads CSV files, creates cleaned views, and executes A1.1 query.
Results are printed to terminal and exported to CSV.
"""

import duckdb
import os

# Connect
conn = duckdb.connect()

print("=" * 60)
print("Part A - A1.1: Annual Asset Balance by Product")
print("=" * 60)

print("\n[Step 1] Loading CSV files...")

# Load CSV files using read_csv_auto
# We will handle date parsing explicitly in the cleaned views
conn.execute("CREATE VIEW Fact_Contribution AS SELECT * FROM read_csv_auto('data/Fact_Contribution.csv')")
conn.execute("CREATE VIEW Fact_AssetSnapshot AS SELECT * FROM read_csv_auto('data/Fact_AssetSnapshot.csv')")
conn.execute("CREATE VIEW Fact_Plan_DTL AS SELECT * FROM read_csv_auto('data/Fact_Plan_DTL.csv')")
conn.execute("CREATE VIEW Dim_Member AS SELECT * FROM read_csv_auto('data/Dim_Member.csv')")

print("✓ All CSV files loaded")

print("\n[Step 2] Creating data cleaning views...")

# Create cleaned views (from sql_solutions.sql)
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

conn.execute("""
CREATE OR REPLACE VIEW vw_Dim_Member_Cleaned AS
SELECT 
    Participant_ID,
    CAST('1899-12-30' AS DATE) + CAST(Birth_Dt AS INTEGER) AS birth_date,
    Birth_Dt AS birth_dt_serial
FROM Dim_Member
WHERE Birth_Dt IS NOT NULL;
""")

print("✓ Data cleaning views created")

print("\n[Step 3] Executing A1.1 query: Annual Asset Balance by Product...")

# A1.1 Query - Get all results (no LIMIT)
result_a11 = conn.execute("""
SELECT 
    fund_code AS Product,
    balance_year AS Year,
    SUM(FUND_BALANCE) AS Annual_Asset_Balance
FROM vw_AssetSnapshot_LatestPerYear
WHERE balance_year IS NOT NULL
GROUP BY fund_code, balance_year
ORDER BY fund_code, balance_year;
""").fetchall()

# Get column names
column_names = conn.execute("""
SELECT 
    fund_code AS Product,
    balance_year AS Year,
    SUM(FUND_BALANCE) AS Annual_Asset_Balance
FROM vw_AssetSnapshot_LatestPerYear
WHERE balance_year IS NOT NULL
GROUP BY fund_code, balance_year
ORDER BY fund_code, balance_year
LIMIT 0;
""").description

# Print results to terminal
print(f"\n{'=' * 60}")
print(f"Results: {len(result_a11)} rows")
print(f"{'=' * 60}")
print(f"{'Product':<15} {'Year':<8} {'Annual_Asset_Balance':>20}")
print("-" * 60)

for row in result_a11:
    product, year, balance = row
    print(f"{str(product):<15} {str(year):<8} {float(balance):>20,.2f}")

print(f"\n{'=' * 60}")
print(f"Total: {len(result_a11)} product-year combinations")
print(f"{'=' * 60}")

# Create outputs directory if it doesn't exist
output_dir = "partA/outputs"
os.makedirs(output_dir, exist_ok=True)

# Export to CSV
csv_path = os.path.join(output_dir, "A1_1_Annual_Asset_Balance_by_Product.csv")
conn.execute(f"""
COPY (
    SELECT 
        fund_code AS Product,
        balance_year AS Year,
        SUM(FUND_BALANCE) AS Annual_Asset_Balance
    FROM vw_AssetSnapshot_LatestPerYear
    WHERE balance_year IS NOT NULL
    GROUP BY fund_code, balance_year
    ORDER BY fund_code, balance_year
) TO '{csv_path}' (HEADER, DELIMITER ',');
""")

print(f"\n[Step 4] Results exported to CSV:")
print(f"  {csv_path}")
print(f"\n{'=' * 60}")
print("A1.1 query completed successfully!")
print(f"{'=' * 60}")
