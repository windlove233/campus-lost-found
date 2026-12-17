import argparse
from getpass import getpass
import os
from pathlib import Path

import mysql.connector


def install_claims(connection):
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    tables = {
        "item_claims", "lost_reports", "match_notifications",
    }
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = 'found_items' AND COLUMN_NAME = 'pickup_area'
        """)
        if not cursor.fetchone()[0]:
            cursor.execute("""
                ALTER TABLE found_items
                ADD COLUMN pickup_area VARCHAR(100) NULL
            """)
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = 'found_items' AND COLUMN_NAME = 'deleted_at'
        """)
        if not cursor.fetchone()[0]:
            cursor.execute("ALTER TABLE found_items ADD COLUMN deleted_at TIMESTAMP NULL DEFAULT NULL")
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = 'found_items' AND COLUMN_NAME = 'contact_info'
        """)
        if not cursor.fetchone()[0]:
            cursor.execute("ALTER TABLE found_items ADD COLUMN contact_info VARCHAR(120) NULL AFTER pickup_area")
        cursor.execute("""
            GRANT SELECT, INSERT, UPDATE (deleted_at, photo_name, photo_clues, image_embedding, found_on, found_area, pickup_area, contact_info) ON campus_lost_found.found_items TO 'campus_app'@'localhost'
        """)
        for statement in schema.split(";"):
            if any(statement.lstrip().startswith(f"CREATE TABLE IF NOT EXISTS {table} (") for table in tables):
                cursor.execute(statement)
        cursor.execute("""
            GRANT SELECT, INSERT, UPDATE (status)
            ON campus_lost_found.item_claims TO 'campus_app'@'localhost'
        """)
        install_lost_reports(cursor)
    connection.commit()


def install_lost_reports(cursor):
    cursor.execute("""
        SELECT COUNT(*) FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'lost_reports' AND COLUMN_NAME = 'author_id'
    """)
    if not cursor.fetchone()[0]:
        cursor.execute("ALTER TABLE lost_reports ADD COLUMN author_id BIGINT UNSIGNED NULL")
    cursor.execute("""
        SELECT DATA_TYPE, CHARACTER_MAXIMUM_LENGTH FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'lost_reports' AND COLUMN_NAME = 'text_embedding'
    """)
    if cursor.fetchone() != ("varbinary", 2048):
        cursor.execute("ALTER TABLE lost_reports MODIFY COLUMN text_embedding VARBINARY(2048) NOT NULL")
    cursor.execute("""
        SELECT COUNT(*) FROM information_schema.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'lost_reports'
        AND COLUMN_NAME = 'author_id' AND REFERENCED_TABLE_NAME = 'student_accounts'
        AND REFERENCED_COLUMN_NAME = 'id'
    """)
    if not cursor.fetchone()[0]:
        cursor.execute("""
            ALTER TABLE lost_reports ADD CONSTRAINT fk_lost_author
            FOREIGN KEY (author_id) REFERENCES student_accounts (id)
        """)
    cursor.execute("""
        SELECT INDEX_NAME FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'match_notifications' AND NON_UNIQUE = 0
        GROUP BY INDEX_NAME
        HAVING GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX)
            IN ('lost_report_id,found_item_id', 'found_item_id,lost_report_id')
    """)
    if not cursor.fetchall():
        cursor.execute("""
            ALTER TABLE match_notifications
            ADD UNIQUE KEY uq_notification_pair (lost_report_id, found_item_id)
        """)
    cursor.execute("""
        GRANT SELECT, INSERT, DELETE, UPDATE (description, lost_on, lost_area, text_embedding, closed_at,
                                     best_found_item_id, best_score, ranker_version)
        ON campus_lost_found.lost_reports TO 'campus_app'@'localhost'
    """)
    cursor.execute("""
        GRANT SELECT, INSERT, DELETE, UPDATE (read_at)
        ON campus_lost_found.match_notifications TO 'campus_app'@'localhost'
    """)


def main():
    parser = argparse.ArgumentParser(description="为现有项目库启用寻物、招领和找回反馈")
    parser.add_argument("--user", default="root")
    parser.add_argument("--port", type=int, default=3306)
    args = parser.parse_args()
    password = os.environ.get("CAMPUS_DB_ADMIN_PASSWORD") or getpass("MySQL 管理账号密码：")
    try:
        with mysql.connector.connect(
            host="127.0.0.1", port=args.port, user=args.user, password=password,
            database="campus_lost_found", use_pure=True, connection_timeout=5,
        ) as connection:
            install_claims(connection)
    except mysql.connector.Error as error:
        parser.error(str(error))
    print("寻物、招领与找回反馈数据库已就绪。")


if __name__ == "__main__":
    main()
