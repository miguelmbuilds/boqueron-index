-- The Boquerón Index: more decimals for prices (ADR 003).
-- NUMERIC(12, 4) rounds the electricity PVPC price, which comes in EUR/kWh with 5
-- decimals (0.23562 would be stored as 0.2356). NUMERIC(14, 6) keeps up to 6 decimals
-- and the same 8 integer digits. The CHECK (price >= 0) constraint is unchanged.
ALTER TABLE observations ALTER COLUMN price TYPE NUMERIC(14, 6);
