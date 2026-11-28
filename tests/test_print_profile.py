from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from seriemacv.career import CareerDocument
from seriemacv.print_profiles import PrintProfile, item_key, load_print_profile
from seriemacv.renderer import is_resume_current, render_html, write_resume


class PrintProfileTests(TestCase):
    def test_profile_selects_and_orders_content_without_changing_career(self):
        career = CareerDocument.model_validate(
            {
                "schema_version": 1,
                "profile": {"name": "Example", "title": "Engineer"},
                "experience": [
                    {
                        "id": "role",
                        "company": "Example",
                        "title": "Engineer",
                        "start_date": "2024-01",
                        "bullets": [
                            "First responsibility",
                            "Excluded",
                            "Second responsibility",
                        ],
                        "highlights": ["Result one", "Result two", "Excluded result"],
                    }
                ],
            }
        )
        profile = PrintProfile.model_validate(
            {
                "schema_version": 1,
                "competencies_title": "Core competencies",
                "competencies": [{"label": "Main", "text": "Engineering"}],
                "technical_title": "Technical skills",
                "technical_groups": [
                    {
                        "title": "Specializations",
                        "entries": [{"label": "Databases", "text": "Query planning"}],
                    }
                ],
                "continuation": "continued",
                "experience": [
                    {
                        "id": "role",
                        "bullets": [
                            item_key("Second responsibility"),
                            item_key("First responsibility"),
                        ],
                        "highlights": [item_key("Result two"), item_key("Result one")],
                        "continue_after": 1,
                    }
                ],
            }
        )
        rendered = render_html(career, "en", print_profile=profile)
        positions = [
            rendered.index(fragment)
            for fragment in (
                "Core competencies",
                "Result two",
                "Result one",
                "Second responsibility",
                "(continued)",
                "First responsibility",
                "Query planning",
            )
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("Excluded", rendered)
        self.assertEqual(rendered.count("Result two"), 1)
        self.assertIn("Excluded", render_html(career, "en"))
        self.assertEqual(
            career.experience[0].highlights,
            ["Result one", "Result two", "Excluded result"],
        )
        with TemporaryDirectory() as temporary:
            path = Path(temporary)
            profile_path = path / "resume/profiles/general/en.yml"
            profile_path.parent.mkdir(parents=True)
            profile_path.write_text(profile.model_dump_json(), encoding="utf-8")
            self.assertEqual(load_print_profile(path, "general", "en"), profile)
            self.assertIsNone(load_print_profile(path, None, "en"))

            class CapturePdf:
                def render(self, html: str) -> bytes:
                    self.html = html
                    return b"%PDF-test"

            renderer = CapturePdf()
            write_resume(path, career, "en", "pdf", renderer, print_profile=profile)
            self.assertEqual(renderer.html, rendered)
            self.assertTrue(
                is_resume_current(path, career, "en", "pdf", print_profile=profile)
            )
            self.assertFalse(is_resume_current(path, career, "en", "pdf"))
            modified = profile.model_copy(update={"continuation": "cont."})
            self.assertFalse(
                is_resume_current(path, career, "en", "pdf", print_profile=modified)
            )
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            career.experience[0].bullets.remove("First responsibility")
            render_html(career, "en", print_profile=profile)
