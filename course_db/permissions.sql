GRANT UPDATE (found_on, found_area, pickup_area, contact_info, photo_name, photo_clues, image_embedding)
ON campus_lost_found.found_items TO 'campus_app'@'localhost';
GRANT DELETE ON campus_lost_found.lost_reports TO 'campus_app'@'localhost';
