"""scripts/measure_agents.py reads Claude Code's stream-json output and scores the answer (no chat is run here)."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("measure_agents", ROOT / "scripts" / "measure_agents.py")
measure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(measure)


def assistant(msg_id: str, usage: dict, *blocks: dict) -> dict:
    return {"type": "assistant", "message": {"id": msg_id, "usage": usage, "content": list(blocks)}}


class ParseAndScoreTests(unittest.TestCase):
    def write_run(self, workdir: Path, answer: str, tools=("Read", "mcp__bitabu__stale_tasks")) -> Path:
        events = [
            {"type": "system", "subtype": "init", "tools": list(tools)},
            assistant("m1", {"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 0},
                      {"type": "tool_use", "name": "mcp__bitabu__stale_tasks", "input": {}}),
            # the same API response again, with its second block: counted once
            assistant("m1", {"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 0},
                      {"type": "text", "text": "…"}),
            assistant("m2", {"input_tokens": 5, "cache_creation_input_tokens": 200, "cache_read_input_tokens": 1000},
                      {"type": "text", "text": "done"}),
            {"type": "result", "num_turns": 2, "result": answer, "total_cost_usd": 0.12,
             "usage": {"output_tokens": 300}},
            {"type": "measure_meta", "question": "stale-tasks", "variant": "bitabu", "run": 1, "seconds": 12.5,
             "exit": 0, "tracked_files_changed": False, "stderr": ""},
        ]
        path = workdir / "stale-tasks-bitabu-1.jsonl"
        path.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
        return path

    def test_tokens_turns_and_tools_come_from_the_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            row = measure.parse_run(self.write_run(workdir, f"Read {workdir}/x\nTASKS: 1.1, 2.2, 4.1"), workdir)
        self.assertEqual((row["turns"], row["api_calls"]), (2, 2))
        self.assertEqual(row["processed_input"], 1010 + 1205)
        self.assertEqual(row["final_context"], 1205)
        self.assertEqual(row["tool_calls"], ["mcp__bitabu__stale_tasks"])
        self.assertTrue(row["bitabu_tools_loaded"])
        self.assertEqual(row["named"], ["1.1", "2.2", "4.1"])
        self.assertNotIn(str(workdir), row["answer"])     # local paths stay out of the published data

    def test_recall_and_precision_against_the_hand_made_list(self):
        q = measure.load_expected()["questions"]["stale-tasks"]
        row = {"named": ["1.1", "2.2", "4.1", "9.2"]}
        s = measure.score(row, q)
        self.assertAlmostEqual(s["recall"], 2 / 10)
        self.assertAlmostEqual(s["precision"], 3 / 4)       # 9.2 is accepted, 4.1 is not stale
        self.assertEqual(s["wrong"], ["api-call-action/4.1"])

    def test_the_expected_lists_name_real_tasks(self):
        exp = measure.load_expected()
        for q in exp["questions"].values():
            self.assertTrue(q["expected"])
            self.assertIn("TASKS:", q["text"])
            self.assertFalse(set(q["expected"]) & set(q.get("optional", [])))


if __name__ == "__main__":
    unittest.main()
