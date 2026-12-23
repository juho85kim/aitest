"""문제 3(PICKUP) ID 검사: 기능 · 테스트 ID의 형식, 중복, 매핑과 테스트 주석의 어긋남."""

from pathlib import Path

from django.test import SimpleTestCase

from catalog.tests import ids

HERE = Path(__file__).parent
FILES = [HERE / "test_3_features.py", HERE / "test_3_problem.py"]
DOMAIN = "PICKUP"


def existing(files):
    return [f for f in files if f.exists()]


class IdChecks(SimpleTestCase):
    def test_ids_have_valid_format(self):
        _, _, errors = ids.problems_in_ids(DOMAIN, existing(FILES))
        self.assertEqual(errors, [], "\n".join(errors))

    def test_ids_are_unique(self):
        errors = ids.problems_duplicates()
        self.assertEqual(errors, [], "\n".join(errors))

    def test_map_and_test_comments_agree(self):
        errors = ids.problems_mismatch(DOMAIN, existing(FILES))
        self.assertEqual(errors, [], "\n".join(errors))
