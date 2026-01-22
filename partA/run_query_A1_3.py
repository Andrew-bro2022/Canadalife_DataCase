"""
Part A - A1.3: Which client holds the most assets in the "BGI60" fund
This script loads CSV files, creates cleaned views, and executes A1.3 query.
Results are printed to terminal and exported to CSV.
"""

import duckdb
import os

# Connect
conn = duckdb.connect()

print("=" * 60)
print("Part A - A1.3: Top Client for BGI60 Fund")
print("=" * 60)

print("\n[Step 1] Loading CSV files...")

# Load CSV files using read_csv_auto
# We will handle date parsing explicitly in the cleaned views
conn.execute("CREATE VIEW Fact_Contribution AS SELECT * FROM read_csv_auto('data/Fact_Contribution.csv')")
conn.execute("CREATE VIEW Fact_AssetSnapshot AS SELECT * FROM read_csv_auto('data/Fact_AssetSnapshot.csv')")
conn.execute("CREATE VIEW Fact_Plan_DTL AS SELECT * FROM read_csv_auto('data/Fact_Plan_DTL.csv')")
conn.execute("CREATE VIEW Dim_Member AS SELECT * FROM read_csv_auto('data/Dim_Member.csv')")

print("[OK] All CSV files loaded")

print("\n[Step 2] Creating data cleaning views...")

# Create cleaned views (from sql_solutions.sql)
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

print("[OK] Data cleaning views created")

print("\n[Step 3] Executing A1.3 query: Top Client for BGI60 Fund...")

# A1.3 Query - Find the client with most assets in BGI60 fund
result_a13 = conn.execute("""
WITH BGI60LatestBalances AS (
    SELECT 
        Unique_ID,
        FUND_BALANCE
    FROM vw_AssetSnapshot_LatestPerYear
    WHERE fund_code = 'BGI60'
)
SELECT 
    p.client_contract_id AS Client_ID,
    SUM(b.FUND_BALANCE) AS Total_BGI60_Assets
FROM BGI60LatestBalances b
JOIN Fact_Plan_DTL p ON b.Unique_ID = p.Unique_ID
GROUP BY p.client_contract_id
ORDER BY Total_BGI60_Assets DESC
LIMIT 1;
""").fetchall()

# Print results to terminal
print(f"\n{'=' * 60}")
print(f"Results: {len(result_a13)} row(s)")
print(f"{'=' * 60}")
print(f"{'Client_ID':<15} {'Total_BGI60_Assets':>25}")
print("-" * 60)

if len(result_a13) > 0:
    for row in result_a13:
        client_id, total_assets = row
        print(f"{str(client_id):<15} {float(total_assets):>25,.2f}")
    
    print(f"\n{'=' * 60}")
    print(f"Top Client: Client ID {result_a13[0][0]} holds ${float(result_a13[0][1]):,.2f} in BGI60 fund")
else:
    print("No results found. Please check if BGI60 fund exists in the data.")
    print(f"{'=' * 60}")

# Create outputs directory if it doesn't exist
output_dir = "partA/outputs"
os.makedirs(output_dir, exist_ok=True)

# Export to CSV
csv_path = os.path.join(output_dir, "A1_3_Top_Client_BGI60.csv")
conn.execute(f"""
COPY (
    WITH BGI60LatestBalances AS (
        SELECT 
            Unique_ID,
            FUND_BALANCE
        FROM vw_AssetSnapshot_LatestPerYear
        WHERE fund_code = 'BGI60'
    )
    SELECT 
        p.client_contract_id AS Client_ID,
        SUM(b.FUND_BALANCE) AS Total_BGI60_Assets
    FROM BGI60LatestBalances b
    JOIN Fact_Plan_DTL p ON b.Unique_ID = p.Unique_ID
    GROUP BY p.client_contract_id
    ORDER BY Total_BGI60_Assets DESC
    LIMIT 1
) TO '{csv_path}' (HEADER, DELIMITER ',');
""")

print(f"\n[Step 4] Results exported to CSV:")
print(f"  {csv_path}")
print(f"\n{'=' * 60}")
print("A1.3 query completed successfully!")
print(f"{'=' * 60}")
