import math
import unittest
from build import HERE, trie
from score import load_bound, score, score_path


class PathTests(unittest.TestCase):
    def test_prefix_refusal(self):
        with self.assertRaisesRegex(ValueError,"prefix"):
            trie([("true","yes\n",[1],True),("false","no\n",[1,2],True)])

    def test_decomposition_and_other(self):
        tree = trie([("true","true\n",[1,2],True),("true","True\n",[1,3],False),
                     ("false","false\n",[4],True),("unknown","unknown\n",[5],True)])
        result = score_path(tree, list(map(math.log,(.5,.3,.1,.1,.1))), "true")
        self.assertAlmostEqual(result["gold_class_mass"], .2)
        self.assertAlmostEqual(result["other_mass"], .6)
        self.assertAlmostEqual(result["canonical_full_nll"],
                               result["candidate_class_nll"]+result["canonical_surface_given_class_nll"])
        with self.assertRaisesRegex(ValueError,"sibling"):
            score_path(tree,[0.,0.,0.,0.,0.],"true")

    def test_bound_full_panel_and_missing_row(self):
        m, trees, prompts, _ = load_bound(HERE/"data")
        bind = {"tree_sha256":m["files"]["trees.json"],"tokenizer_sha256":m["tokenizer_sha256"],
                "prompts_sha256":m["files"]["prompts.jsonl.gz"],"prompt_protocol":m["prompt_protocol"]}
        receipt = {"binding":bind, "rows":[
            {"id":r["id"], "prompt_token_sha256":r["prompt_token_sha256"],
             "edge_logp":[-8]*(len(trees[r["language"]])-1)} for r in prompts.values()]}
        report = score(HERE/"data",receipt)
        self.assertEqual(report["metrics"]["all"]["rows"],1728)
        self.assertEqual(report["triplets"],576)
        self.assertGreater(report["metrics"]["all"]["other_mass"],.9)
        receipt["rows"].pop()
        with self.assertRaisesRegex(ValueError,"exactly one row"):
            score(HERE/"data",receipt)


if __name__ == "__main__":
    unittest.main()
