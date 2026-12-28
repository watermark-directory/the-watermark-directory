-- Optimistic concurrency guard shared by owner edits and catalog revalidation.
ALTER TABLE stories ADD COLUMN revision TEXT NOT NULL DEFAULT '';
