import json
import unittest

from differential_feedback.review_provenance import (
    build_review_provenance, validate_review_provenance,
)


class ReviewProvenanceTests(unittest.TestCase):
    def test_binds_manifest_worksheet_review_and_declared_type(self):
        review = (json.dumps({"reviewer": "Student reviewer", "instance_id": "one"})
                  + "\n" + json.dumps({"reviewer": "Student reviewer",
                                         "instance_id": "two"}) + "\n").encode()
        metadata = build_review_provenance("a" * 64, b"filled worksheet\n",
                                           review, "human")
        self.assertEqual(metadata["review_kind_declared"], "human")
        self.assertEqual(metadata["stage_order_evidence"], "not_verified_by_software")
        self.assertEqual(validate_review_provenance(metadata, "a" * 64, review), metadata)
        self.assertEqual(validate_review_provenance(metadata, "a" * 64, review,
                                                    b"filled worksheet\n"), metadata)
        with self.assertRaisesRegex(ValueError, "archived review worksheet differs"):
            validate_review_provenance(metadata, "a" * 64, review, b"changed worksheet")
        with self.assertRaisesRegex(ValueError, "differs from source-bound review"):
            validate_review_provenance(metadata, "b" * 64, review)
        with self.assertRaisesRegex(ValueError, "differs from source-bound review"):
            validate_review_provenance(metadata, "a" * 64, review + b"changed\n")
        with self.assertRaisesRegex(ValueError, "differs from source-bound review"):
            validate_review_provenance({**metadata, "review_kind_declared": "unverified"},
                                       "a" * 64, review)

    def test_mixed_reviewers_cannot_receive_one_provenance_record(self):
        review = (json.dumps({"reviewer": "Alice"}) + "\n"
                  + json.dumps({"reviewer": "Bob"}) + "\n").encode()
        with self.assertRaisesRegex(ValueError, "one reviewer"):
            build_review_provenance("a" * 64, b"worksheet", review, "ai")


if __name__ == "__main__":
    unittest.main()
