--
-- PostgreSQL Database Schema for Anomaly RCA Storage
-- Phase 5: Real-Time Anomaly Detection & RCA Integration
--

-- Create extension for UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Anomalies table: Stores detected anomalies with metadata
CREATE TABLE IF NOT EXISTS anomalies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    anomaly_id VARCHAR(255) UNIQUE NOT NULL,  -- e.g., "realtime_20261205_142320"
    detected_at TIMESTAMP NOT NULL DEFAULT NOW(),
    service_name VARCHAR(255),                -- e.g., "node-exporter", "prometheus"
    severity VARCHAR(50) NOT NULL,            -- "high", "critical", "low"
    detection_type VARCHAR(50) NOT NULL,      -- "threshold", "ml", "dual"

    -- Metrics snapshot at detection time
    cpu_utilization FLOAT,
    memory_utilization FLOAT,
    system_load_1m FLOAT,
    system_load_5m FLOAT,
    system_load_15m FLOAT,

    -- ML model info
    ml_anomaly_score FLOAT,
    ml_model_used VARCHAR(100),

    -- Feature vector (JSON for flexibility)
    features_json JSONB,

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- RCA (Root Cause Analysis) table: Stores generated RCA text
CREATE TABLE IF NOT EXISTS rca_analyses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    anomaly_id UUID NOT NULL REFERENCES anomalies(id) ON DELETE CASCADE,

    -- RCA content
    rca_text TEXT NOT NULL,                   -- Full RCA markdown text
    rca_summary TEXT,                         -- Short summary (200 chars)

    -- Generation metadata
    generated_by VARCHAR(50) NOT NULL,        -- "perplexity", "openai", "manual"
    model_used VARCHAR(100),                  -- "sonar", "gpt-4", etc.
    generation_time_seconds FLOAT,            -- How long RCA took to generate
    tokens_used INTEGER,                      -- API tokens consumed

    -- Similar cases (from RAG)
    similar_cases_count INTEGER DEFAULT 0,
    similar_cases_json JSONB,                 -- Top 3 similar anomalies from vector store

    -- Quality metadata
    confidence_score FLOAT,                   -- 0.0 to 1.0

    -- Timestamps
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Grafana annotations table: For timeline hover tooltips
CREATE TABLE IF NOT EXISTS grafana_annotations (
    id SERIAL PRIMARY KEY,
    anomaly_id UUID NOT NULL REFERENCES anomalies(id) ON DELETE CASCADE,

    -- Grafana annotation format
    time BIGINT NOT NULL,                     -- Unix timestamp in milliseconds
    timeEnd BIGINT,                           -- Optional end time
    tags TEXT[],                              -- Tags for filtering (e.g., {"high", "cpu"})
    text TEXT NOT NULL,                       -- Annotation text (RCA summary)
    title VARCHAR(255),                       -- Annotation title

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_anomalies_detected_at ON anomalies(detected_at DESC);
CREATE INDEX idx_anomalies_service ON anomalies(service_name);
CREATE INDEX idx_anomalies_severity ON anomalies(severity);
CREATE INDEX idx_anomalies_anomaly_id ON anomalies(anomaly_id);

CREATE INDEX idx_rca_anomaly_id ON rca_analyses(anomaly_id);
CREATE INDEX idx_rca_created_at ON rca_analyses(created_at DESC);

CREATE INDEX idx_grafana_annotations_time ON grafana_annotations(time DESC);
CREATE INDEX idx_grafana_annotations_anomaly_id ON grafana_annotations(anomaly_id);

-- Function to auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers to auto-update updated_at
CREATE TRIGGER update_anomalies_updated_at
    BEFORE UPDATE ON anomalies
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_rca_analyses_updated_at
    BEFORE UPDATE ON rca_analyses
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- View: Combines anomalies + RCA for easy querying
CREATE OR REPLACE VIEW anomalies_with_rca AS
SELECT
    a.id,
    a.anomaly_id,
    a.detected_at,
    a.service_name,
    a.severity,
    a.detection_type,
    a.cpu_utilization,
    a.memory_utilization,
    a.system_load_1m,
    a.ml_anomaly_score,
    r.rca_summary,
    r.rca_text,
    r.generated_by,
    r.model_used,
    r.generation_time_seconds,
    r.similar_cases_count
FROM anomalies a
LEFT JOIN rca_analyses r ON a.id = r.anomaly_id
ORDER BY a.detected_at DESC;

-- Grant permissions to grafana user
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO grafana;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO grafana;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO grafana;

-- Insert sample comment for verification
COMMENT ON TABLE anomalies IS 'Stores detected anomalies with metrics snapshot';
COMMENT ON TABLE rca_analyses IS 'Stores AI-generated root cause analyses';
COMMENT ON TABLE grafana_annotations IS 'Grafana-compatible annotations for timeline tooltips';

--
-- DATA RETENTION & CLEANUP
-- Automatically clean up data older than 15 days
--

-- Function to clean up old data
CREATE OR REPLACE FUNCTION cleanup_old_data(retention_days INTEGER DEFAULT 15)
RETURNS TABLE(
    deleted_anomalies INTEGER,
    deleted_rcas INTEGER,
    deleted_annotations INTEGER
) AS $$
DECLARE
    v_deleted_anomalies INTEGER;
    v_deleted_rcas INTEGER;
    v_deleted_annotations INTEGER;
    v_cutoff_date TIMESTAMP;
BEGIN
    v_cutoff_date := NOW() - (retention_days || ' days')::INTERVAL;

    -- Delete old RCA analyses
    DELETE FROM rca_analyses WHERE created_at < v_cutoff_date;
    GET DIAGNOSTICS v_deleted_rcas = ROW_COUNT;

    -- Delete old Grafana annotations
    DELETE FROM grafana_annotations WHERE created_at < v_cutoff_date;
    GET DIAGNOSTICS v_deleted_annotations = ROW_COUNT;

    -- Delete old anomalies (cascades to RCAs and annotations)
    DELETE FROM anomalies WHERE detected_at < v_cutoff_date;
    GET DIAGNOSTICS v_deleted_anomalies = ROW_COUNT;

    deleted_anomalies := v_deleted_anomalies;
    deleted_rcas := v_deleted_rcas;
    deleted_annotations := v_deleted_annotations;

    RETURN NEXT;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_old_data IS 'Deletes anomalies, RCAs, and annotations older than specified retention period (default: 15 days)';

-- View to check data age and size
CREATE OR REPLACE VIEW data_retention_status AS
SELECT
    'anomalies' AS table_name,
    COUNT(*) AS total_records,
    COUNT(*) FILTER (WHERE detected_at >= NOW() - INTERVAL '15 days') AS records_last_15_days,
    COUNT(*) FILTER (WHERE detected_at < NOW() - INTERVAL '15 days') AS records_older_than_15_days,
    MIN(detected_at) AS oldest_record,
    MAX(detected_at) AS newest_record,
    pg_size_pretty(pg_total_relation_size('anomalies')) AS table_size
FROM anomalies
UNION ALL
SELECT
    'rca_analyses' AS table_name,
    COUNT(*) AS total_records,
    COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '15 days') AS records_last_15_days,
    COUNT(*) FILTER (WHERE created_at < NOW() - INTERVAL '15 days') AS records_older_than_15_days,
    MIN(created_at) AS oldest_record,
    MAX(created_at) AS newest_record,
    pg_size_pretty(pg_total_relation_size('rca_analyses')) AS table_size
FROM rca_analyses
UNION ALL
SELECT
    'grafana_annotations' AS table_name,
    COUNT(*) AS total_records,
    COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '15 days') AS records_last_15_days,
    COUNT(*) FILTER (WHERE created_at < NOW() - INTERVAL '15 days') AS records_older_than_15_days,
    MIN(created_at) AS oldest_record,
    MAX(created_at) AS newest_record,
    pg_size_pretty(pg_total_relation_size('grafana_annotations')) AS table_size
FROM grafana_annotations
ORDER BY table_name;

COMMENT ON VIEW data_retention_status IS 'Shows data age distribution and identifies records eligible for cleanup';

-- Vacuum function
CREATE OR REPLACE FUNCTION vacuum_after_cleanup()
RETURNS VOID AS $$
BEGIN
    VACUUM ANALYZE anomalies;
    VACUUM ANALYZE rca_analyses;
    VACUUM ANALYZE grafana_annotations;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION vacuum_after_cleanup IS 'Runs VACUUM ANALYZE to reclaim disk space after cleanup';
