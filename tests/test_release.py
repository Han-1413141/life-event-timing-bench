import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import bench


ROOT = Path(__file__).resolve().parents[1]


class ClockRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.people, cls.checked = bench.material()
        cls.labels = bench.references()
        cls.params = dict(fold="test", cohort="all", panel="unique", domain="all")

    def test_counts_and_group_disjointness(self):
        report = bench.inventory()
        self.assertEqual((report["original_shared_profiles"], report["original_people_in_shared_profiles"]), (28, 159))
        self.assertEqual(report["new_shared_profiles"], 0)
        self.assertEqual(json.loads(json.dumps(report)), bench.obj(ROOT / "reports/clock-v1.json"))
        for panel, counts in (("full", [72, 233]), ("unique", [25, 93])):
            a, b = (bench.select(self.people, self.checked, fold=f, panel=panel) for f in ("dev", "test"))
            self.assertEqual([len(a), len(b)], counts)
            self.assertTrue({bench.group(x) for x in a}.isdisjoint({bench.group(x) for x in b}))
            self.assertEqual({v["item"] for v in a + b},
                             {v["item"] for v in bench.select(self.people, self.checked, fold="all", panel=panel)})

    def test_subset_and_clock_dates(self):
        selected = bench.select(self.people, self.checked, fold="all", panel="full", cohort="verified")
        self.assertEqual({r["item"] for r in selected}, self.checked)
        self.assertEqual(len({bench.group(r) for r in selected}), 12)
        stable = bench.select(self.people, self.checked, fold="all", panel="full", cohort="stable")
        self.assertEqual(len(stable), 213)
        self.assertTrue(all(not r["solar_differs"] and not r["quarter_sensitive"] for r in stable))
        self.assertEqual(len(bench.select(self.people, self.checked, fold="all", panel="full", domain="career")), 100)
        self.assertEqual(len(bench.select(self.people, self.checked, fold="all", panel="full", domain="lifespan")), 205)
        for r in selected:
            self.assertIn(r["precision"], ("whole_hour", "half_hour"))

    def test_bare_prompts_and_reordering(self):
        selected, prompts, maps, plan = bench.batch(self.params)
        self.assertEqual(plan["n"], 93)
        self.assertEqual(len(set().union(*(m.keys() for m in maps.values()))), 279)
        matched = {r["item"]: r for r in selected}
        for t in bench.TRACKS:
            for packet in prompts[t]:
                self.assertEqual(set(packet), {"unit", "input"})
                r = matched[maps[t][packet["unit"]]]
                p = packet["input"]
                self.assertEqual({k: p[k] for k in r["common"]}, r["common"])
                self.assertEqual(len(p) - len(r["common"]), int(t != "no_clock"))
                self.assertFalse(set(p) & {"age", "baseline", "item", "precision", "source", "split"})
                self.assertNotIn("ARCH", bench.pack(p))
        other = bench.select(list(reversed(self.people)), self.checked, **self.params)
        self.assertEqual([r["item"] for r in selected], [r["item"] for r in other])

    def test_strict_inputs_and_missing_denominator(self):
        selected, _, maps, _ = bench.batch(self.params)
        ids = list(maps["branch"])
        first = maps["branch"][ids[0]]
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            answers = dest / "results.jsonl"
            bench.emit_lines(answers, [
                {"unit": ids[0], "value": self.labels[first]["age"]},
                {"unit": ids[1], "value": True},
                {"unit": ids[2], "abstain": True},
                {"unit": ids[3], "failure": "filtered"},
                {"unit": ids[4], "value": 999},
            ])
            parsed = bench.read_answers(answers, maps["branch"])
            score = bench.metrics(selected, parsed, self.labels)
            self.assertEqual(score["status"], {"answered": 1, "invalid": 2, "abstain": 1, "filtered": 1, "missing": 88})
            self.assertEqual(score["exact_all"], round(1 / 93, 6))
            self.assertIsNone(bench.metrics(selected, {}, self.labels)["mae_years"])
            with self.assertRaises(ValueError):
                bench.read_answers(answers, maps["pillar"])
            with answers.open("a", encoding="utf8") as f:
                f.write(bench.pack({"unit": ids[0], "value": 10}) + "\n")
            with self.assertRaises(ValueError):
                bench.read_answers(answers, maps["branch"])
            for invalid in ('{"unit":"a","unit":"b"}', '{"value": NaN}'):
                with self.assertRaises(ValueError):
                    bench.decode(invalid)

    def test_paired_intersection_and_cluster_weights(self):
        selected, _, _, _ = bench.batch(self.params)
        used = [x["item"] for x in selected[:3]]
        first = {i: ("answered", self.labels[i]["age"] + 4) for i in used}
        second = {i: ("answered", self.labels[i]["age"] - 1) for i in used[1:]}
        cmp = bench.paired(selected, first, second, self.labels, samples=200)
        self.assertEqual(cmp["overlap"], dict(both=2, left_only=1, right_only=0, neither=90))
        self.assertEqual(cmp["equal_group_percentile_ci95"], [-3, -3])
        self.assertEqual(cmp["right_closer"], 2)
        self.assertIsNone(bench.paired(selected, first, {}, self.labels)["right_minus_left_mae_years"])
        same = [{"item": str(i), "common": int(i == 2)} for i in range(3)]
        pred = {str(i): ("answered", 10) for i in range(3)}
        test = {str(i): ("answered", 10 if i < 2 else 16) for i in range(3)}
        expected = {str(i): {"age": 10} for i in range(3)}
        cmp = bench.paired(same, pred, test, expected, samples=200)
        self.assertEqual(cmp["right_minus_left_mae_years"], 2)
        self.assertEqual(cmp["right_minus_left_equal_group_mae_years"], 3)

    def test_drift_and_overwrite(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / "paper"
            plan = bench.prepare(self.params, directory)
            self.assertEqual(bench.check_plan(directory)[2], plan)
            with self.assertRaises(FileExistsError):
                bench.prepare(self.params, directory)
            (directory / "branch.jsonl").write_text("{}\n", encoding="utf8")
            with self.assertRaises(ValueError):
                bench.check_plan(directory)


class Documentation(unittest.TestCase):
    def test_local_document_links(self):
        import re
        for doc in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
            for m in re.finditer(r"\]\(([^)\n]+)\)", doc.read_text("utf8")):
                target = m.group(1).split("#")[0]
                if target and not target.startswith(("http://", "https://")):
                    path = (doc.parent / target).resolve()
                    self.assertTrue(path.is_relative_to(ROOT) and path.exists(), (doc.name, target))


if __name__ == "__main__":
    unittest.main()
