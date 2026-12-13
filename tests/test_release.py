import unittest

import bench


class TimingTest(unittest.TestCase):
    def test_curated_ids(self):
        ids = bench.selection()
        self.assertEqual(len(ids), 26)
        self.assertEqual(len(set(ids.values())), 15)
        self.assertEqual(ids["Q012"], "C004")
        self.assertNotIn("Q023", ids)
        self.assertEqual(list(ids), bench.read(bench.HERE / "data/timing.json")["protocol"]["item_ids"])
        self.assertTrue(all(q.startswith("Q") for q in ids))


if __name__ == "__main__":
    unittest.main()
