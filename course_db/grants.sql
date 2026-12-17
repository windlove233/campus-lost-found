CREATE USER 'campus_course_app'@'localhost' IDENTIFIED BY RANDOM PASSWORD;
GRANT SELECT, UPDATE (nickname) ON campus_course_demo.student_accounts TO 'campus_course_app'@'localhost';
GRANT SELECT, INSERT, UPDATE (found_on, found_area, pickup_area, contact_info, deleted_at, photo_name, photo_clues, image_embedding) ON campus_course_demo.found_items TO 'campus_course_app'@'localhost';
GRANT SELECT, INSERT, UPDATE (status) ON campus_course_demo.item_claims TO 'campus_course_app'@'localhost';
GRANT SELECT, INSERT, DELETE, UPDATE (description, lost_on, lost_area, text_embedding, closed_at, best_found_item_id, best_score, ranker_version) ON campus_course_demo.lost_reports TO 'campus_course_app'@'localhost';
GRANT SELECT, INSERT, DELETE, UPDATE (read_at) ON campus_course_demo.match_notifications TO 'campus_course_app'@'localhost';
