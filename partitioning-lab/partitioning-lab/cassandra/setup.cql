-- ============================================================
-- CASSANDRA: HASH / CONSISTENT HASHING SETUP
-- ============================================================

-- Create keyspace with SimpleStrategy (single data-centre lab)
CREATE KEYSPACE lab_hashing
    WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE lab_hashing;

-- sensor_id (UUID) is the Partition Key.
-- Cassandra hashes it with Murmur3 and maps the result to a
-- position on the Hash Ring, distributing rows evenly across
-- nodes and avoiding the hot-spot problem seen in range
-- partitioning.
CREATE TABLE sensor_hashes (
    sensor_id  UUID PRIMARY KEY,
    location   TEXT,
    data_value FLOAT
);

-- ============================================================
-- HOW TO VERIFY DISTRIBUTION (run after inserting rows):
--
-- nodetool getendpoints lab_hashing sensor_hashes '<sensor_id>'
--
-- Example:
--   nodetool getendpoints lab_hashing sensor_hashes \
--     '550e8400-e29b-41d4-a716-446655440000'
--
-- Observation: UUIDs that look similar will land on DIFFERENT
-- nodes because their Murmur3 hashes fall into different token
-- ranges on the ring — proving even distribution.
-- ============================================================
