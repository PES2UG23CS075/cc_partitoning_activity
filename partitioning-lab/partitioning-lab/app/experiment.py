import psycopg2
from datetime import datetime

# Connect to PostgreSQL
conn = psycopg2.connect(
    host="localhost",
    database="postgres",
    user="postgres",
    password="password123"
)
cur = conn.cursor()

# ============================================================
# PHASE 1: KEY-RANGE PARTITIONING — HOT SPOT SIMULATION
# ============================================================
# All 1000 records share the SAME timestamp (today).
# Every insert lands in the same quarterly partition → hot spot.

print("=" * 60)
print("PHASE 1: Key-Range Partitioning — Hot Spot Simulation")
print("=" * 60)

today = datetime.now()
sensor_types = ["temperature", "humidity", "pressure", "vibration"]

for i in range(1000):
    cur.execute(
        """
        INSERT INTO sensor_readings (sensor_id, sensor_type, reading_value, recorded_at)
        VALUES (%s, %s, %s, %s)
        """,
        (i, sensor_types[i % 4], 25.5 + (i * 0.01), today)
    )

conn.commit()
print(f"Inserted 1000 records all with timestamp: {today}")

# EXPLAIN shows partition pruning — only ONE partition is hit
cur.execute(
    "EXPLAIN SELECT * FROM sensor_readings WHERE recorded_at = %s",
    (today,)
)
plan = cur.fetchall()
print("\nQuery Plan (EXPLAIN):")
for row in plan:
    print(" ", row[0])
print("\nObservation: Only the current quarter's partition is scanned.")
print("All other partitions sit IDLE → this is the HOT SPOT.\n")


# ============================================================
# PHASE 2: VERTICAL PARTITIONING — INSERT & QUERY DEMO
# ============================================================
print("=" * 60)
print("PHASE 2: Vertical Partitioning")
print("=" * 60)

# Insert metadata (small, frequently queried columns)
cur.execute(
    "INSERT INTO user_metadata (user_id, first_name, email) VALUES (%s, %s, %s)",
    (1, "Alice", "alice@example.com")
)
conn.commit()
print("Inserted user metadata (user_id=1).")
print("Large blob columns (photo_large, thumbnail_small) live in a")
print("separate table — metadata queries never touch blob pages.\n")


# ============================================================
# PHASE 3A: SCATTER / GATHER — Document-Based Secondary Index
# ============================================================
print("=" * 60)
print("PHASE 3A: Scatter/Gather — Document-Based Index on sensor_type")
print("=" * 60)

cur.execute(
    "EXPLAIN SELECT * FROM sensor_readings WHERE sensor_type = %s",
    ("temperature",)
)
plan = cur.fetchall()
print("\nQuery Plan (EXPLAIN):")
for row in plan:
    print(" ", row[0])
print("\nObservation: The planner scans ALL partitions (readings_q1 .. q4).")
print("This is Scatter/Gather — every shard is checked even if empty.\n")


# ============================================================
# PHASE 3B: TERM-BASED — Global Index (manual lookup table)
# ============================================================
print("=" * 60)
print("PHASE 3B: Term-Based — Global Index Table")
print("=" * 60)

# Populate the global index for all existing rows
cur.execute(
    """
    INSERT INTO global_index_sensor_type (sensor_type, sensor_id, recorded_at)
    SELECT sensor_type, sensor_id, recorded_at
    FROM sensor_readings
    ON CONFLICT DO NOTHING
    """
)
conn.commit()
print("Global index populated from sensor_readings.")

# Query the global index — hits ONE table, no scatter
cur.execute(
    "EXPLAIN SELECT * FROM global_index_sensor_type WHERE sensor_type = %s",
    ("temperature",)
)
plan = cur.fetchall()
print("\nQuery Plan (EXPLAIN) — Global Index lookup:")
for row in plan:
    print(" ", row[0])
print("\nObservation: Only the global_index_sensor_type table is hit.")
print("No scatter across partitions — much faster reads.")
print("Trade-off: every write to sensor_readings ALSO needs an")
print("insert here → slower writes, manual consistency required.\n")

cur.close()
conn.close()
print("Done. All three phases complete.")
