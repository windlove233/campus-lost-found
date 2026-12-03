from database import connect_db


def get_item(item_id: int, viewer_id: int | None):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        cursor.execute("""
            SELECT f.id, f.description, f.found_on, f.found_area, f.pickup_area, f.author_id,
                   a.nickname AS author_nickname, mine.status AS my_status, mine.handoff_note,
                   EXISTS(SELECT 1 FROM item_claims AS reports
                          WHERE reports.found_item_id = f.id AND reports.status = 'completed') AS has_feedback
            FROM found_items AS f
            LEFT JOIN student_accounts AS a ON a.id = f.author_id
            LEFT JOIN item_claims AS mine ON mine.found_item_id = f.id AND mine.claimant_id = %s
            WHERE f.id = %s
        """, (viewer_id, item_id))
        return cursor.fetchone()


def list_my_items(user_id: int):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        cursor.execute("""
            SELECT f.id, f.description,
                   EXISTS(SELECT 1 FROM item_claims AS c
                          WHERE c.found_item_id = f.id AND c.status = 'completed') AS has_feedback
            FROM found_items AS f
            WHERE f.author_id = %s
            ORDER BY f.id DESC
        """, (user_id,))
        owned = cursor.fetchall()
        cursor.execute("""
            SELECT f.id, f.description
            FROM item_claims AS c
            JOIN found_items AS f ON f.id = c.found_item_id
            WHERE c.claimant_id = %s AND c.status = 'completed'
            ORDER BY c.id DESC
        """, (user_id,))
        return owned, cursor.fetchall()


def confirm_recovery(item_id: int, user_id: int):
    with connect_db() as connection, connection.cursor() as cursor:
        cursor.execute("SELECT author_id FROM found_items WHERE id = %s", (item_id,))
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
