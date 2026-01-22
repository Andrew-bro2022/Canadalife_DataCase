# Part B: Power BI Dashboard Documentation

## Overview

Part B deliverables include data cleaning and Power BI dashboard development:

1. **Data Cleaning**: Python preprocessing of 4 CSV files (33,269 rows)
2. **Power BI Dashboard**: 5-page interactive dashboard with 17+ visualizations
3. **DAX Measures**: 10+ calculated measures for analysis

**Deliverables**:
- Python cleaning script (`data_clean.py`)
- 4 cleaned CSV files in `data_cleaned/`
- Power BI dashboard with 5 pages
- 10+ DAX measures
- Technical documentation

---

## Data Cleaning

### Approach

Pre-cleaned data with Python before Power BI import to ensure data quality, reduce Power Query steps, and enable version control.

**Script**: `data_clean.py`  
**Output**: `data_cleaned/` directory  
**Report**: `data_cleaning_report.txt`

### Files Processed

#### AUM by age & asset class.csv
- **Input**: 235 rows
- **Output**: `AUM_by_age_asset_class_cleaned.csv`
- **Issues**: Column name spaces, AUM as strings with commas, Year validation needed
- **Cleaning**: Removed spaces, converted AUM to numeric, validated Year
- **Result**: 235 rows, AUM range $846.38 - $6.04B

#### Fund to fund transfers.csv
- **Input**: 5,937 rows
- **Output**: `Fund_to_fund_transfers_cleaned.csv`
- **Issues**: NaN values, inconsistent fund code casing, need transfer direction
- **Cleaning**: Replaced NaN with 0, created Transfer_Direction column, normalized fund codes
- **Result**: 5,937 rows, $76.4M total volume (balanced), 3,009 In / 2,928 Out, 121 unique funds

#### GRS client classification.csv
- **Input**: 9,785 rows
- **Output**: `GRS_client_classification_cleaned.csv`
- **Issues**: Column name spaces, numeric strings with commas, special " - " values
- **Cleaning**: Renamed columns, cleaned numeric values, converted member counts
- **Result**: 9,785 rows, Assets $0-$54.85B, Cashflow -$4,049-$4.72B, 9,784 policies, 17 offices

#### Income plan members.csv
- **Input**: 17,312 rows
- **Output**: `Income_plan_members_cleaned.csv`
- **Issues**: DD-MM-YYYY date format, age validation, need age bands
- **Cleaning**: Parsed dates, validated age, created AGE_BAND column
- **Result**: 17,312 rows, dates 2016-2022, age 25-99 (avg 72.2), 85.6% are 65+, 13 provinces, 15 plan types

**Total**: 33,269 rows processed, all validated and cleaned.

---

## Power BI Dashboard

### Page 1: Executive Summary

**Content**:
- 4 KPI Cards: Total AUM ($137.13B), Total Assets, Total Income Members (17,312), Total Transfer Volume ($76.4M)
- AUM Trend Over Time (2018-2020) - Line chart
- Year slicer

**Measures**:
- `Total AUM` = SUM(AUM)
- `Total Assets` = SUM(Assets_Dec_2020)
- `Total Income Members` = COUNTROWS(Income_plan_members_cleaned)
- `Total Transfer Volume` = SUM(From Amount) + SUM(To Amount)

---

### Page 2: AUM Analysis

**Content**:
- AUM Trend by Year and Product Type - Line chart (Year x-axis, Total AUM y-axis, PLAN_PRODUCT_TYPE legend)
- AUM by Age Band - Clustered column chart (PLAN_MEMBER_AGE_BAND x-axis, Total AUM y-axis)
- AUM Distribution by Asset Class - Pie chart (ASSET_CLASS legend, Total AUM values)
- AUM by Product Type - Stacked column chart (Year x-axis, Total AUM y-axis, PLAN_PRODUCT_TYPE stacked)

**Measures**:
- `Total AUM`
- `AUM Growth Rate` 

---

### Page 3: Fund Transfers

**Content**:
- Net Transfer by Fund - Clustered column chart (Fund code x-axis, Net Transfer by Fund y-axis, Top 10 filter 
- Transfer Direction (In vs Out) - Pie chart (Transfer_Direction legend, Total Transfer Volume values)
- Transfer Volume by Plan Type - Clustered column chart (Plan x-axis, Total Transfer Volume y-axis)
- Funds Table - Table (Fund code, Net Transfer by Fund, Plan)
- Slicers: Plan, Transfer_Direction

**Measures**:
- `Net Transfer by Fund` = SUM(To Amount) - SUM(From Amount)
- `Total Transfer Volume` = SUM(From Amount) + SUM(To Amount)

**Insights**: Balanced transfers ($76.4M in/out), 121 unique funds, 3,009 In / 2,928 Out transfers

---

### Page 4: Client Classification

**Content**:
- Total Assets by Client Tier - Clustered column chart (TIER x-axis, Total Assets y-axis, Billions units)
- Total Members by Client Tier - Clustered column chart (TIER x-axis, Total Members y-axis)
- Assets vs Cashflow by Tier - Scatter chart (Cashflow_2020 x-axis, Assets_Dec_2020 y-axis, TIER legend)
- Average Assets per Member by Tier - Clustered column chart (TIER x-axis, Avg Assets per Member y-axis)
- Slicer: TIER

**Measures**:
- `Total Assets` = SUM(Assets_Dec_2020)
- `Total Members` = SUM(Dec 31/20 Members)
- `Avg Assets per Member` = DIVIDE(Total Assets, Total Members, 0)

**Insights**: Assets $0-$54.85B per client, 9,784 policies, 17 offices

---

### Page 5: Income Plans

**Content**:
- Income Plan Members by Age Band - Clustered column chart (AGE_BAND x-axis, Total Income Members y-axis)
- Payment Distribution - Pie chart (PAYMENT_OPTION legend, Total Income Members values)
- Income Plan Members by Province - Clustered column chart (PROV x-axis, Total Income Members y-axis)
- Income Plan Members by Plan Type - Clustered column chart (PLAN x-axis, Total Income Members y-axis)
- Slicers: AGE_BAND, PAYMENT_OPTION, PROV

**Measures**:
- `Total Income Members` = COUNTROWS(Income_plan_members_cleaned)

**Insights**: 17,312 members, 85.6% are 65+ (14,825), avg age 72.2, 13 provinces, 15 plan types

---

## DAX Measures

### AUM Measures
```dax
Total AUM = SUM('AUM_by_age_asset_class_cleaned'[AUM])

AUM Growth Rate =
VAR CurrentYear = MAX('AUM_by_age_asset_class_cleaned'[Year])
VAR CurrentAUM = CALCULATE([Total AUM], 'AUM_by_age_asset_class_cleaned'[Year] = CurrentYear)
VAR PreviousAUM = CALCULATE([Total AUM], 'AUM_by_age_asset_class_cleaned'[Year] = CurrentYear - 1)
RETURN
    IF(NOT ISBLANK(PreviousAUM), DIVIDE(CurrentAUM - PreviousAUM, PreviousAUM), BLANK())
```

### Fund Transfer Measures
```dax
Total Transfer Volume = SUM('Fund_to_fund_transfers_cleaned'[From Amount]) + SUM('Fund_to_fund_transfers_cleaned'[To Amount])

Net Transfer by Fund = SUM('Fund_to_fund_transfers_cleaned'[To Amount]) - SUM('Fund_to_fund_transfers_cleaned'[From Amount])
```

### GRS Measures
```dax
Total Assets = SUM('GRS_client_classification_cleaned'[Assets_Dec_2020])

Total Members = SUM('GRS_client_classification_cleaned'[Dec 31/20 Members])

Avg Assets per Member = DIVIDE([Total Assets], [Total Members], 0)
```

### Income Plan Measures
```dax
Total Income Members = COUNTROWS('Income_plan_members_cleaned')

Average Age = AVERAGE('Income_plan_members_cleaned'[AGE])
```

---

## Implementation

### Data Import
1. Run `python data_clean.py` to generate cleaned files in `data_cleaned/`
2. Import all 4 cleaned CSV files into Power BI Desktop
3. Verify data types: AUM/Amounts (decimal), Dates (date/time), Ages/Members (whole number)

### Visualization Formatting
- Numeric values use English units (Billions "B", Millions "M")
- All visualizations have descriptive titles
- Data labels enabled where appropriate
- Consistent color palette across pages

### Slicers
Slicers implemented on pages 1, 3, 4, and 5 for interactive filtering. All slicers affect all visualizations on their respective pages.

---

## Files

**Data**:
- Original: `data/` (4 CSV files)
- Cleaned: `data_cleaned/` (4 cleaned CSV files)
- Report: `data_cleaning_report.txt`

**Documentation**:
- Data cleaning: `data_clean.md`
- Power BI guide: `powerBI.md`

**Scripts**:
- `data_clean.py`

**Power BI**:
- `Canada_Life_PartB_Dashboard.pbix`

---

## Reproducibility

**Prerequisites**: Python 3.7+ with pandas, Power BI Desktop 2023+

**Steps**:
1. Run `python data_clean.py` to clean data
2. Import cleaned CSV files from `data_cleaned/` into Power BI
3. Create measures as documented above
4. Build visualizations following page structure

---

**Last Updated**: January 2026
