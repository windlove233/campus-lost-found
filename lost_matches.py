from collections import defaultdict

import numpy as np

from database import connect_db
from image_search import build_vector_candidate_features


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


def get_seen_clues(author_id):
    with connect_db() as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT n.lost_report_id, n.found_item_id
            FROM match_notifications AS n
            JOIN lost_reports AS r ON r.id = n.lost_report_id
            WHERE r.author_id = %s AND r.closed_at IS NULL AND n.read_at IS NOT NULL
        """, (author_id,))
        seen = defaultdict(set)
        for report_id, item_id in cursor:
            seen[report_id].add(item_id)
        return seen


def mark_clue_seen(cursor, report_id, item_id, score):
    cursor.execute("""
        INSERT INTO match_notifications
            (lost_report_id, found_item_id, score, ranker_version, read_at)
        VALUES (%s, %s, %s, 'clip-cosine-v1', CURRENT_TIMESTAMP)
        ON DUPLICATE KEY UPDATE read_at = COALESCE(read_at, CURRENT_TIMESTAMP)
    """, (report_id, item_id, score))
