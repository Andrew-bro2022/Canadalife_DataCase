# Part A: SQL Modeling - Complete Documentation

**Candidate**: Andy Yuchi Zheng  
**Date**: Jan 22nd, 2026  
**Database System**: DuckDB (via Python)  
**Assessment**: Canada Life Data Analyst Case Study

---

## Table of Contents

### Quick Reference
1. [Executive Summary](#executive-summary)
2. [Solution Overview](#solution-overview)
3. [Query Results Summary](#query-results-summary)
4. [Key Findings](#key-findings)

### Detailed Documentation
5. [Data Model Overview](#data-model-overview)
6. [Data Cleaning & Preparation](#data-cleaning--preparation)
7. [A1.1: Annual Asset Balance by Product](#a11-annual-asset-balance-by-product)
8. [A1.2: Assets and Contributions by Age Band](#a12-assets-and-contributions-by-age-band)
9. [A1.3: Top Client for BGI60 Fund](#a13-top-client-for-bgi60-fund)
10. [A2: Data Quality Check](#a2-data-quality-check)
11. [Assumptions & Data Handling](#assumptions--data-handling)
12. [Environment Setup & Execution](#environment-setup--execution)
13. [Appendix: Complete SQL Queries](#appendix-complete-sql-queries)

---

## Executive Summary

This document provides comprehensive SQL logic and methodology for answering Part A requirements. The solution includes:

- **Data Cleaning**: Standardization of dates, fund codes, and birth date conversion
- **A1.1**: Annual asset balance calculation by product (fund code) for each year
- **A1.2**: Assets and contributions aggregated by age band and year
- **A1.3**: Identification of client with highest assets in BGI60 fund
- **A2**: Data quality validation to identify members linked to multiple clients

All SQL queries are written in **DuckDB** syntax, optimized for CSV-based analysis. The solution handles data quality issues including mixed date formats, case sensitivity, and Excel serial date conversion.

---

## Solution Overview

### Solution Structure

| Component | Location | Description |
|-----------|----------|-------------|
| **SQL Logic** | `partA/sql_solutions.sql` | Complete SQL queries for all requirements |
| **Python Scripts** | `partA/run_query_A1_1.py`, `run_query_A1_2.py`, `run_query_A1_3.py`, `run_query_A2.py` | Executable scripts for each query |
| **Data Model Views** | `partA/model_views/` | Cleaned and transformed data views (CSV exports) |
| **Output Files** | `partA/outputs/` | CSV results for all queries |

### Quick Start

```bash
# Install dependencies
pip install duckdb pandas

# Run queries
python partA/run_query_A1_1.py  # Annual asset balance by product
python partA/run_query_A1_2.py  # Assets and contributions by age band
python partA/run_query_A1_3.py  # Top client for BGI60 fund
python partA/run_query_A2.py   # Data quality check
```

### Data Quality Issues Addressed

| Issue | Solution |
|-------|----------|
| Mixed date formats | Standardized with `strptime()` and `TRY_CAST()` |
| Fund code case sensitivity | Normalized to uppercase |
| Excel serial dates (Birth_Dt) | Converted to standard DATE format |
| Multiple snapshots per year | Used latest snapshot per year |

---

## Query Results Summary

### A1.1: Annual Asset Balance by Product
**Question**: Find the annual asset balance for each Product (fund code).

**Approach**: 
- Use latest snapshot per year per account per fund
- Group by `fund_code` and `balance_year`
- Sum `FUND_BALANCE` for each group

**Output**: `partA/outputs/A1_1_Annual_Asset_Balance_by_Product.csv`
- Columns: `Product`, `Year`, `Annual_Asset_Balance`
- One row per product-year combination

### A1.2: Assets and Contributions by Age Band
**Question**: Calculate assets and contributions by age band for each year.

**Approach**:
- Calculate age from birth date and analysis year
- Map to age bands: `<30`, `30-39`, `40-49`, `50-59`, `60-64`, `65+`
- Aggregate assets and contributions separately, then combine with `FULL OUTER JOIN`

**Output**: `partA/outputs/A1_2_Assets_Contributions_by_Age_Band.csv`
- Columns: `Year`, `Age_Band`, `Total_Assets`, `Total_Contributions`

### A1.3: Top Client for BGI60 Fund
**Question**: Which client holds the most assets in the "BGI60" fund?

**Approach**:
- Filter for BGI60 fund only
- Use latest balance per account
- Join with `Fact_Plan_DTL` to get `client_contract_id`
- Sum balances by client, order descending, select top 1

**Output**: `partA/outputs/A1_3_Top_Client_BGI60.csv`
- Columns: `Client_ID`, `Total_BGI60_Assets`
- Single row with the top client

### A2: Data Quality Check
**Question**: Identify members linked to multiple clients.

**Approach**:
- Group by `participant_id`
- Count distinct `client_contract_id` per participant
- Filter where count > 1

**Output**: `partA/outputs/A2_Members_Linked_to_Multiple_Clients.csv`
- Columns: `Participant_ID`, `Client_Count`, `Associated_Clients`
- One row per member with multiple clients (if any)

---

## Key Findings

### Data Quality Issues Found

- 13 members linked to multiple clients (2.28% of total members)
- All violations involve members associated with both client `70835` and `75357`

### Technical Decisions

- Date handling: `strptime()` with `TRY_CAST()` for mixed formats
- Age calculation: Year minus birth year (as of year-end)
- Annual balance: Latest snapshot per year (year-end position)
- Negative contributions: Kept (represents withdrawals/refunds)

---

## Data Model Overview

### Tables Structure

| Table | Rows (Approx.) | Purpose | Key Fields |
|-------|----------------|---------|------------|
| `Dim_Member` | 3,608 | Member dimension table | `Participant_ID`, `Birth_Dt` |
| `Fact_Plan_DTL` | 665 | Bridge/plan detail table | `Unique_ID`, `client_contract_id`, `participant_id`, `PLAN_SHORT` |
| `Fact_Contribution` | 34,287 | Contribution transactions | `Unique_ID`, `fund_short`, `contrib_eff_date`, `contribution_amount` |
| `Fact_AssetSnapshot` | 99,247 | Asset balance snapshots | `Unique_ID`, `FUND_SHORT`, `BALANCE_PROCESS_DATE`, `FUND_BALANCE` |

### Relationship Diagram

```
Fact_Contribution
    ↓ (Unique_ID)
Fact_Plan_DTL ← Fact_AssetSnapshot
    ↓ (participant_id → Participant_ID)
Dim_Member
```

**Key Relationships**:
- `Fact_Contribution.Unique_ID` = `Fact_Plan_DTL.Unique_ID`
- `Fact_AssetSnapshot.Unique_ID` = `Fact_Plan_DTL.Unique_ID`
- `Fact_Plan_DTL.participant_id` = `Dim_Member.Participant_ID`

---

## Data Cleaning & Preparation

### Data Quality Issues Identified

| Issue | Solution |
|-------|----------|
| Date Format Inconsistency | Standardized date parsing with `strptime()` |
| Fund Code Case Sensitivity | Normalized to uppercase |
| Excel Serial Date (Birth_Dt) | Converted to standard DATE format |
| Multiple Snapshots per Year | Used latest snapshot per year |
| Negative Contributions | Kept (normal business behavior) |
| Future Dates (2025) | Kept (may be valid data) |

### Issue 1: Date Format Inconsistency

**Problem**: Mixed date formats (`M/DD/YYYY` with `/` or `-`)

**Solution**: Standardized date parsing using `strptime()` and `TRY_CAST()`

```sql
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
```


---

### Issue 2: Fund Code Case Sensitivity

**Problem**: Mixed case (`fund_short` lowercase, `FUND_SHORT` uppercase)

**Solution**: Normalize all fund codes to uppercase using `UPPER()`

```sql
UPPER(fund_short) AS fund_code
UPPER(FUND_SHORT) AS fund_code
```


---

### Issue 3: Excel Serial Date Conversion

**Problem**: `Dim_Member.Birth_Dt` stored as Excel serial date (e.g., 22768)

**Solution**: Convert to standard DATE format using base date 1899-12-30

```sql
CREATE OR REPLACE VIEW vw_Dim_Member_Cleaned AS
SELECT 
    Participant_ID,
    CAST('1899-12-30' AS DATE) + CAST(Birth_Dt AS INTEGER) AS birth_date,
    Birth_Dt AS birth_dt_serial
FROM Dim_Member
WHERE Birth_Dt IS NOT NULL;
```


---

### Issue 4: Multiple Snapshots per Year

**Problem**: Same `Unique_ID` + fund can have multiple snapshots in the same year

**Solution**: Use `ROW_NUMBER()` window function to get latest snapshot per year

```sql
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
```


---


---

## A1.1: Annual Asset Balance by Product

### Business Question
Find the annual asset balance for each Product (fund code).

### Approach

1. Use latest snapshot per year (from prepared view)
2. Group by `fund_code` (product) and `balance_year`
3. Sum `FUND_BALANCE` for each group

### SQL Query

```sql
SELECT 
    fund_code AS Product,
    balance_year AS Year,
    SUM(FUND_BALANCE) AS Annual_Asset_Balance
FROM vw_AssetSnapshot_LatestPerYear
WHERE balance_year IS NOT NULL
GROUP BY fund_code, balance_year
ORDER BY fund_code, balance_year;
```

### Expected Output Format

| Product | Year | Annual_Asset_Balance |
|---------|------|---------------------|
| BGI60   | 2024 | 1,234,567.89        |
| BGI60   | 2025 | 1,456,789.01        |
| CNT35   | 2024 | 2,345,678.90        |

---

## A1.2: Assets and Contributions by Age Band

### Business Question
Calculate assets and contributions by age band for each year.

### Age Band Definition

| Age Band | Age Range |
|----------|-----------|
| <30      | Less than 30 |
| 30-39    | 30 to 39 |
| 40-49    | 40 to 49 |
| 50-59    | 50 to 59 |
| 60-64    | 60 to 64 |
| 65+      | 65 and above |

### Approach

#### Step 1: Calculate Age for Assets
1. Join asset snapshots with plan details and member dimension
2. Calculate age as of year-end (December 31)
3. Map age to age band using `CASE` statement
4. Aggregate by age band and year

#### Step 2: Calculate Age for Contributions
1. Join contributions with plan details and member dimension
2. Calculate age as of contribution year-end
3. Map to age band
4. Sum contributions by age band and year

#### Step 3: Combine Results
- Use `FULL OUTER JOIN` to include all combinations
- Handle NULLs with `COALESCE` to show 0 for missing data

### SQL Query

```sql
-- Step 1: Assets with age bands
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
-- Step 2: Contributions with age bands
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
-- Step 3: Combine results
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
```

### Key Points

- Age calculated as: `balance_year - EXTRACT(YEAR FROM birth_date)`
- Separate aggregation for assets and contributions, then combined with `FULL OUTER JOIN`
- Age bands ordered logically using `CASE` in `ORDER BY`

### Expected Output Format

| Year | Age_Band | Total_Assets | Total_Contributions |
|------|----------|--------------|-------------------|
| 2024 | <30      | 500,000.00   | 50,000.00         |
| 2024 | 30-39    | 1,200,000.00 | 120,000.00        |
| 2024 | 40-49    | 2,500,000.00 | 250,000.00        |

---

## A1.3: Top Client for BGI60 Fund

### Business Question
Which client holds the most assets in the "BGI60" fund?

### Approach

1. Filter asset snapshots for BGI60 fund only
2. Use latest balance per Unique_ID (from prepared view)
3. Join with `Fact_Plan_DTL` to get `client_contract_id`
4. Sum balances grouped by `client_contract_id`
5. Order by total balance descending, select top 1

### SQL Query

```sql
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
```


### Expected Output Format

| Client_ID | Total_BGI60_Assets |
|-----------|-------------------|
| 75357     | 125,000.00        |

---

## A2: Data Quality Check

### Business Requirement
A member should only show up in 1 client record. Identify members linked to multiple clients.

### Approach

1. Group `Fact_Plan_DTL` by `participant_id`
2. Count distinct `client_contract_id` per participant
3. Filter participants where count > 1
4. Provide detailed view of all violating records

### SQL Query

```sql
-- Main query: Identify members with multiple clients
SELECT 
    participant_id AS Participant_ID,
    COUNT(DISTINCT client_contract_id) AS Client_Count,
    LIST(DISTINCT client_contract_id) AS Associated_Clients
FROM Fact_Plan_DTL
GROUP BY participant_id
HAVING COUNT(DISTINCT client_contract_id) > 1
ORDER BY Client_Count DESC, participant_id;
```



### Expected Output Format (if issues found)

| Participant_ID | Client_Count | Associated_Clients |
|----------------|--------------|-------------------|
| 4190410        | 2            | [70835, 75357]    |

### Additional Validation Query

```sql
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
```

---

## Assumptions & Data Handling

### 1. Date Handling
- **Assumption**: Mixed date formats standardized to `DATE` type
- **Year Extraction**: Uses `EXTRACT(YEAR FROM date)` for annual aggregation
- **Year-End Age**: Age calculated as of December 31 of analysis year

### 2. Asset Balance Calculation
- **Assumption**: Annual balance uses latest snapshot per year (year-end position)
- **Rationale**: Represents closing position, not cumulative throughout year
- **Alternative**: If sum needed, remove `ROW_NUMBER()` filter

### 3. Contribution Amounts
- **Assumption**: Negative contributions included (represent withdrawals/refunds)
- **Rationale**: Net contributions = sum of all amounts (positive and negative)
- **Alternative**: If only contributions needed, filter `WHERE contribution_amount > 0`

### 4. Age Calculation
- **Assumption**: Age calculated using the year directly from cleaned views (balance_year or contrib_year) minus birth year
- **Formula**: `balance_year - EXTRACT(YEAR FROM birth_date)` or `contrib_year - EXTRACT(YEAR FROM birth_date)`
- **Note**: Uses year only, does not account for exact birth date. Represents age as of the analysis year-end.

### 5. Missing Data
- **NULL Handling**: NULL dates and amounts excluded from calculations
- **Join Behavior**: Uses `INNER JOIN` to ensure data integrity
- **Missing Combinations**: Uses `FULL OUTER JOIN` with `COALESCE` to show 0

### 6. Fund Code Matching
- **Assumption**: Fund codes case-insensitive after normalization
- **Normalization**: All fund codes converted to uppercase
- **BGI60 Matching**: Uses exact match `fund_code = 'BGI60'` (uppercase)

### 7. Data Quality
- **Member-Client Relationship**: Expected 1:1 relationship
- **Validation**: Query identifies violations but does not fix data
- **Reporting**: Includes summary statistics for assessment

---

## Environment Setup & Execution

### Why DuckDB?

DuckDB is used for this CSV-based analysis because it supports direct CSV reading, columnar storage for analytical queries, standard SQL syntax, and Python integration.

### Installation

```bash
pip install duckdb pandas
```

### Running the Solution

```bash
# Run each query script
python partA/run_query_A1_1.py
python partA/run_query_A1_2.py
python partA/run_query_A1_3.py
python partA/run_query_A2.py
```

Each script loads CSV files, creates cleaned views, executes the query, and exports results to `partA/outputs/`.

Optionally, create data model views first:
```bash
python partA/model_views/create_model_views.py
```

### DuckDB SQL Syntax Notes

**Key Functions Used**:
```sql
-- Date parsing with explicit format
strptime(date_string, '%m/%d/%Y') AS parsed_date
TRY_CAST(strptime(date_string, '%m/%d/%Y') AS DATE) AS safe_date

-- Date arithmetic (Excel serial date conversion)
CAST('1899-12-30' AS DATE) + CAST(integer_days AS INTEGER) AS date_result

-- Window functions for deduplication
ROW_NUMBER() OVER (PARTITION BY col1, col2 ORDER BY col3 DESC) AS rn

-- DuckDB-specific aggregations
LIST(DISTINCT id) AS id_list  -- Creates array of distinct values
```

### File Structure

```
partA/
├── sql_solutions.sql                    # Complete SQL logic for all queries
├── run_query_A1_1.py                   # Execute A1.1 query
├── run_query_A1_2.py                   # Execute A1.2 query
├── run_query_A1_3.py                   # Execute A1.3 query
├── run_query_A2.py                      # Execute A2 query
├── model_views/
│   ├── create_model_views.py           # Create cleaned data model views
│   ├── README.md                        # Documentation for views
│   ├── fact_contribution_cleaned.csv   # Cleaned contribution data
│   ├── fact_assetsnapshot_cleaned.csv   # Cleaned asset snapshot data
│   ├── assetsnapshot_latestperyear.csv # Latest snapshot per year
│   └── dim_member_cleaned.csv          # Cleaned member dimension
└── outputs/
    ├── A1_1_Annual_Asset_Balance_by_Product.csv
    ├── A1_2_Assets_Contributions_by_Age_Band.csv
    ├── A1_3_Top_Client_BGI60.csv
    └── A2_Members_Linked_to_Multiple_Clients.csv
```

### Key Files Explained

- **`sql_solutions.sql`**: Contains all SQL queries (data cleaning views + business queries)
- **`run_query_*.py`**: Self-contained Python scripts for each query
- **`model_views/create_model_views.py`**: Creates cleaned views and exports to CSV
- **`outputs/*.csv`**: Query results in CSV format

---

## Appendix: Complete SQL Queries

All SQL queries are available in `partA/sql_solutions.sql` file. The file is organized as follows:

### Section 1: Data Cleaning & Preparation Views

1. **`vw_Fact_Contribution_Cleaned`**: Standardized dates, normalized fund codes, extracted year
2. **`vw_Fact_AssetSnapshot_Cleaned`**: Standardized dates, normalized fund codes, extracted year
3. **`vw_AssetSnapshot_LatestPerYear`**: Latest snapshot per Unique_ID + fund + year
4. **`vw_Dim_Member_Cleaned`**: Converted Excel serial dates to standard DATE format

### Section 2: Business Queries

1. **A1.1 Query**: Annual asset balance by product (fund code) for each year
2. **A1.2 Query**: Assets and contributions aggregated by age band and year
3. **A1.3 Query**: Top client with highest assets in BGI60 fund
4. **A2 Query**: Data quality check identifying members linked to multiple clients

### Section 3: Additional Queries

- Alternative queries with different aggregations
- Summary statistics for data quality assessment
- Validation queries for referential integrity

**Note**: All queries use the cleaned views created in Section 1, ensuring consistent data quality across all analyses.

---

## Conclusion

### Deliverables

- SQL queries in `partA/sql_solutions.sql`
- Python execution scripts for all queries
- Cleaned data model views in `partA/model_views/`
- Query results in CSV format in `partA/outputs/`

All queries are ready for execution using DuckDB via Python after installing dependencies with `pip install duckdb pandas`.

---

**End of Document**
