# Canada Life Data Analyst Case Study

**Candidate**: Andy Yuchi Zheng  
**Date**: Jan 26th, 2026

## Part A: SQL Modeling 

SQL-based analysis using DuckDB to answer business questions from transaction and member data. Includes data cleaning for date formats, fund codes, and Excel serial dates. Delivers four queries:

- **A1.1**: Annual asset balance by product (fund code) for each year
- **A1.2**: Assets and contributions aggregated by age band and year
- **A1.3**: Top client with highest assets in BGI60 fund
- **A2**: Data quality check identifying members linked to multiple clients

All SQL queries are executed via Python scripts and output results to CSV files.

## Part B: Power BI Dashboard

Power BI dashboard with 5 pages analyzing AUM, fund transfers, client classification, and income plan members. Data preprocessing performed in Python to clean 4 CSV files (33,269 rows) before import. Dashboard includes 17+ visualizations and 10+ DAX measures across:

- Executive Summary: KPIs and AUM trends
- AUM Analysis: Trends by year, age band, asset class, and product type
- Fund Transfers: Net transfers by fund, direction, and plan type
- Client Classification: Assets, members, and cashflow by tier
- Income Plans: Member distribution by age, province, and plan type

## Documentation

For detailed documentation, see:
- **Part A**: [PartA_SQL_Modeling_Documentation.md](partA/PartA_SQL_Modeling_Documentation.md) - Complete SQL logic, data cleaning methodology, and query explanations
- **Part B**: [PartB_BI_Documentation.md](partB/PartB_BI_Documentation.md) - Dashboard structure, DAX measures, and data cleaning process
