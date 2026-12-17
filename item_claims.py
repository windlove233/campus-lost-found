from database import connect_db
from lost_matches import matching_write, remove_item_from_matches


def get_item(item_id: int, viewer_id: int | None):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        cursor.execute("""
            SELECT f.id, f.description, f.found_on, f.found_area, f.pickup_area, f.author_id,
                   CASE WHEN %s IS NOT NULL THEN f.contact_info END AS contact_info,
                   (NULLIF(f.contact_info, '') IS NOT NULL) AS has_contact,
                   a.nickname AS author_nickname, mine.status AS my_status, mine.handoff_note,
                   EXISTS(SELECT 1 FROM item_claims AS reports
                          WHERE reports.found_item_id = f.id AND reports.status = 'completed') AS has_feedback
            FROM found_items AS f
            LEFT JOIN student_accounts AS a ON a.id = f.author_id
            LEFT JOIN item_claims AS mine ON mine.found_item_id = f.id AND mine.claimant_id = %s
            WHERE f.id = %s AND f.deleted_at IS NULL
        """, (viewer_id, viewer_id, item_id))
        return cursor.fetchone()


def list_my_items(user_id: int):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        cursor.execute("""
            SELECT f.id, f.description,
                   EXISTS(SELECT 1 FROM item_claims AS c
                          WHERE c.found_item_id = f.id AND c.status = 'completed') AS has_feedback
            FROM found_items AS f
            WHERE f.author_id = %s AND f.deleted_at IS NULL
            ORDER BY f.id DESC
        """, (user_id,))
        owned = cursor.fetchall()
        cursor.execute("""
            SELECT f.id, f.description
            FROM item_claims AS c
            JOIN found_items AS f ON f.id = c.found_item_id
            WHERE c.claimant_id = %s AND c.status = 'completed' AND f.deleted_at IS NULL
            ORDER BY c.id DESC
        """, (user_id,))
        return owned, cursor.fetchall()


def confirm_recovery(item_id: int, user_id: int):
    with connect_db() as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT author_id FROM found_items
            WHERE id = %s AND deleted_at IS NULL FOR UPDATE
        """, (item_id,))
        item = cursor.fetchone()
        if item is None:
            raise LookupError("找不到这条招领。")
        if item[0] == user_id:
            raise PermissionError("发布本人不能替失主确认找回。")
        # The unique key makes repeated confirmation idempotent per person.
        cursor.execute("""
            INSERT INTO item_claims (found_item_id, claimant_id, proof, status)
            VALUES (%s, %s, '', 'completed')
            ON DUPLICATE KEY UPDATE status = 'completed'
        """, (item_id, user_id))
        connection.commit()


def delete_owned_item(item_id: int, user_id: int):
    with matching_write() as connection, connection.cursor(dictionary=True) as cursor:
        cursor.execute("""
            SELECT deleted_at FROM found_items WHERE id = %s AND author_id = %s FOR UPDATE
        """, (item_id, user_id))
        item = cursor.fetchone()
        if item is None:
            raise LookupError
        if item["deleted_at"] is not None:
            return
        cursor.execute("""
            UPDATE found_items SET deleted_at = CURRENT_TIMESTAMP
            WHERE id = %s AND author_id = %s
        """, (item_id, user_id))
        remove_item_from_matches(cursor, item_id)
