# Data Model Views

This directory contains the data model views created for Part A analysis. These views standardize and clean the raw data for easier analysis.

## Overview

Run `create_model_views.py` to generate all views and export them to CSV files:

```bash
python create_model_views.py
```

This will create 4 cleaned views and export them as CSV files in this directory.

## Views Created

### 1. vw_Fact_Contribution_Cleaned
**Purpose**: Standardized contribution transaction data

**Key Transformations**:
- Normalizes fund codes to uppercase (from `fund_short`)
- Standardizes date formats (handles both `M/DD/YYYY` and `MM-DD-YYYY`)
- Extracts contribution year for aggregation
- Filters out NULL contribution amounts

**Output CSV**: `fact_contribution_cleaned.csv`

**Columns**:
- `Unique_ID`: Account identifier
- `fund_code`: Normalized fund code (uppercase)
- `contrib_date`: Standardized date (DATE type)
- `contribution_amount`: Contribution amount
- `contrib_year`: Extracted year (BIGINT)

---

### 2. vw_Fact_AssetSnapshot_Cleaned
**Purpose**: Standardized asset balance snapshot data

**Key Transformations**:
- Normalizes fund codes to uppercase (from `FUND_SHORT`)
- Standardizes date formats (handles both `M/DD/YYYY` and `MM-DD-YYYY`)
- Extracts balance year for aggregation
- Filters out NULL balances

**Output CSV**: `fact_assetsnapshot_cleaned.csv`

**Columns**:
- `Unique_ID`: Account identifier
- `fund_code`: Normalized fund code (uppercase)
- `balance_date`: Standardized date (DATE type)
- `FUND_BALANCE`: Asset balance amount
- `balance_year`: Extracted year (BIGINT)

---

### 3. vw_AssetSnapshot_LatestPerYear
**Purpose**: Latest asset snapshot per account, fund, and year

**Key Transformations**:
- Uses window function (`ROW_NUMBER()`) to select the most recent snapshot
- Partitions by `Unique_ID`, `fund_code`, and `balance_year`
- Orders by `balance_date DESC` to get latest snapshot
- Ensures one record per account-fund-year combination

**Output CSV**: `assetsnapshot_latestperyear.csv`

**Columns**:
- `Unique_ID`: Account identifier
- `fund_code`: Normalized fund code
- `balance_date`: Date of the snapshot
- `balance_year`: Year of the snapshot
- `FUND_BALANCE`: Latest balance for that year

**Use Case**: Used for annual asset balance calculations (A1.1, A1.3)

---

### 4. vw_Dim_Member_Cleaned
**Purpose**: Member dimension with converted birth dates

**Key Transformations**:
- Converts Excel serial dates to standard DATE format
- Excel serial dates start from `1899-12-30`
- Formula: `1899-12-30 + Birth_Dt (as INTEGER)`
- Filters out NULL birth dates

**Output CSV**: `dim_member_cleaned.csv`

**Columns**:
- `Participant_ID`: Member identifier
- `birth_date`: Converted standard date (DATE type)
- `birth_dt_serial`: Original Excel serial date (for reference)

**Use Case**: Used for age calculations in A1.2 (assets and contributions by age band)

---

## Data Quality Improvements

All views implement the following data quality improvements:

1. **Date Standardization**: Handles mixed date formats consistently
2. **Fund Code Normalization**: Ensures case-insensitive matching
3. **NULL Handling**: Filters out invalid records
4. **Type Conversion**: Converts to appropriate data types (DATE, BIGINT)

## Usage in Queries

These views are used in Part A queries:

- **A1.1** (Annual Asset Balance by Product): Uses `vw_AssetSnapshot_LatestPerYear`
- **A1.2** (Assets and Contributions by Age Band): Uses all views
- **A1.3** (Top Client for BGI60): Uses `vw_AssetSnapshot_LatestPerYear`

## File Structure

```
partA/model_views/
  ├── create_model_views.py          # Main script to create views and export CSV
  ├── fact_contribution_cleaned.csv  # Exported view data
  ├── fact_assetsnapshot_cleaned.csv
  ├── assetsnapshot_latestperyear.csv
  └── dim_member_cleaned.csv
```
