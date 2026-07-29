--
-- Database Cleanup and Retention Policy
-- Automatically deletes data older than 15 days
--
-- Purpose: Prevents database growth in development environment
-- Retention: 15 days (configurable)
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
    -- Calculate cutoff date
    v_cutoff_date := NOW() - (retention_days || ' days')::INTERVAL;

    RAISE NOTICE 'Cleaning up data older than % (before %)', retention_days || ' days', v_cutoff_date;

    -- Delete old RCA analyses (will cascade to annotations due to FK)
    -- Note: We delete RCAs first because they reference anomalies
    DELETE FROM rca_analyses
    WHERE created_at < v_cutoff_date;

    GET DIAGNOSTICS v_deleted_rcas = ROW_COUNT;

    -- Delete old Grafana annotations (orphaned ones, if any)
    DELETE FROM grafana_annotations
    WHERE created_at < v_cutoff_date;

    GET DIAGNOSTICS v_deleted_annotations = ROW_COUNT;

    -- Delete old anomalies (this will cascade delete related RCAs and annotations)
    DELETE FROM anomalies
    WHERE detected_at < v_cutoff_date;

    GET DIAGNOSTICS v_deleted_anomalies = ROW_COUNT;

    RAISE NOTICE 'Cleanup complete: % anomalies, % RCAs, % annotations deleted',
                 v_deleted_anomalies, v_deleted_rcas, v_deleted_annotations;

    -- Return results
    deleted_anomalies := v_deleted_anomalies;
    deleted_rcas := v_deleted_rcas;
    deleted_annotations := v_deleted_annotations;

    RETURN NEXT;
END;
$$ LANGUAGE plpgsql;

-- Add comment
COMMENT ON FUNCTION cleanup_old_data IS 'Deletes anomalies, RCAs, and annotations older than specified retention period (default: 15 days)';


--
-- Scheduled Cleanup using pg_cron (if available)
-- Note: pg_cron extension must be installed separately
--

-- To enable automated cleanup (requires pg_cron extension):
-- CREATE EXTENSION IF NOT EXISTS pg_cron;
--
-- Schedule daily cleanup at 2 AM
-- SELECT cron.schedule('cleanup-old-data', '0 2 * * *', 'SELECT cleanup_old_data(15)');


--
-- Manual Cleanup Examples
--

-- Clean up data older than 15 days (default)
-- SELECT * FROM cleanup_old_data();

-- Clean up data older than 7 days
-- SELECT * FROM cleanup_old_data(7);

-- Clean up data older than 30 days
-- SELECT * FROM cleanup_old_data(30);


--
-- View to check data age and size
--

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


--
-- Vacuum and Analyze after cleanup (to reclaim space)
--

CREATE OR REPLACE FUNCTION vacuum_after_cleanup()
RETURNS VOID AS $$
BEGIN
    RAISE NOTICE 'Running VACUUM ANALYZE to reclaim space...';

    VACUUM ANALYZE anomalies;
    VACUUM ANALYZE rca_analyses;
    VACUUM ANALYZE grafana_annotations;

    RAISE NOTICE 'VACUUM ANALYZE complete';
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION vacuum_after_cleanup IS 'Runs VACUUM ANALYZE on all tables to reclaim disk space after cleanup';
