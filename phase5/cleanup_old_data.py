"""
Database Cleanup Script
========================

Automatically removes anomaly data older than 15 days from PostgreSQL.

Usage:
    python -m phase5.cleanup_old_data           # Clean up data older than 15 days
    python -m phase5.cleanup_old_data --days 7  # Clean up data older than 7 days
    python -m phase5.cleanup_old_data --dry-run # Preview what would be deleted

Author: Research Student (BITS Pilani)
Date: July 6, 2026
Phase: 5 - Database Maintenance
"""

import os
import sys
import argparse
import psycopg2
from datetime import datetime, timedelta

# Database connection
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://grafana:grafana_rca_2025@localhost:5432/anomaly_rca"
)


def get_db_connection():
    """Get PostgreSQL database connection"""
    return psycopg2.connect(DATABASE_URL)


def check_retention_status(conn):
    """
    Check current data retention status

    Returns:
        List of tuples with table stats
    """
    cur = conn.cursor()

    cur.execute("""
        SELECT * FROM data_retention_status
        ORDER BY table_name
    """)

    results = cur.fetchall()
    cur.close()

    return results


def cleanup_old_data(conn, retention_days: int = 15, dry_run: bool = False):
    """
    Delete data older than retention_days

    Args:
        conn: Database connection
        retention_days: Number of days to retain (default: 15)
        dry_run: If True, only preview what would be deleted

    Returns:
        Tuple of (deleted_anomalies, deleted_rcas, deleted_annotations)
    """
    cur = conn.cursor()

    cutoff_date = datetime.now() - timedelta(days=retention_days)

    print(f"\n{'=' * 70}")
    print(f"Database Cleanup - {'DRY RUN' if dry_run else 'LIVE'}")
    print(f"{'=' * 70}")
    print(f"Retention period: {retention_days} days")
    print(f"Cutoff date: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Data older than this will be {'previewed' if dry_run else 'deleted'}")
    print(f"{'=' * 70}\n")

    if dry_run:
        # Preview what would be deleted
        print("Preview of data to be deleted:\n")

        # Count anomalies
        cur.execute("""
            SELECT COUNT(*) FROM anomalies
            WHERE detected_at < %s
        """, (cutoff_date,))
        anomaly_count = cur.fetchone()[0]

        # Count RCAs
        cur.execute("""
            SELECT COUNT(*) FROM rca_analyses
            WHERE created_at < %s
        """, (cutoff_date,))
        rca_count = cur.fetchone()[0]

        # Count annotations
        cur.execute("""
            SELECT COUNT(*) FROM grafana_annotations
            WHERE created_at < %s
        """, (cutoff_date,))
        annotation_count = cur.fetchone()[0]

        print(f"  Anomalies to delete: {anomaly_count}")
        print(f"  RCAs to delete: {rca_count}")
        print(f"  Annotations to delete: {annotation_count}")
        print()

        if anomaly_count == 0 and rca_count == 0 and annotation_count == 0:
            print("✓ No old data to clean up!")
        else:
            print(f"Total records to delete: {anomaly_count + rca_count + annotation_count}")
            print(f"\nTo perform actual cleanup, run without --dry-run flag")

        cur.close()
        return (anomaly_count, rca_count, annotation_count)

    else:
        # Perform actual cleanup
        print("Performing cleanup...\n")

        # Call the cleanup function
        cur.execute("SELECT * FROM cleanup_old_data(%s)", (retention_days,))
        result = cur.fetchone()

        deleted_anomalies = result[0]
        deleted_rcas = result[1]
        deleted_annotations = result[2]

        conn.commit()

        print(f"✓ Deleted {deleted_anomalies} anomalies")
        print(f"✓ Deleted {deleted_rcas} RCAs")
        print(f"✓ Deleted {deleted_annotations} annotations")
        print(f"\nTotal deleted: {deleted_anomalies + deleted_rcas + deleted_annotations} records")

        # Vacuum to reclaim space
        print("\nReclaiming disk space...")
        cur.execute("SELECT vacuum_after_cleanup()")
        conn.commit()
        print("✓ Space reclaimed")

        cur.close()
        return (deleted_anomalies, deleted_rcas, deleted_annotations)


def display_retention_status(conn):
    """Display current retention status"""
    print(f"\n{'=' * 70}")
    print("Current Data Retention Status")
    print(f"{'=' * 70}\n")

    status = check_retention_status(conn)

    for row in status:
        table_name, total, recent, old, oldest, newest, size = row

        print(f"Table: {table_name}")
        print(f"  Total records: {total}")
        print(f"  Last 15 days: {recent}")
        print(f"  Older than 15 days: {old}")
        if oldest:
            print(f"  Oldest record: {oldest.strftime('%Y-%m-%d %H:%M:%S')}")
        if newest:
            print(f"  Newest record: {newest.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Table size: {size}")
        print()


def initialize_cleanup_functions(conn):
    """
    Initialize cleanup functions in the database

    Runs the database_cleanup.sql script
    """
    import os.path

    script_path = os.path.join(
        os.path.dirname(__file__),
        'database_cleanup.sql'
    )

    if not os.path.exists(script_path):
        print(f"⚠ Warning: Cleanup SQL script not found at {script_path}")
        return False

    print(f"Initializing cleanup functions from {script_path}...")

    with open(script_path, 'r') as f:
        sql = f.read()

    cur = conn.cursor()
    cur.execute(sql)
    conn.commit()
    cur.close()

    print("✓ Cleanup functions initialized")
    return True


def main():
    """Main execution"""
    parser = argparse.ArgumentParser(
        description="Clean up old anomaly data from PostgreSQL"
    )
    parser.add_argument(
        '--days',
        type=int,
        default=15,
        help='Retention period in days (default: 15)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview what would be deleted without actually deleting'
    )
    parser.add_argument(
        '--status',
        action='store_true',
        help='Show current retention status only (no cleanup)'
    )
    parser.add_argument(
        '--init',
        action='store_true',
        help='Initialize cleanup functions in database'
    )

    args = parser.parse_args()

    try:
        # Connect to database
        print(f"\nConnecting to database...")
        conn = get_db_connection()
        print("✓ Connected to PostgreSQL")

        # Initialize cleanup functions if requested
        if args.init:
            initialize_cleanup_functions(conn)
            conn.close()
            return

        # Show status if requested
        if args.status:
            display_retention_status(conn)
            conn.close()
            return

        # Show current status
        display_retention_status(conn)

        # Perform cleanup
        cleanup_old_data(conn, retention_days=args.days, dry_run=args.dry_run)

        # Show status after cleanup
        if not args.dry_run:
            print()
            display_retention_status(conn)

        conn.close()

        print(f"\n{'=' * 70}")
        print("✅ Cleanup Complete!")
        print(f"{'=' * 70}\n")

    except psycopg2.Error as e:
        print(f"\n❌ Database error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
