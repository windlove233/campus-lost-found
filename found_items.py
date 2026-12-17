import json
import os
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps

from database import get_found_candidate, insert_found_item
from image_search import encode_image
from lost_matches import alert_matching_reports, matching_write, remove_item_from_matches
from photo_metadata import read_photo_metadata

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
if os.environ.get("CAMPUS_COURSE_DEMO") == "1":
    UPLOAD_DIR = UPLOAD_DIR / "course"


def publish_found_item(
    image: Image.Image, *, author_id: int, min_cosine: float, found_on=None, found_area=None, pickup_area=None,
):
    return save_found_item(image, author_id=author_id, min_cosine=min_cosine, found_on=found_on,
                           found_area=found_area, pickup_area=pickup_area)


def prepare_photo(image):
    metadata = read_photo_metadata(image)
    clean_image = ImageOps.exif_transpose(image).convert("RGB")
    embedding = encode_image(clean_image)

    UPLOAD_DIR.mkdir(exist_ok=True, parents=True)
    path = UPLOAD_DIR / f"{uuid4().hex}.jpg"

    with path.open("xb") as output:
        try:
            clean_image.save(output, format="JPEG", quality=90)
        except OSError:
            output.close()
            path.unlink(missing_ok=True)
            raise

    return path, metadata, embedding


def save_found_item(image, *, author_id, min_cosine, found_on, found_area, pickup_area, contact_info=None, item_id=None):
    if image is None and item_id is None:
        raise ValueError("发布招领需要照片")
    path, metadata, embedding = prepare_photo(image) if image is not None else (None, None, None)
    try:
        with matching_write() as connection, connection.cursor(dictionary=True) as cursor:
            if item_id is None:
                item_id = insert_found_item(
                    connection, path.name, asdict(metadata), embedding, author_id=author_id,
                    found_on=found_on, found_area=found_area, pickup_area=pickup_area, contact_info=contact_info,
                )
            else:
                cursor.execute("""
                    SELECT id FROM found_items
                    WHERE id = %s AND author_id = %s AND deleted_at IS NULL FOR UPDATE
                """, (item_id, author_id))
                if cursor.fetchone() is None:
                    raise LookupError
                cursor.execute("""
                    UPDATE found_items SET found_on=%s, found_area=%s, pickup_area=%s, contact_info=%s
                    WHERE id=%s AND author_id=%s
                """, (found_on, found_area, pickup_area, contact_info, item_id, author_id))
                if path:
                    # Rebuild the baseline without the previous image before scoring its replacement.
                    remove_item_from_matches(cursor, item_id)
                    cursor.execute("""
                        UPDATE found_items SET photo_name=%s, photo_clues=%s, image_embedding=%s
                        WHERE id=%s AND author_id=%s
                    """, (path.name, json.dumps(asdict(metadata)), embedding, item_id, author_id))
            if path:
                alert_matching_reports(cursor, get_found_candidate(cursor, item_id), min_cosine)
    except Exception:
        if path:
            path.unlink(missing_ok=True)
        raise
    return item_id, metadata
