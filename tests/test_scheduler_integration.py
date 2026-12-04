"""Exercise routing, feedback scheduling, and patch verification together."""

from functools import partial
import json
import unittest
from unittest.mock import Mock

from examples.pagination.demo import FIXTURE, load_task, pagination_verifier
from hybrid_inference.contracts import Feedback, ModelReply
from hybrid_inference.core import CodingTaskRouter, run_task


class SchedulerIntegrationTests(unittest.TestCase):
    def test_replay_traces_and_actual_verifier_feedback(self):
        task = load_task()
        partial_patch = (FIXTURE / "partial.patch").read_text(encoding="utf-8")
        complete_patch = (FIXTURE / "complete.patch").read_text(encoding="utf-8")

        for scenario, strong_patch, trace_name, expected_status in (
            ("success", complete_patch, "expected_trace.json", "passed"),
            ("strong-failure", partial_patch, "expected_stop_trace.json", "failed"),
        ):
            with self.subTest(scenario=scenario):
                fast = Mock(return_value=ModelReply("fixture-fast", partial_patch, "stop"))
                strong = Mock(return_value=ModelReply("fixture-strong", strong_patch, "stop"))

                run = run_task(
                    task,
                    router=CodingTaskRouter(0.7),
                    models={"fast": fast, "strong": strong},
                    verify=partial(pagination_verifier, task),
                )

                trace = {
                    "initial_role": run.route.model,
                    "status": run.status,
                    "attempts": [
                        {
                            "role": attempt.role,
                            "check_code": attempt.check.code if attempt.check else None,
                            "decision": attempt.decision,
                            "reason": attempt.reason,
                        }
                        for attempt in run.attempts
                    ],
                }
                expected = json.loads((FIXTURE / trace_name).read_text(encoding="utf-8"))
                self.assertEqual(trace, expected)
                self.assertEqual(run.status, expected_status)
                self.assertEqual(run.output, strong_patch if expected_status == "passed" else None)
                self.assertEqual(fast.call_count, 2)
                strong.assert_called_once()

                self.assertIsNone(fast.call_args_list[0].args[1])
                self.assertEqual(
                    fast.call_args_list[1].args[1],
                    Feedback(partial_patch, run.attempts[0].check),
                )
                self.assertEqual(
                    strong.call_args.args[1],
                    Feedback(partial_patch, run.attempts[1].check),
                )
                self.assertEqual(run.attempts[0].check.kind, "test_failed")
                self.assertEqual(run.attempts[1].check.kind, "test_failed")


if __name__ == "__main__":
    unittest.main()
