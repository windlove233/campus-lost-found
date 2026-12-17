import hashlib
from secrets import token_bytes

from database import connect_db, list_found_candidates
from lost_matches import ALERT_VERSION, best_candidate, matching_write


def create_report(author_id, description, lost_on, lost_area, embedding):
    with matching_write() as connection, connection.cursor(dictionary=True) as cursor:
        report = {"text_embedding": embedding, "lost_on": lost_on, "lost_area": lost_area}
        best_id, best_score = best_candidate(report, list_found_candidates(cursor))
        cursor.execute("""
            INSERT INTO lost_reports
                (author_id, tracking_token_hash, description, lost_on, lost_area,
                 text_embedding, best_found_item_id, best_score, ranker_version)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (author_id, hashlib.sha256(token_bytes(32)).digest(),
              description, lost_on, lost_area, embedding, best_id, best_score, ALERT_VERSION))
        return cursor.lastrowid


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
    with matching_write() as connection, connection.cursor(dictionary=True) as cursor:
        report = get_report(cursor, report_id, author_id, lock=True)
        if report is None:
            raise LookupError
        if report["closed_at"]:
            raise ValueError
        cursor.execute("""
            UPDATE lost_reports
            SET description = %s, lost_on = %s, lost_area = %s, text_embedding = %s
            WHERE id = %s AND author_id = %s
        """, (description, lost_on, lost_area, embedding, report_id, author_id))
        if description != report["description"]:
            updated = {"text_embedding": embedding, "lost_on": lost_on, "lost_area": lost_area}
            best_id, best_score = best_candidate(updated, list_found_candidates(cursor))
            cursor.execute("""
                UPDATE lost_reports
                SET best_found_item_id = %s, best_score = %s, ranker_version = %s WHERE id = %s
            """, (best_id, best_score, ALERT_VERSION, report_id))
            cursor.execute("DELETE FROM match_notifications WHERE lost_report_id = %s", (report_id,))


def close_report(report_id, author_id):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        if get_report(cursor, report_id, author_id, lock=True) is None:
            raise LookupError
        cursor.execute("""
            UPDATE lost_reports SET closed_at = CURRENT_TIMESTAMP
            WHERE id = %s AND author_id = %s AND closed_at IS NULL
        """, (report_id, author_id))
        connection.commit()


def delete_report(report_id, author_id):
    with matching_write() as connection, connection.cursor(dictionary=True) as cursor:
        if get_report(cursor, report_id, author_id, lock=True) is None:
            raise LookupError
        cursor.execute("DELETE FROM match_notifications WHERE lost_report_id = %s", (report_id,))
        cursor.execute("DELETE FROM lost_reports WHERE id = %s AND author_id = %s",
                       (report_id, author_id))
