import unittest

from differential_feedback.study_analysis import summarize_attempt_categories


def execution(name, outcome, exit_code, stderr=""):
    return {"name": name, "outcome": outcome, "exit_code": exit_code,
            "stderr": stderr, "duration_seconds": 0.1}


class StudyAnalysisTests(unittest.TestCase):
    def test_counts_attempts_separately_from_issue_results(self):
        static = {"analysis": {"candidate": {"target_test": "invalid"},
                                "error": "candidate failed local static validation"}}
        baseline = {"status": "accepted_on_buggy_revision", "attempts": [
            static,
            {"analysis": {"candidate": {"target_test": "test"}, "error": None},
             "execution": execution("target", "failed", 1)},
        ]}
        pair = {"status": "revision_limit_reached", "attempts": [
            {"analysis": {"candidate": {"target_test": "test"}, "error": None},
             "observation": {"target": execution("target", "passed", 0),
                             "control": execution("control", "failed", 1)}},
        ]}
        reported = summarize_attempt_categories({"baseline": [baseline],
                                                 "differential": [pair]})
        self.assertEqual(reported["baseline"]["issues"], 1)
        self.assertEqual(reported["baseline"]["attempts"], 2)
        self.assertEqual(reported["baseline"]["attempt_categories"],
                         {"buggy_target_failed": 1, "static_validation_rejected": 1})
        self.assertEqual(reported["differential"]["control_outcomes"], {"failed": 1})
        self.assertEqual(reported["differential"]["run_stop_reasons"],
                         {"revision_limit_reached": 1})


if __name__ == "__main__":
    unittest.main()
