from collections import defaultdict
from contextlib import contextmanager

import numpy as np
from mysql.connector import OperationalError

from database import connect_db, list_found_candidates
from image_search import build_vector_candidate_features

ALERT_VERSION = "clip-cosine-best-v1"


@contextmanager
def matching_write():
    # Serialize baseline changes with uploads. Closing the session releases the named lock.
    with connect_db() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT GET_LOCK(CONCAT(DATABASE(), '.match_baselines'), 10)")
            if cursor.fetchone()[0] != 1:
                raise OperationalError("无法取得匹配写入锁")
        yield connection
        connection.commit()


def match_report(report, items, min_cosine):
    vector = np.frombuffer(report["text_embedding"], dtype="<f4")
    matches = build_vector_candidate_features(
        vector, items, lost_on=report["lost_on"], lost_area=report["lost_area"],
    )
    candidates = [
        (item, features.cosine_similarity)
        for item, features in matches if features.cosine_similarity > min_cosine
    ]
    return sorted(candidates, key=lambda candidate: candidate[1], reverse=True)


def get_unread_alerts(author_id, min_cosine):
    with connect_db() as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT n.lost_report_id, n.found_item_id
            FROM match_notifications AS n
            JOIN lost_reports AS r ON r.id = n.lost_report_id
            JOIN found_items AS f ON f.id = n.found_item_id
            WHERE r.author_id = %s AND r.closed_at IS NULL
                AND f.deleted_at IS NULL AND n.ranker_version = %s
                AND n.read_at IS NULL AND n.score > %s
        """, (author_id, ALERT_VERSION, min_cosine))
        unread = defaultdict(set)
        for report_id, item_id in cursor:
            unread[report_id].add(item_id)
        return unread


def mark_clue_seen(cursor, report_id, item_id):
    cursor.execute("""
        UPDATE match_notifications SET read_at = CURRENT_TIMESTAMP
        WHERE lost_report_id = %s AND found_item_id = %s
            AND ranker_version = %s AND read_at IS NULL
    """, (report_id, item_id, ALERT_VERSION))


def best_candidate(report, items):
    matches = match_report(report, items, float("-inf"))
    if matches:
        item, score = matches[0]
        return item["id"], score
    return None, None


def alert_matching_reports(cursor, item, min_cosine):
    cursor.execute("""
        SELECT id, lost_on, lost_area, text_embedding, best_found_item_id, best_score, ranker_version
        FROM lost_reports
        WHERE closed_at IS NULL AND author_id IS NOT NULL
        FOR UPDATE
    """)
    reports = cursor.fetchall()
    existing_items = (
        list_found_candidates(cursor, exclude_item_id=item["id"])
        if any(report["ranker_version"] != ALERT_VERSION for report in reports)
        else []
    )
    for report in reports:
        legacy = report["ranker_version"] != ALERT_VERSION
        best_id, best_score = (
            best_candidate(report, existing_items) if legacy
            else (report["best_found_item_id"], report["best_score"])
        )
        _, score = best_candidate(report, [item])
        improves = score is not None and (best_score is None or score > best_score)
        if improves:
            best_id, best_score = item["id"], score
            if score > min_cosine:
                cursor.execute("""
                    INSERT INTO match_notifications (lost_report_id, found_item_id, score, ranker_version)
                    VALUES (%s, %s, %s, %s)
                """, (report["id"], best_id, score, ALERT_VERSION))
        if legacy or improves:
            cursor.execute("""
                UPDATE lost_reports SET best_found_item_id = %s, best_score = %s, ranker_version = %s
                WHERE id = %s
            """, (best_id, best_score, ALERT_VERSION, report["id"]))


def remove_item_from_matches(cursor, item_id):
    cursor.execute("""
        SELECT id, lost_on, lost_area, text_embedding FROM lost_reports
        WHERE best_found_item_id = %s AND closed_at IS NULL
            AND author_id IS NOT NULL AND ranker_version = %s
        FOR UPDATE
    """, (item_id, ALERT_VERSION))
    reports = cursor.fetchall()
    if reports:
        candidates = list_found_candidates(cursor, exclude_item_id=item_id)
        for report in reports:
            best_id, score = best_candidate(report, candidates)
            cursor.execute("""
                UPDATE lost_reports SET best_found_item_id = %s, best_score = %s WHERE id = %s
            """, (best_id, score, report["id"]))
    cursor.execute("DELETE FROM match_notifications WHERE found_item_id = %s", (item_id,))
