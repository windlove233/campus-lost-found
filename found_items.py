from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from mysql.connector import Error
from PIL import Image, ImageOps

from database import get_found_candidate, insert_found_item
from image_search import encode_image
from lost_matches import alert_matching_reports, matching_write
from photo_metadata import read_photo_metadata

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"


def publish_found_item(
    image: Image.Image, *, author_id: int, min_cosine: float, found_on=None, found_area=None, pickup_area=None,
):
    metadata = read_photo_metadata(image)
    clean_image = ImageOps.exif_transpose(image).convert("RGB")
    embedding = encode_image(clean_image)

    UPLOAD_DIR.mkdir(exist_ok=True)
    path = UPLOAD_DIR / f"{uuid4().hex}.jpg"

    with path.open("xb") as output:
        try:
            clean_image.save(output, format="JPEG", quality=90)
        except OSError:
            output.close()
            path.unlink(missing_ok=True)
            raise

    try:
        with matching_write() as connection:
            item_id = insert_found_item(
                connection, path.name, asdict(metadata), embedding,
                author_id=author_id, found_on=found_on, found_area=found_area, pickup_area=pickup_area,
            )
            with connection.cursor(dictionary=True) as cursor:
                alert_matching_reports(cursor, get_found_candidate(cursor, item_id), min_cosine)
    except Error:
        path.unlink(missing_ok=True)
        raise

    return item_id, metadata
