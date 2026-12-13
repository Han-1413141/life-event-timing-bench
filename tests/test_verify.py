import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import bench


def chart_for(track, index):
    stems, branches = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
    cycle = [stems[i % 10] + branches[i % 12] for i in range(60)]
    if track == "bazi":
        return {
            "四柱": dict.fromkeys(("year", "month", "day", "hour"), cycle[index]),
            "大运": [{"干支": cycle[index + i], "起岁": 5 + 10 * i, "起年": 1975 + 10 * i}
                   for i in range(8)],
        }
    names = "命宫 兄弟 夫妻 子女 财帛 疾厄 迁移 仆役 官禄 田宅 福德 父母".split()
    palaces = [{"宫名": name, "宫干支": cycle[i], "身宫": i == index % 12,
                "主星": [], "辅星": [], "大限": [5 + 10 * i, 14 + 10 * i]}
               for i, name in enumerate(names)]
    for field, stars in (("主星", "紫微 天机 太阳 武曲 天同 廉贞 天府 太阴 贪狼 巨门 天相 天梁 七杀 破军"),
                         ("辅星", "左辅 右弼 文昌 文曲 天魁 天钺 禄存 天马 擎羊 陀罗 火星 铃星 地空 地劫")):
        for i, star in enumerate(stars.split()):
            palaces[i % 12][field].append({"星名": star, "四化": "", "亮度": ""})
    return {"五行局": "土五局", "十二宫": palaces}


def make_paper(track="bazi", order="original"):
    book = bench.read(bench.HERE / "data/timing.json")
    form = dict(schema="mingli-paired-form/2", subset="china_time_timing", unit="one_question",
                calendar_anchor="birth-year", edition="china-time-1", track=track, engine="mingli-agent-cli/0.4.0",
                form=order, seed=19, rotation=0, items=[], packet_sha256={}, chart_sha256={})
    packets, shown, original = {}, {}, {}
    for index, case in enumerate(book["cases"]):
        cid, year = case["case_id"], case["year"]
        chart = chart_for(track, index)
        form["chart_sha256"][cid] = bench.digest(chart)
        for qid in case["items"]:
            options = {"A": "1998 年", "B": "1999 年"}
            question = {"性别": "男", "公历出生年": 1970, "比赛年份": year, "问题": f"事件 {qid} 发生在哪一年？",
                        "各年可能的周岁范围（不含虚岁）": {"1998": [27, 28], "1999": [28, 29]}}
            if qid == "Q513":
                options = {"A": "十至十九岁", "B": "二十至二十九岁"}
                del question["各年可能的周岁范围（不含虚岁）"]
            if cid == "C004":
                question["已知背景"] = ["当事人曾经搬家。"]
            if qid == "Q012":
                options.update(C="同年春天", D="同年夏天", E="同年秋天")
            locked = qid != "Q012"
            letters = "".join(options)
            source_order = letters
            if order == "balanced" and not locked:
                source_order = sorted(letters, key=lambda k: bench.digest([form["seed"], letters, 0, k]))
            mapping = dict(zip(letters, source_order))
            form["items"].append(dict(item_id=qid, case_id=cid, year=year, official_group=f"{year}-G{index + 1}",
                                      bootstrap_cluster=cid, order_locked=locked, points=1,
                                      display_to_option_id={k: f"{qid}.{v}" for k, v in mapping.items()}))
            original[qid] = {**question, "选项": options}
            shown[qid] = {**question, "选项": {k: options[v] for k, v in mapping.items()}}
            packets[qid] = {"命盘": chart, **shown[qid]}
            form["packet_sha256"][qid] = bench.digest(packets[qid])
    form["source_questions_sha256"] = bench.digest(original)
    form["ordered_questions_sha256"] = bench.digest(shown)
    return form, packets


def write_paper(folder, form, packets):
    directory = folder / "packets"
    directory.mkdir(exist_ok=True)
    for qid, packet in packets.items():
        (directory / (qid + ".json")).write_text(json.dumps(packet, ensure_ascii=False), encoding="utf-8")
    signature = bench.digest(form)
    (folder / "form.json").write_text(json.dumps({**form, "form_id": signature}), encoding="utf-8")
    return signature


class VerifyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_legacy_and_extended_forms(self):
        for track, order, engine in (("bazi", "original", "mingli-agent-cli/0.4.0"),
                                     ("ziwei", "balanced", "lunar-python/1.4.8 + iztro/2.6.5")):
            form, packets = make_paper(track, order)
            form["engine"] = engine
            if order == "balanced":
                self.assertNotEqual(form["ordered_questions_sha256"], form["source_questions_sha256"])
                form["keys_sha256"] = "1" * 64
            with self.subTest(track=track):
                signature = write_paper(self.folder, form, packets)
                self.assertEqual(bench.verify(self.folder), signature)
        # Exercise the normal standalone CLI without site-packages or the paired project.
        result = subprocess.run([sys.executable, "-I", "-S", str(bench.HERE / "bench.py"), "check", str(self.folder)],
                                capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("定年专项核对通过", result.stdout.decode("utf-8"))
        self.assertIn(signature.encode(), result.stdout)

    def test_rehashed_empty_or_malformed_questions(self):
        for change, message in (
            (lambda p: p.pop("问题"), "字段"),
            (lambda p: p.pop("选项"), "字段"),
            (lambda p: p.update(问题=" "), "题干"),
            (lambda p: p.update(选项={"A": "甲", "C": "乙"}), "选项"),
            (lambda p: p["选项"].update(A={"answer": "A"}), "选项"),
            (lambda p: p.update(比赛年份=2011), "比赛年份"),
            (lambda p: p.update(公历出生年=True), "出生年"),
            (lambda p: p.update(性别="unknown"), "性别"),
            (lambda p: p.update(已知背景=[{"正确答案": "A"}]), "已知背景"),
            (lambda p: p.update(accepted_answers=["A"]), "字段"),
            (lambda p: p.update(额外输入={}), "字段"),
            (lambda p: p.pop(bench.AGE_FIELD), "周岁"),
            (lambda p: p[bench.AGE_FIELD].update({"1999": [True, 29]}), "周岁"),
        ):
            form, packets = make_paper()
            packet = packets["Q001"]
            change(packet)
            form["packet_sha256"]["Q001"] = bench.digest(packet)
            write_paper(self.folder, form, packets)
            with self.subTest(change=packet), self.assertRaisesRegex(ValueError, message):
                bench.verify(self.folder)

    def test_rehashed_chart_structure(self):
        for track, change, message in (
            ("bazi", lambda c: c.clear(), "八字"),
            ("bazi", lambda c: c["四柱"].update(answer="A"), "四柱"),
            ("bazi", lambda c: c["大运"].pop(), "八步大运"),
            ("ziwei", lambda c: c["十二宫"].pop(), "十二宫"),
            ("ziwei", lambda c: c["十二宫"][0]["主星"][0].update(解析="某选项"), "主星"),
            ("ziwei", lambda c: c["十二宫"][0]["辅星"].clear(), "星曜不全"),
        ):
            form, packets = make_paper(track)
            chart = packets["Q001"]["命盘"]
            change(chart)
            form["chart_sha256"]["C001"] = bench.digest(chart)
            for qid in ("Q001", "Q002"):
                form["packet_sha256"][qid] = bench.digest(packets[qid])
            write_paper(self.folder, form, packets)
            with self.subTest(track=track, message=message), self.assertRaisesRegex(ValueError, message):
                bench.verify(self.folder)

    def test_form_metadata_and_item_mapping(self):
        for field, bad in (("schema", "mingli-paired-form/1"), ("subset", "china_time_main"),
                           ("engine", "unknown/1"), ("track", "both"), ("edition", "china-time-2"),
                           ("unit", "case"), ("calendar_anchor", "clock"), ("keys_sha256", "A"),
                           ("judge", {"Q001": "A"}), ("seed", True), ("rotation", 1)):
            form, packets = make_paper()
            form[field] = bad
            write_paper(self.folder, form, packets)
            with self.subTest(field=field), self.assertRaises(ValueError):
                bench.verify(self.folder)
        for field, bad in (("item_id", "Q002"), ("case_id", "C002"), ("year", 2011), ("year", 2010.0),
                           ("points", True), ("order_locked", 0), ("correct", "A"),
                           ("display_to_option_id", {"A": "Q002.A", "B": "Q002.B"}),
                           ("display_to_option_id", {"A": "Q001.B", "B": "Q001.B"}),
                           ("display_to_option_id", {"A": "Q001.B", "B": "Q001.A"})):
            form, packets = make_paper()
            form["items"][0][field] = bad
            write_paper(self.folder, form, packets)
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                bench.verify(self.folder)

    def test_hash_tables_and_case_consistency(self):
        for field in ("chart_sha256", "packet_sha256"):
            form, packets = make_paper()
            form[field]["unknown"] = "0" * 64
            write_paper(self.folder, form, packets)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "摘要表"):
                bench.verify(self.folder)
        form, packets = make_paper()
        packets["Q002"]["命盘"] = packets["Q011"]["命盘"]
        form["packet_sha256"]["Q002"] = bench.digest(packets["Q002"])
        write_paper(self.folder, form, packets)
        with self.assertRaisesRegex(ValueError, "命例 C001"):
            bench.verify(self.folder)
        form, packets = make_paper()
        packets["Q002"]["性别"] = "女"
        form["packet_sha256"]["Q002"] = bench.digest(packets["Q002"])
        write_paper(self.folder, form, packets)
        with self.assertRaisesRegex(ValueError, "各题的资料"):
            bench.verify(self.folder)

    def test_hashes_bind_question_text_and_option_mapping(self):
        form, packets = make_paper(order="balanced")
        packets["Q001"]["问题"] += "（补充）"
        form["packet_sha256"]["Q001"] = bench.digest(packets["Q001"])
        write_paper(self.folder, form, packets)
        with self.assertRaisesRegex(ValueError, "题干、选项"):
            bench.verify(self.folder)
        form, packets = make_paper(order="balanced")
        mapping = next(row for row in form["items"] if row["item_id"] == "Q012")["display_to_option_id"]
        mapping["A"], mapping["B"] = mapping["B"], mapping["A"]
        write_paper(self.folder, form, packets)
        with self.assertRaisesRegex(ValueError, "选项"):
            bench.verify(self.folder)
        form, packets = make_paper(order="balanced")
        form["rotation"] = 1
        write_paper(self.folder, form, packets)
        with self.assertRaisesRegex(ValueError, "种子或轮次"):
            bench.verify(self.folder)

    def test_packet_directory_and_duplicate_json_fields(self):
        form, packets = make_paper()
        write_paper(self.folder, form, packets)
        extra = self.folder / "packets" / "Q999.json"
        extra.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "题包文件"):
            bench.verify(self.folder)
        extra.unlink()
        packet = self.folder / "packets" / "Q001.json"
        packet.write_text('{"问题": {"answer": "A"},' + packet.read_text(encoding="utf-8")[1:], encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "字段重复"):
            bench.verify(self.folder)


if __name__ == "__main__":
    unittest.main()
