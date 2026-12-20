# Neighborhood atlas

TanStack Start routes live in `src/routes`; `src/components` holds the Persian RTL dashboard, search, Leaflet map and report. Keep browser-only APIs in effects or events. Use typed server functions in `src/lib`, validate their inputs and preserve nulls for missing evidence. Keep longitude first in geographic data and reverse coordinates for Leaflet.

Drizzle models live in `db/schema.ts`; migrations and ordered seed batches are in `netlify/database/migrations`. The new batches supersede upstream district IDs. Use `initial.id` rather than a hard-coded default. `scripts/extract.py`, `atlas.py` and `catalog.py` transform external sources into the snapshot. Do not regenerate deployed migrations in place. City names are not unique; the next search revision should use geography.cityId and province/county rather than names.
