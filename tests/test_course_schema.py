import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CourseSchemaTest(unittest.TestCase):
    def test_install_uses_project_tables(self):
        schema = (ROOT / "schema.sql").read_text(encoding="utf8").strip()
        self.assertIn(schema, (ROOT / "course_db/init.sql").read_text(encoding="utf8"))
        self.assertEqual(schema.count("FOREIGN KEY"), 7)

    def test_contact_is_optional_and_updatable(self):
        self.assertIn("contact_info VARCHAR(120) NULL", (ROOT / "schema.sql").read_text())
        grants = (ROOT / "course_db/grants.sql").read_text()
        self.assertRegex(grants, r"UPDATE \([^)]*contact_info[^)]*\) ON campus_course_demo\.found_items")
        self.assertNotIn("GRANT ALL", grants)
