"""
Part A - A2: Data Quality Check - Identify members linked to multiple clients
This script loads CSV files and executes A2 query to detect data quality issues.
Results are printed to terminal and exported to CSV.
"""

import duckdb
import os

# Connect
conn = duckdb.connect()

print("=" * 60)
print("Part A - A2: Data Quality Check")
print("Identify members linked to multiple clients")
print("=" * 60)

print("\n[Step 1] Loading CSV files...")

# Load CSV files using read_csv_auto
# Note: A2 query only needs Fact_Plan_DTL to check member-client relationships
# Fact_Contribution and Fact_AssetSnapshot are not needed for this data quality check
conn.execute("CREATE VIEW Fact_Plan_DTL AS SELECT * FROM read_csv_auto('data/Fact_Plan_DTL.csv')")

print("[OK] CSV files loaded")

print("\n[Step 2] Executing A2 query: Members linked to multiple clients...")

# A2 Query - Identify members with multiple clients
result_a2 = conn.execute("""
SELECT 
    participant_id AS Participant_ID,
    COUNT(DISTINCT client_contract_id) AS Client_Count,
    LIST(DISTINCT client_contract_id) AS Associated_Clients
FROM Fact_Plan_DTL
GROUP BY participant_id
HAVING COUNT(DISTINCT client_contract_id) > 1
ORDER BY Client_Count DESC, participant_id;
""").fetchall()

# Print results to terminal
print(f"\n{'=' * 60}")
print(f"Results: {len(result_a2)} member(s) with multiple clients")
print(f"{'=' * 60}")

if len(result_a2) > 0:
    print(f"{'Participant_ID':<20} {'Client_Count':<15} {'Associated_Clients':<30}")
    print("-" * 60)
    
    for row in result_a2:
        participant_id, client_count, associated_clients = row
        # Format associated_clients list for display
        clients_str = str(associated_clients).replace('[', '').replace(']', '')
        print(f"{str(participant_id):<20} {str(client_count):<15} {clients_str:<30}")
    
    print(f"\n{'=' * 60}")
    print(f"Data Quality Issue Found: {len(result_a2)} member(s) are linked to multiple clients")
    print(f"{'=' * 60}")
else:
    print("\n[OK] No data quality issues found!")
    print("All members are linked to exactly one client.")
    print(f"{'=' * 60}")

# Create outputs directory if it doesn't exist
output_dir = "partA/outputs"
os.makedirs(output_dir, exist_ok=True)

# Export to CSV
csv_path = os.path.join(output_dir, "A2_Members_Linked_to_Multiple_Clients.csv")
conn.execute(f"""
COPY (
    SELECT 
        participant_id AS Participant_ID,
        COUNT(DISTINCT client_contract_id) AS Client_Count,
        LIST(DISTINCT client_contract_id) AS Associated_Clients
    FROM Fact_Plan_DTL
    GROUP BY participant_id
    HAVING COUNT(DISTINCT client_contract_id) > 1
    ORDER BY Client_Count DESC, participant_id
) TO '{csv_path}' (HEADER, DELIMITER ',');
""")

print(f"\n[Step 3] Results exported to CSV:")
print(f"  {csv_path}")

# Additional: Summary statistics
print("\n[Step 4] Summary Statistics")
print("-" * 60)

summary = conn.execute("""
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
""").fetchone()

if summary:
    total_members, members_with_issue, percentage = summary
    print(f"  Total members: {total_members:,}")
    print(f"  Members with multiple clients: {members_with_issue:,}")
    print(f"  Percentage with issue: {percentage:.2f}%")

print(f"\n{'=' * 60}")
print("A2 query completed successfully!")
print(f"{'=' * 60}")
