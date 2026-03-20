# Partitioning Lab: PostgreSQL & Cassandra

## Overview
This project demonstrates four partitioning and indexing strategies:
- **Phase 1** — Key-Range Partitioning (PostgreSQL)
- **Phase 2** — Vertical Partitioning (PostgreSQL)
- **Phase 3A** — Scatter/Gather Secondary Index (Document-Based)
- **Phase 3B** — Term-Based Global Index

---

## Project Structure
```
partitioning_lab/
├── docker-compose.yml
├── postgres/
│   └── init-db.sql       # Range & Vertical Partitioning + Index tables
├── cassandra/
│   └── setup.cql         # Hash/Consistent Hashing setup
└── app/
    └── experiment.py     # Python script covering all three phases
```

---

## How to Run

### 1. Start both database containers
```bash
docker-compose up -d
```

### 2. Wait ~15 seconds for Postgres to initialise, then run the Python experiment
```bash
pip install psycopg2-binary
python app/experiment.py
```

### 3. Set up Cassandra
```bash
docker exec -it cassandra_node cqlsh -f /setup.cql
```

### 4. Verify Cassandra hash distribution
Insert a few rows in cqlsh, then run:
```bash
docker exec -it cassandra_node nodetool getendpoints lab_hashing sensor_hashes '<sensor_id_uuid>'
```

---

## Observations

### Phase 1 — Key-Range Partitioning Hot Spot
- All 1000 records share the same timestamp (today), so every insert hits a single quarterly partition.
- `EXPLAIN` confirms only `readings_q1` (or whichever quarter is current) is active.
- All other partitions are completely idle → **hot spot**.

### Phase 2 — Vertical Partitioning
- `user_metadata` holds small, frequently read columns (user_id, name, email).
- `user_blobs` holds large BYTEA columns (photos).
- Queries on metadata never load blob pages → improved I/O efficiency.

### Phase 3A — Scatter/Gather (Document-Based Index)
- `CREATE INDEX idx_sensor_type ON sensor_readings (sensor_type)` creates a local index per partition.
- A query by `sensor_type` causes PostgreSQL to scan **all partitions** even if most are empty.
- This is the Scatter/Gather (document-based) pattern — high read cost.

### Phase 3B — Term-Based Global Index
- `global_index_sensor_type` maps `sensor_type → sensor_id` in a single flat table.
- A lookup hits **only this one table**, not all partitions → fast reads.
- Trade-off: every write must also update this table manually → slower writes, consistency burden.

### Phase 2 (Cassandra) — Consistent Hashing
- `sensor_id` (UUID) is hashed with Murmur3 and placed on the hash ring.
- UUIDs that look numerically close are assigned to completely different nodes.
- Eliminates hot spots caused by sequential key ranges.

---

## Learnings

1. Range partitioning is efficient for time-bounded queries but creates hot spots under skewed workloads.
2. Hash partitioning (Cassandra) distributes load evenly but makes range queries expensive.
3. Vertical partitioning improves I/O by keeping hot (small) and cold (large) columns separate.
4. Document-based secondary indexes are easy to maintain but cause scatter/gather on reads.
5. Global (term-based) indexes speed up reads significantly but add write overhead and require manual consistency.

---

## Conclusion

No single partitioning strategy fits all workloads. Range partitioning suits time-series range scans; hash partitioning suits uniform write-heavy distributed loads. Indexing always involves a trade-off between read speed and write cost.
