"""
Part A - A1.2: Calculate assets and contributions by age band for each year
This script loads CSV files, creates cleaned views, and executes A1.2 query.
Results are printed to terminal and exported to CSV.
"""

import duckdb
import os

# Connect
conn = duckdb.connect()

print("=" * 60)
print("Part A - A1.2: Assets and Contributions by Age Band")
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

print("[OK] Data cleaning views created")

print("\n[Step 3] Executing A1.2 query: Assets and Contributions by Age Band...")

# A1.2 Query - Calculate assets and contributions by age band for each year
result_a12 = conn.execute("""
-- Step 1: Calculate age and age band for assets
WITH AssetWithAge AS (
    SELECT 
        s.Unique_ID,
        s.fund_code,
        s.balance_date,
        s.balance_year,
        s.FUND_BALANCE,
        p.participant_id,
        s.balance_year - 
        EXTRACT(YEAR FROM m.birth_date) AS age,
        CASE 
            WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) < 30 THEN '<30'
            WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 30 AND 39 THEN '30-39'
            WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 40 AND 49 THEN '40-49'
            WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 50 AND 59 THEN '50-59'
            WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 60 AND 64 THEN '60-64'
            ELSE '65+'
        END AS age_band
    FROM vw_AssetSnapshot_LatestPerYear s
    JOIN Fact_Plan_DTL p ON s.Unique_ID = p.Unique_ID
    JOIN vw_Dim_Member_Cleaned m ON p.participant_id = m.Participant_ID
    WHERE s.balance_year IS NOT NULL
),
-- Step 2: Aggregate assets by age band and year
AssetsByAgeBand AS (
    SELECT 
        balance_year AS Year,
        age_band AS Age_Band,
        SUM(FUND_BALANCE) AS Total_Assets
    FROM AssetWithAge
    WHERE age_band IS NOT NULL
    GROUP BY balance_year, age_band
),
-- Step 3: Calculate age and age band for contributions
ContributionWithAge AS (
    SELECT 
        c.Unique_ID,
        c.contrib_date,
        c.contrib_year,
        c.contribution_amount,
        p.participant_id,
        c.contrib_year - 
        EXTRACT(YEAR FROM m.birth_date) AS age,
        CASE 
            WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) < 30 THEN '<30'
            WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 30 AND 39 THEN '30-39'
            WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 40 AND 49 THEN '40-49'
            WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 50 AND 59 THEN '50-59'
            WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 60 AND 64 THEN '60-64'
            ELSE '65+'
        END AS age_band
    FROM vw_Fact_Contribution_Cleaned c
    JOIN Fact_Plan_DTL p ON c.Unique_ID = p.Unique_ID
    JOIN vw_Dim_Member_Cleaned m ON p.participant_id = m.Participant_ID
    WHERE c.contrib_year IS NOT NULL
),
-- Step 4: Aggregate contributions by age band and year
ContributionsByAgeBand AS (
    SELECT 
        contrib_year AS Year,
        age_band AS Age_Band,
        SUM(contribution_amount) AS Total_Contributions
    FROM ContributionWithAge
    WHERE age_band IS NOT NULL
    GROUP BY contrib_year, age_band
)
-- Step 5: Combine assets and contributions
SELECT 
    COALESCE(a.Year, c.Year) AS Year,
    COALESCE(a.Age_Band, c.Age_Band) AS Age_Band,
    COALESCE(a.Total_Assets, 0) AS Total_Assets,
    COALESCE(c.Total_Contributions, 0) AS Total_Contributions
FROM AssetsByAgeBand a
FULL OUTER JOIN ContributionsByAgeBand c 
    ON a.Year = c.Year AND a.Age_Band = c.Age_Band
ORDER BY COALESCE(a.Year, c.Year), 
    CASE COALESCE(a.Age_Band, c.Age_Band)
        WHEN '<30' THEN 1
        WHEN '30-39' THEN 2
        WHEN '40-49' THEN 3
        WHEN '50-59' THEN 4
        WHEN '60-64' THEN 5
        WHEN '65+' THEN 6
    END;
""").fetchall()

# Print results to terminal
print(f"\n{'=' * 60}")
print(f"Results: {len(result_a12)} rows")
print(f"{'=' * 60}")
print(f"{'Year':<8} {'Age_Band':<10} {'Total_Assets':>18} {'Total_Contributions':>20}")
print("-" * 60)

for row in result_a12:
    year, age_band, total_assets, total_contributions = row
    assets_str = f"{float(total_assets):>18,.2f}" if total_assets else f"{0:>18,.2f}"
    contrib_str = f"{float(total_contributions):>20,.2f}" if total_contributions else f"{0:>20,.2f}"
    print(f"{str(year):<8} {str(age_band):<10} {assets_str} {contrib_str}")

print(f"\n{'=' * 60}")
print(f"Total: {len(result_a12)} age band-year combinations")
print(f"{'=' * 60}")

# Create outputs directory if it doesn't exist
output_dir = "partA/outputs"
os.makedirs(output_dir, exist_ok=True)

# Export to CSV
csv_path = os.path.join(output_dir, "A1_2_Assets_Contributions_by_Age_Band.csv")
conn.execute(f"""
COPY (
    WITH AssetWithAge AS (
        SELECT 
            s.Unique_ID,
            s.fund_code,
            s.balance_date,
            s.balance_year,
            s.FUND_BALANCE,
            p.participant_id,
            s.balance_year - 
            EXTRACT(YEAR FROM m.birth_date) AS age,
            CASE 
                WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) < 30 THEN '<30'
                WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 30 AND 39 THEN '30-39'
                WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 40 AND 49 THEN '40-49'
                WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 50 AND 59 THEN '50-59'
                WHEN s.balance_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 60 AND 64 THEN '60-64'
                ELSE '65+'
            END AS age_band
        FROM vw_AssetSnapshot_LatestPerYear s
        JOIN Fact_Plan_DTL p ON s.Unique_ID = p.Unique_ID
        JOIN vw_Dim_Member_Cleaned m ON p.participant_id = m.Participant_ID
        WHERE s.balance_year IS NOT NULL
    ),
    AssetsByAgeBand AS (
        SELECT 
            balance_year AS Year,
            age_band AS Age_Band,
            SUM(FUND_BALANCE) AS Total_Assets
        FROM AssetWithAge
        WHERE age_band IS NOT NULL
        GROUP BY balance_year, age_band
    ),
    ContributionWithAge AS (
        SELECT 
            c.Unique_ID,
            c.contrib_date,
            c.contrib_year,
            c.contribution_amount,
            p.participant_id,
            c.contrib_year - 
            EXTRACT(YEAR FROM m.birth_date) AS age,
            CASE 
                WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) < 30 THEN '<30'
                WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 30 AND 39 THEN '30-39'
                WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 40 AND 49 THEN '40-49'
                WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 50 AND 59 THEN '50-59'
                WHEN c.contrib_year - EXTRACT(YEAR FROM m.birth_date) BETWEEN 60 AND 64 THEN '60-64'
                ELSE '65+'
            END AS age_band
        FROM vw_Fact_Contribution_Cleaned c
        JOIN Fact_Plan_DTL p ON c.Unique_ID = p.Unique_ID
        JOIN vw_Dim_Member_Cleaned m ON p.participant_id = m.Participant_ID
        WHERE c.contrib_year IS NOT NULL
    ),
    ContributionsByAgeBand AS (
        SELECT 
            contrib_year AS Year,
            age_band AS Age_Band,
            SUM(contribution_amount) AS Total_Contributions
        FROM ContributionWithAge
        WHERE age_band IS NOT NULL
        GROUP BY contrib_year, age_band
    )
    SELECT 
        COALESCE(a.Year, c.Year) AS Year,
        COALESCE(a.Age_Band, c.Age_Band) AS Age_Band,
        COALESCE(a.Total_Assets, 0) AS Total_Assets,
        COALESCE(c.Total_Contributions, 0) AS Total_Contributions
    FROM AssetsByAgeBand a
    FULL OUTER JOIN ContributionsByAgeBand c 
        ON a.Year = c.Year AND a.Age_Band = c.Age_Band
    ORDER BY COALESCE(a.Year, c.Year), 
        CASE COALESCE(a.Age_Band, c.Age_Band)
            WHEN '<30' THEN 1
            WHEN '30-39' THEN 2
            WHEN '40-49' THEN 3
            WHEN '50-59' THEN 4
            WHEN '60-64' THEN 5
            WHEN '65+' THEN 6
        END
) TO '{csv_path}' (HEADER, DELIMITER ',');
""")

print(f"\n[Step 4] Results exported to CSV:")
print(f"  {csv_path}")
print(f"\n{'=' * 60}")
print("A1.2 query completed successfully!")
print(f"{'=' * 60}")
