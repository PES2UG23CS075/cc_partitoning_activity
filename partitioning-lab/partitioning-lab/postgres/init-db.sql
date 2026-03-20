-- ============================================================
-- PHASE 1: KEY-RANGE PARTITIONING (Sensor Data by Timestamp)
-- ============================================================

CREATE TABLE sensor_readings (
    sensor_id   INT,
    sensor_type TEXT,
    reading_value FLOAT,
    recorded_at TIMESTAMP NOT NULL
) PARTITION BY RANGE (recorded_at);

-- Four quarterly partitions covering full year 2026
CREATE TABLE readings_q1 PARTITION OF sensor_readings
    FOR VALUES FROM ('2026-01-01') TO ('2026-04-01');

CREATE TABLE readings_q2 PARTITION OF sensor_readings
    FOR VALUES FROM ('2026-04-01') TO ('2026-07-01');

CREATE TABLE readings_q3 PARTITION OF sensor_readings
    FOR VALUES FROM ('2026-07-01') TO ('2026-10-01');

CREATE TABLE readings_q4 PARTITION OF sensor_readings
    FOR VALUES FROM ('2026-10-01') TO ('2027-01-01');


-- ============================================================
-- PHASE 2: VERTICAL PARTITIONING
-- Separating small metadata from large blob columns
-- to improve I/O efficiency on frequent reads
-- ============================================================

CREATE TABLE user_metadata (
    user_id    INT PRIMARY KEY,
    first_name TEXT,
    email      TEXT
);

CREATE TABLE user_blobs (
    user_id         INT REFERENCES user_metadata(user_id),
    photo_large     BYTEA,
    thumbnail_small BYTEA
);


-- ============================================================
-- PHASE 3: SECONDARY INDEXING STRATEGIES
-- ============================================================

-- 3A: Document-Based (Scatter/Gather) Index
-- A local index on sensor_type inside the partitioned table.
-- PostgreSQL must scan ALL partitions to find matching rows
-- (scatter/gather behaviour).
CREATE INDEX idx_sensor_type ON sensor_readings (sensor_type);


-- 3B: Term-Based (Global) Index
-- A separate lookup table that maps sensor_type -> sensor_id
-- directly, so a query hits only this one table instead of
-- scattering across every partition.
-- Trade-off: reads are fast but every INSERT to sensor_readings
-- must also INSERT here (slower writes, manual maintenance).
CREATE TABLE global_index_sensor_type (
    sensor_type TEXT,
    sensor_id   INT,
    recorded_at TIMESTAMP,
    PRIMARY KEY (sensor_type, sensor_id)
);
