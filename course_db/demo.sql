-- 课堂展示时只读。现有项目库演示时可将下一行改为 USE campus_lost_found;
USE campus_course_demo;
SHOW TABLES;
-- 发布自己的寻物后运行一次，选定编号。之后不要重设 @rid，方便对照修改和删除。
SET @rid = (SELECT MAX(r.id) FROM lost_reports r JOIN student_accounts a
            ON r.author_id=a.id WHERE a.student_no='880001');
SELECT @rid AS report_id;

-- 增、查、改、删后分别重新执行这一条
SELECT id,description,lost_area,lost_on,closed_at FROM lost_reports WHERE id=@rid;

-- 招领与发布者，保留没有作者的历史招领
SELECT f.id, a.nickname, f.found_area, f.pickup_area, f.deleted_at
FROM found_items f LEFT JOIN student_accounts a ON a.id=f.author_id ORDER BY f.id DESC;

-- 打开线索前后比较 read_at；删除寻物后再查一次
SELECT n.id, r.description, f.found_area, ROUND(n.score,4) AS score, n.read_at
FROM match_notifications n JOIN lost_reports r ON n.lost_report_id=r.id
JOIN found_items f ON n.found_item_id=f.id WHERE n.lost_report_id=@rid;
SELECT COUNT(*) AS remaining_alerts FROM match_notifications WHERE lost_report_id=@rid;

-- 对照统计页
SELECT TRIM(found_area) AS area, COUNT(*) AS total FROM found_items
WHERE deleted_at IS NULL AND TRIM(found_area) <> ''
GROUP BY TRIM(found_area) ORDER BY total DESC,area LIMIT 5;
SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL;
