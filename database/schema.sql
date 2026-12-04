PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS datasets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,
    version_label TEXT,
    file_sha256 TEXT,
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS review_items (
    id TEXT PRIMARY KEY,
    osm_type TEXT NOT NULL,
    osm_id INTEGER NOT NULL,
    rule_code TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'warning',
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending', 'verified', 'corrected',
            'ignored', 'deferred', 'stale'
        )),
    summary TEXT,
    details_json TEXT NOT NULL DEFAULT '{}',
    dataset_id INTEGER REFERENCES datasets(id),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(osm_type, osm_id, rule_code, fingerprint)
);

CREATE INDEX IF NOT EXISTS idx_review_status
ON review_items(status);

CREATE INDEX IF NOT EXISTS idx_review_osm
ON review_items(osm_type, osm_id);

CREATE TABLE IF NOT EXISTS overrides (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    review_item_id TEXT NOT NULL REFERENCES review_items(id),
    osm_type TEXT NOT NULL,
    osm_id INTEGER NOT NULL,
    field_name TEXT NOT NULL,
    original_value TEXT,
    override_value TEXT NOT NULL,
    vehicle_scope TEXT NOT NULL DEFAULT 'all',
    condition_text TEXT,
    base_fingerprint TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_overrides_target
ON overrides(osm_type, osm_id, active);

CREATE TABLE IF NOT EXISTS review_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    review_item_id TEXT NOT NULL REFERENCES review_items(id),
    action TEXT NOT NULL,
    before_json TEXT,
    after_json TEXT,
    note TEXT,
    actor TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_history_item
ON review_history(review_item_id);
