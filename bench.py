"""The event timing subtest uses the exact question IDs and chart inputs of the reviewed contest suite."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def selection():
    rows = read(HERE / "data/timing.json")["cases"]
    ids = [q for group in rows for q in group["items"]]
    if len(ids) != 26 or len(set(ids)) != 26 or len({r["case_id"] for r in rows}) != 15:
        raise ValueError("定年专项题号或命例数量不符")
    return {q: group["case_id"] for group in rows for q in group["items"]}


def verify(paper):
    form = read(paper / "form.json")
    signature = form.pop("form_id")
    if digest(form) != signature or form["subset"] != "china_time_timing":
        raise ValueError("请传入原始的定年专项试卷")
    expected = selection()
    if [(i["item_id"], i["case_id"]) for i in form["items"]] != list(expected.items()):
        raise ValueError("试卷和登记题号不同")
    if form["track"] not in ("bazi", "ziwei"):
        raise ValueError("本专项要求单一命盘")
    for q in expected:
        packet = read(paper / "packets" / (q + ".json"))
        if digest(packet) != form["packet_sha256"][q] or not packet.get("命盘"):
            raise ValueError("题目或盘面不完整")
        if not packet.get("公历出生年") or not packet.get("性别") or "answer" in packet:
            raise ValueError("输入不符合定年专项要求")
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
    main()
