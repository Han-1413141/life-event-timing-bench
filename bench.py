"""The event timing subtest uses the exact question IDs and chart inputs of the reviewed contest suite."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
GANZHI = {"甲乙丙丁戊己庚辛壬癸"[i % 10] + BRANCHES[i % 12] for i in range(60)}
PALACES = set("命宫 兄弟 夫妻 子女 财帛 疾厄 迁移 仆役 官禄 田宅 福德 父母".split())
STAR_NAMES = {
    "主星": set("紫微 天机 太阳 武曲 天同 廉贞 天府 太阴 贪狼 巨门 天相 天梁 七杀 破军".split()),
    "辅星": set("左辅 右弼 文昌 文曲 天魁 天钺 禄存 天马 擎羊 陀罗 火星 铃星 地空 地劫".split()),
}
AGE_FIELD = "各年可能的周岁范围（不含虚岁）"


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"JSON 字段重复：{key}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, name, optional=()):
    required = set(required)
    require(isinstance(obj, dict) and required <= obj.keys() <= required.union(optional),
            f"{name}字段缺失或含有未知字段")


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def text(value):
    return isinstance(value, str) and bool(value.strip())


def member(value, choices):
    return isinstance(value, str) and value in choices


def registered_items(book):
    cases, protocol = book["cases"], book["protocol"]
    expected = {q: (case["case_id"], case["year"]) for case in cases for q in case["items"]}
    require(list(expected) == protocol["item_ids"] and len(expected) == 26
            and sum(len(case["items"]) for case in cases) == 26
            and len({case["case_id"] for case in cases}) == protocol["case_count"] == 15,
            "定年专项题号或命例数量不符")
    return expected


def selection():
    expected = registered_items(read(HERE / "data/timing.json"))
    return {qid: case_id for qid, (case_id, _) in expected.items()}


def check_bazi(chart):
    fields(chart, ("四柱", "大运"), "八字")
    fields(chart["四柱"], ("year", "month", "day", "hour"), "四柱")
    require(all(member(pillar, GANZHI) for pillar in chart["四柱"].values()), "无效的四柱干支")
    luck = chart["大运"]
    require(isinstance(luck, list) and len(luck) == 8, "需要八步大运")
    for index, row in enumerate(luck):
        fields(row, ("干支", "起岁", "起年"), "大运")
        require(member(row["干支"], GANZHI) and integer(row["起岁"], 0, 110)
                and integer(row["起年"], 1500, 2500), "大运干支、起岁或起年无效")
        if index:
            require(row["起岁"] == luck[index - 1]["起岁"] + 10
                    and row["起年"] == luck[index - 1]["起年"] + 10, "大运间隔不符")


def check_ziwei(chart):
    fields(chart, ("五行局", "十二宫"), "紫微")
    require(chart["五行局"] in ("水二局", "木三局", "金四局", "土五局", "火六局"), "五行局无效")
    palaces = chart["十二宫"]
    require(isinstance(palaces, list) and len(palaces) == 12, "需要完整十二宫")
    seen_names, seen_branches = set(), set()
    seen_stars = {field: set() for field in STAR_NAMES}
    for palace in palaces:
        fields(palace, ("宫名", "宫干支", "身宫", "主星", "辅星", "大限"), "紫微宫位")
        require(member(palace["宫名"], PALACES) and member(palace["宫干支"], GANZHI)
                and type(palace["身宫"]) is bool, "宫名、宫干支或身宫无效")
        seen_names.add(palace["宫名"])
        seen_branches.add(palace["宫干支"][1])
        ages = palace["大限"]
        require(isinstance(ages, list) and len(ages) == 2 and all(integer(a, 0, 150) for a in ages)
                and ages[1] == ages[0] + 9, "大限年龄范围无效")
        for field, allowed in STAR_NAMES.items():
            stars = palace[field]
            require(isinstance(stars, list), "星曜应为列表")
            for star in stars:
                fields(star, ("星名", "亮度", "四化"), field)
                name = star["星名"]
                require(member(name, allowed) and name not in seen_stars[field]
                        and star["亮度"] in ("", *"庙旺得利平不陷")
                        and star["四化"] in ("", *"禄权科忌"), "星曜重复或属性无效")
                seen_stars[field].add(name)
    require(seen_names == PALACES and seen_branches == set(BRANCHES)
            and sum(p["身宫"] for p in palaces) == 1 and seen_stars == STAR_NAMES,
            "十二宫、身宫或星曜不全")


def check_question(task, row, order):
    qid, year = row["item_id"], row["year"]
    fields(task, ("性别", "公历出生年", "比赛年份", "问题", "选项"), qid, (AGE_FIELD, "已知背景"))
    birth = task["公历出生年"]
    require(integer(birth, 1, year) and task["性别"] in ("男", "女")
            and type(task["比赛年份"]) is int and task["比赛年份"] == year,
            f"{qid} 的出生年、性别或比赛年份不符")
    require(text(task["问题"]), f"{qid} 缺少题干")
    options = task["选项"]
    require(isinstance(options, dict) and 2 <= len(options) <= 5, f"{qid} 应有 2 至 5 个选项")
    letters = "ABCDE"[:len(options)]
    fields(options, letters, f"{qid} 选项")
    require(all(text(value) for value in options.values()), f"{qid} 含空白或无效选项")
    mapping = row["display_to_option_id"]
    fields(mapping, letters, f"{qid} 选项映射")
    option_ids = {f"{qid}.{letter}" for letter in letters}
    require(all(member(value, option_ids) for value in mapping.values())
            and set(mapping.values()) == option_ids, f"{qid} 的选项映射与原题不符")
    if order == "original" or row["order_locked"]:
        require(all(mapping[k] == f"{qid}.{k}" for k in letters), f"{qid} 不允许调整选项顺序")

    context = task.get("已知背景", [])
    if "已知背景" in task:
        require(isinstance(context, list) and context and all(text(s) for s in context),
                f"{qid} 的已知背景格式不符")
    dates = " ".join([task["问题"], *options.values(), *context])
    years = (int(y) for y in re.findall(r"(?<!\d)(?:18|19|20)\d{2}(?!\d)", dates))
    ages = {str(y): [max(0, y - birth - 1), y - birth] for y in years if birth <= y <= year}
    if ages or AGE_FIELD in task:
        listed = task.get(AGE_FIELD)
        require(ages and listed == ages and all(type(a) is int for pair in listed.values() for a in pair),
                f"{qid} 的周岁范围不符")
    return {**task, "选项": {mapping[k][-1]: options[k] for k in letters}}


def check_balanced_order(rows, seed, rotation):
    # render groups unlocked questions by option count before applying the seeded rotation.
    groups = {}
    for row in rows:
        if not row["order_locked"]:
            letters = "ABCDE"[:len(row["display_to_option_id"])]
            groups.setdefault(letters, []).append(row)
    for letters, group in groups.items():
        size = len(letters)
        group.sort(key=lambda row: digest([seed, "items", row["item_id"]]))
        for start in range(0, len(group), size):
            base = sorted(letters, key=lambda letter: digest([seed, letters, start, letter]))
            for shift, row in enumerate(group[start:start + size]):
                qid = row["item_id"]
                ordered = [base[(i + shift + rotation) % size] for i in range(size)]
                expected = {k: f"{qid}.{v}" for k, v in zip(letters, ordered)}
                require(row["display_to_option_id"] == expected, f"{qid} 的选项顺序与种子或轮次不符")


def verify(paper):
    book = read(HERE / "data/timing.json")
    expected = registered_items(book)
    form = read(paper / "form.json")
    fixed = dict(schema="mingli-paired-form/2", subset="china_time_timing", unit="one_question",
                 calendar_anchor="birth-year", edition="china-time-1")
    fields(form, (*fixed, "form_id", "track", "engine", "form", "seed", "rotation", "items",
                  "source_questions_sha256", "ordered_questions_sha256", "packet_sha256", "chart_sha256"),
           "试卷", ("keys_sha256",))
    signature = form.pop("form_id")
    require(digest(form) == signature and all(form[k] == v for k, v in fixed.items()),
            "试卷编号或定年专项版本不符")
    if "keys_sha256" in form:
        value = form["keys_sha256"]
        require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "答案指纹格式不符")
    track, order = form["track"], form["form"]
    require(track in ("bazi", "ziwei") and member(form["engine"], book["protocol"]["chart_sha256"]),
            "命盘类型或引擎版本不符")
    require(order in ("original", "balanced") and type(form["seed"]) is int
            and type(form["rotation"]) is int and form["rotation"] >= 0
            and (order == "balanced" or form["rotation"] == 0), "选项排列参数不符")
    rows = form["items"]
    require(isinstance(rows, list) and len(rows) == len(expected), "试卷题量不符")
    fields(form["packet_sha256"], expected, "题包摘要表")
    fields(form["chart_sha256"], {cid for cid, year in expected.values()}, "命盘摘要表")
    packets = paper / "packets"
    require({p.name for p in packets.iterdir()} == {qid + ".json" for qid in expected}, "题包文件与登记题号不符")

    original, shown, profiles = {}, {}, {}
    for row, (qid, (cid, year)) in zip(rows, expected.items()):
        fields(row, ("item_id", "case_id", "year", "official_group", "bootstrap_cluster", "order_locked",
                     "points", "display_to_option_id"), qid)
        require((row["item_id"], row["case_id"], row["year"]) == (qid, cid, year)
                and type(row["year"]) is int, f"{qid} 的题号、命例或比赛年份不符")
        group, cluster = row["official_group"], row["bootstrap_cluster"]
        require(text(group) and re.fullmatch(rf"{year}-G[1-9][0-9]*", group)
                and text(cluster) and re.fullmatch(r"C[0-9]{3}", cluster)
                and type(row["order_locked"]) is bool and integer(row["points"], 1, 1),
                f"{qid} 的分组、选项顺序标记或分值无效")
        packet = read(packets / (qid + ".json"))
        require(isinstance(packet, dict) and "命盘" in packet and digest(packet) == form["packet_sha256"][qid],
                f"{qid} 的题包不完整或摘要不符")
        chart = packet.pop("命盘")
        require(digest(chart) == form["chart_sha256"][cid], f"{qid} 的命盘与命例 {cid} 不符")
        if cid not in profiles:
            if track == "bazi":
                check_bazi(chart)
            else:
                check_ziwei(chart)
        shown[qid] = packet
        original[qid] = check_question(packet, row, order)
        profile = (packet["性别"], packet["公历出生年"], group, cluster)
        require(profiles.setdefault(cid, profile) == profile, f"命例 {cid} 在各题的资料不一致")
    require(digest(shown) == form["ordered_questions_sha256"] and digest(original) == form["source_questions_sha256"],
            "题干、选项或原选项映射与试卷摘要不符")
    if order == "balanced":
        check_balanced_order(rows, form["seed"], form["rotation"])
    return signature


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--root", type=Path, required=True)
    prepare.add_argument("--out", type=Path, required=True)
    prepare.add_argument("--node-dir", type=Path, default=Path.cwd())
    prepare.add_argument("--charts", type=Path)
    check = commands.add_parser("check")
    check.add_argument("paper", type=Path)
    grade = commands.add_parser("score")
    grade.add_argument("paper", type=Path)
    grade.add_argument("answers", type=Path)
    args = cli.parse_args()
    if args.command == "list":
        rows = selection()
        print(f"{len(rows)} 道事件定年题，{len(set(rows.values()))} 个命例")
        for year, count in sorted(Counter(i["year"] for i in read(HERE / "data/timing.json")["cases"]
                                          for _ in i["items"]).items()):
            print(f"{year} 年比赛 · {count} 题")
        return
    if args.command == "check":
        print("定年专项核对通过", verify(args.paper))
        return
    from mingli_paired import china_time, scoring
    registered = china_time.registry()["papers"]["timing"]
    if registered != read(HERE / "data/timing.json")["protocol"]:
        raise ValueError("所安装的出卷程序与本专项版本不符")
    if args.command == "prepare":
        china_time.prepare(args.root, args.out, "timing", charts=args.charts, node_dir=args.node_dir)
        for track in ("bazi", "ziwei"):
            print(track, verify(args.out / track))
        return
    verify(args.paper)
    scoring.main(["score", "--form", str(args.paper / "form.json"),
                  "--keys", str(args.paper.parent / "judge" / "keys.jsonl"),
                  "--answers", str(args.answers)])


if __name__ == "__main__":
    # Redirected Windows streams may otherwise use a code page without Chinese.
    if sys.platform == "win32" and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    main()
