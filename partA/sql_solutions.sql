-- ============================================================================
-- Part A: SQL Modeling Solutions
-- Database: DuckDB
-- ============================================================================
-- This file contains all SQL queries to answer Part A requirements
-- 
-- Prerequisites:
-- 1. Load CSV files into DuckDB (see duckdb_setup_guide.md)
-- 2. Run data cleaning steps first (see data_cleaning_queries.sql)
-- ============================================================================

-- ============================================================================
-- DATA CLEANING & PREPARATION
-- ============================================================================

-- Step 1: Create cleaned views with standardized dates and fund codes
-- Note: Using strptime() and TRY_CAST() to handle mixed date formats (M/DD/YYYY and MM-DD-YYYY)
CREATE OR REPLACE VIEW vw_Fact_Contribution_Cleaned AS
SELECT 
    Unique_ID,
    UPPER(fund_short) AS fund_code,  -- Normalize to uppercase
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
WHERE contribution_amount IS NOT NULL;  -- Exclude NULL amounts

CREATE OR REPLACE VIEW vw_Fact_AssetSnapshot_Cleaned AS
SELECT 
    Unique_ID,
    UPPER(FUND_SHORT) AS fund_code,  -- Normalize to uppercase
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
WHERE FUND_BALANCE IS NOT NULL;  -- Exclude NULL balances

-- Step 2: Create view with latest snapshot per year (for annual aggregation)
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

-- Step 3: Create member dimension with converted birth dates
CREATE OR REPLACE VIEW vw_Dim_Member_Cleaned AS
SELECT 
    Participant_ID,
    CAST('1899-12-30' AS DATE) + CAST(Birth_Dt AS INTEGER) AS birth_date,
    Birth_Dt AS birth_dt_serial  -- Keep original for reference
FROM Dim_Member
WHERE Birth_Dt IS NOT NULL;

-- ============================================================================
-- A1.1: Find the annual asset balance for each Product
-- ============================================================================
-- Requirement: Calculate total asset balance by product (fund_code) for each year
-- Approach: Use latest snapshot per year, then aggregate by fund_code and year

SELECT 
    fund_code AS Product,
    balance_year AS Year,
    SUM(FUND_BALANCE) AS Annual_Asset_Balance
FROM vw_AssetSnapshot_LatestPerYear
WHERE balance_year IS NOT NULL
GROUP BY fund_code, balance_year
ORDER BY fund_code, balance_year;

-- Alternative: If you want to see all products with years (including zeros)
-- This shows the complete matrix of products and years
WITH AllProducts AS (
    SELECT DISTINCT fund_code FROM vw_AssetSnapshot_LatestPerYear
),
AllYears AS (
    SELECT DISTINCT balance_year AS year_val 
    FROM vw_AssetSnapshot_LatestPerYear 
    WHERE balance_year IS NOT NULL
),
ProductYearMatrix AS (
    SELECT p.fund_code, y.year_val
    FROM AllProducts p
    CROSS JOIN AllYears y
)
SELECT 
    pym.fund_code AS Product,
    pym.year_val AS Year,
    COALESCE(SUM(s.FUND_BALANCE), 0) AS Annual_Asset_Balance
FROM ProductYearMatrix pym
LEFT JOIN vw_AssetSnapshot_LatestPerYear s 
    ON pym.fund_code = s.fund_code 
    AND pym.year_val = s.balance_year
GROUP BY pym.fund_code, pym.year_val
ORDER BY pym.fund_code, pym.year_val;

-- ============================================================================
-- A1.2: Calculate assets and contributions by age band for each year
-- ============================================================================
-- Requirement: 
--   - Assets: Total asset balance by age band and year
--   - Contributions: Total contribution amount by age band and year
-- Age bands: <30, 30-39, 40-49, 50-59, 60-64, 65+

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

-- ============================================================================
-- A1.3: Which client holds the most assets in the "BGI60" fund
-- ============================================================================
-- Requirement: Find the client (client_contract_id) with highest total assets in BGI60 fund
-- Approach: Filter for BGI60, get latest balance per Unique_ID, join to get client, aggregate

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

-- Alternative: Show top 10 clients for context
WITH BGI60LatestBalances AS (
    SELECT 
        Unique_ID,
        FUND_BALANCE
    FROM vw_AssetSnapshot_LatestPerYear
    WHERE fund_code = 'BGI60'
)
SELECT 
    p.client_contract_id AS Client_ID,
    SUM(b.FUND_BALANCE) AS Total_BGI60_Assets,
    COUNT(DISTINCT b.Unique_ID) AS Number_of_Accounts
FROM BGI60LatestBalances b
JOIN Fact_Plan_DTL p ON b.Unique_ID = p.Unique_ID
GROUP BY p.client_contract_id
ORDER BY Total_BGI60_Assets DESC
LIMIT 10;

-- ============================================================================
-- A2: Data Quality Check - Identify members linked to multiple clients
-- ============================================================================
-- Requirement: Find participants (members) that are associated with more than one client
-- Business Rule: A member should only show up in 1 client record

-- Main query: Identify members with multiple clients
SELECT 
    participant_id AS Participant_ID,
    COUNT(DISTINCT client_contract_id) AS Client_Count,
    LIST(DISTINCT client_contract_id) AS Associated_Clients
FROM Fact_Plan_DTL
GROUP BY participant_id
HAVING COUNT(DISTINCT client_contract_id) > 1
ORDER BY Client_Count DESC, participant_id;

-- Detailed view: Show all records for members with multiple clients
WITH MembersWithMultipleClients AS (
    SELECT participant_id
    FROM Fact_Plan_DTL
    GROUP BY participant_id
    HAVING COUNT(DISTINCT client_contract_id) > 1
)
SELECT 
    p.participant_id AS Participant_ID,
    p.client_contract_id AS Client_ID,
    p.Unique_ID,
    p.PLAN_SHORT,
    m.birth_date
FROM Fact_Plan_DTL p
JOIN MembersWithMultipleClients mwc ON p.participant_id = mwc.participant_id
LEFT JOIN vw_Dim_Member_Cleaned m ON p.participant_id = m.Participant_ID
ORDER BY p.participant_id, p.client_contract_id;

-- Summary statistics
SELECT 
    COUNT(DISTINCT participant_id) AS Total_Members,
    COUNT(DISTINCT CASE 
        WHEN client_count > 1 THEN participant_id 
    END) AS Members_With_Multiple_Clients,
    ROUND(
        100.0 * COUNT(DISTINCT CASE 
            WHEN client_count > 1 THEN participant_id 
        END) / COUNT(DISTINCT participant_id), 
        2
    ) AS Percentage_With_Issue
FROM (
    SELECT 
        participant_id,
        COUNT(DISTINCT client_contract_id) AS client_count
    FROM Fact_Plan_DTL
    GROUP BY participant_id
) member_stats;
