USE smart_electricity_saver;

-- Run once on an existing database. Existing rows remain intact and are marked
-- UNKNOWN because their origin cannot be determined from the old table.
ALTER TABLE readings
  ADD COLUMN source VARCHAR(20) NOT NULL DEFAULT 'UNKNOWN';
