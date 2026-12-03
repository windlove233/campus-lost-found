import hashlib
from secrets import token_bytes

from database import connect_db


def create_report(author_id, description, lost_on, lost_area, embedding):
    with connect_db() as connection, connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO lost_reports
                (author_id, tracking_token_hash, description, lost_on, lost_area,
                 text_embedding, ranker_version)
            VALUES (%s, %s, %s, %s, %s, %s, 'clip-cosine-v1')
        """, (author_id, hashlib.sha256(token_bytes(32)).digest(),
              description, lost_on, lost_area, embedding))
        report_id = cursor.lastrowid
        connection.commit()
    return report_id


def list_reports(author_id):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        cursor.execute("""
            SELECT id, description, lost_on, lost_area, text_embedding, closed_at
            FROM lost_reports WHERE author_id = %s
            ORDER BY closed_at IS NOT NULL, id DESC
        """, (author_id,))
        return cursor.fetchall()


def get_report(cursor, report_id, author_id, *, lock=False):
    sql = """
        SELECT id, description, lost_on, lost_area, text_embedding, closed_at
        FROM lost_reports WHERE id = %s AND author_id = %s
    """
    cursor.execute(sql + (" FOR UPDATE" if lock else ""), (report_id, author_id))
    return cursor.fetchone()


def edit_report(report_id, author_id, description, lost_on, lost_area, embedding):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        report = get_report(cursor, report_id, author_id, lock=True)
        if report is None:
            raise LookupError
        if report["closed_at"]:
            raise ValueError
        if (description, lost_on, lost_area) != (
            report["description"], report["lost_on"], report["lost_area"],
        ):
            cursor.execute("""
                UPDATE lost_reports
                SET description = %s, lost_on = %s, lost_area = %s, text_embedding = %s
                WHERE id = %s AND author_id = %s
            """, (description, lost_on, lost_area, embedding, report_id, author_id))
            cursor.execute("DELETE FROM match_notifications WHERE lost_report_id = %s", (report_id,))
        connection.commit()


def close_report(report_id, author_id):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        if get_report(cursor, report_id, author_id, lock=True) is None:
            raise LookupError
        cursor.execute("""
            UPDATE lost_reports SET closed_at = CURRENT_TIMESTAMP
            WHERE id = %s AND author_id = %s AND closed_at IS NULL
        """, (report_id, author_id))
        connection.commit()
