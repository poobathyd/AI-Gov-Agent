"""Offline tests: upsert keeps sibling responses; evidence stays on disk."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
import models
import persist


class UpsertTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()
        user = models.User(email="evidencetest@localhost.invalid", full_name="Test", password_hash="x")
        self.db.add(user)
        self.db.commit()
        a = models.Assessment(
            user_id=user.id, institution_name="Test College",
            profile={"sector": "Education", "focus_areas": ["All"]},
        )
        self.db.add(a)
        self.db.commit()
        self.aid = a.id

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_upsert_does_not_delete_other_responses(self):
        persist.upsert_response(self.db, self.aid, "GL-1", score=2, comment="first")
        persist.upsert_response(self.db, self.aid, "GL-2", score=4, comment="keep me")
        self.db.commit()

        persist.upsert_response(self.db, self.aid, "GL-1", score=3, comment="updated")
        self.db.commit()

        rows = {r.qid: r for r in self.db.query(models.Response).filter_by(assessment_id=self.aid).all()}
        self.assertEqual(set(rows), {"GL-1", "GL-2"})
        self.assertEqual(rows["GL-1"].score, 3)
        self.assertEqual(rows["GL-1"].comment, "updated")
        self.assertEqual(rows["GL-2"].score, 4)
        self.assertEqual(rows["GL-2"].comment, "keep me")
        self.assertIsNotNone(rows["GL-1"].answered_at)
        self.assertIsNotNone(rows["GL-2"].answered_at)

    def test_reanswer_keeps_row_and_refreshes_timestamp(self):
        first = persist.upsert_response(self.db, self.aid, "G-1", gate_result="Fail", comment="gap")
        self.db.commit()
        t1 = first.answered_at
        second = persist.upsert_response(
            self.db, self.aid, "G-1", gate_result="Pass", comment="now in place",
        )
        self.db.commit()
        rows = self.db.query(models.Response).filter_by(assessment_id=self.aid, qid="G-1").all()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].gate_result, "Pass")
        self.assertGreaterEqual(second.answered_at, t1)


class EvidenceFileTests(unittest.TestCase):
    def test_pdf_saved_under_assessment_dir_not_sqlite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(persist, "UPLOAD_ROOT", root):
                rel, original = persist.save_evidence_file(
                    7, "GL-1", "charter.pdf", b"%PDF-1.4 fake",
                )
            self.assertEqual(original, "charter.pdf")
            self.assertTrue((root / rel).is_file())
            self.assertEqual((root / rel).read_bytes()[:4], b"%PDF")
            self.assertIn("assessments/7/", rel)

    def test_rejects_oversize_and_non_image_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(persist, "UPLOAD_ROOT", Path(tmp)):
                with self.assertRaises(ValueError):
                    persist.save_evidence_file(1, "GL-1", "x.exe", b"MZ")
                with self.assertRaises(ValueError):
                    persist.save_evidence_file(
                        1, "GL-1", "big.pdf", b"%PDF" + b"x" * (persist.MAX_EVIDENCE_BYTES + 1),
                    )


if __name__ == "__main__":
    unittest.main()
