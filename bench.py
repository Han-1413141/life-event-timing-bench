"""Public, offline reproduction of the hour-information study. Standard library only."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import fmean, median

HOME = Path(__file__).resolve().parent / "data" / "clock"
TRACKS = ("no_clock", "branch", "pillar")
SEED = 20261212
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEMS = "甲乙丙丁戊己庚辛壬癸"
SCHEMA = "five-arts/clock-v1"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def strict_object(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, "重复字段 " + k)
        out[k] = v
    return out


def reject(value):
    raise ValueError("非法 JSON 常数 " + value)


def decode(text):
    return json.loads(text, object_pairs_hook=strict_object, parse_constant=reject)


def obj(file):
    return decode(file.read_text("utf-8-sig"))


def lines(file):
    with file.open(encoding="utf-8-sig") as src:
        for n, line in enumerate(src, 1):
            if line.strip():
                value = decode(line)
                require(isinstance(value, dict), f"{file.name} 第 {n} 行需要 JSON 对象")
                yield value


def pack(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def hashed(value):
    return sha256(pack(value).encode("utf8")).hexdigest()


def emit(path, value):
    with path.open("x", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def emit_lines(path, records):
    with path.open("x", encoding="utf8", newline="\n") as f:
        for r in records:
            f.write(pack(r) + "\n")


def group(record):
    return "CONTROL-" + hashed(record["common"])[:18]


def split(key):
    return "dev" if int(hashed(["fold", SEED, key])[:12], 16) % 5 == 0 else "test"


def sensitive(record):
    return record["solar_differs"] or record["quarter_sensitive"]


def verify(names):
    manifest = obj(HOME / "manifest.json")
    require(manifest["schema"] == SCHEMA and manifest["seed"] == SEED, "版本或分卷种子不符")
    for name in names:
        raw = (HOME / name).read_bytes().replace(b"\r\n", b"\n")
        require(sha256(raw).hexdigest() == manifest["components_sha256_lf"][name],
                "文件已变化 " + name)
    return manifest


def material():
    verify(["forms.jsonl", "paris-5.json", "paris-14.json"])
    people = list(lines(HOME / "forms.jsonl"))
    ids = {r["item"] for r in people}
    require(len(people) == len(ids) == 305, "档案题号重合或数量不符")
    for r in people:
        require(len(r["hour"]) == 2 and r["hour"][0] in STEMS and r["hour"][1] in BRANCHES,
                "无效时柱")
        require(set(r["common"]) == {"question", "common_facts", "response_format"}
                and r["common"]["response_format"] == "integer", "公共题面结构有误")
        require(set(r["common"]["common_facts"]) in (
            {"出生年", "性别"}, {"出生年", "性别", "已知存活年龄（周岁）"}), "题面含额外信息")
    first = obj(HOME / "paris-5.json")["records"]
    second = obj(HOME / "paris-14.json")
    all_pages = first + second["records"]
    checked = {x["item_id"] for x in all_pages}
    require(len(checked) == len(all_pages) == len({v["scan_sha256"] for v in all_pages}) == 14
            and checked == set(second["eligible_ids"]) and checked <= ids, "登记原页索引不完整")
    return people, checked


def references():
    verify(["reference.jsonl"])
    data = list(lines(HOME / "reference.jsonl"))
    require(len(data) == len({r["item"] for r in data}) == 305, "参照行数不符")
    for r in data:
        require(all(type(r[k]) is int and 0 <= r[k] <= 130 for k in ("age", "baseline")),
                "参照数据格式有误")
    return {r["item"]: r for r in data}


def select(people, checked, *, fold="test", cohort="all", panel="unique", domain="all"):
    require(fold in ("all", "dev", "test") and cohort in ("all", "stable", "verified")
            and panel in ("unique", "full") and domain in ("all", "career", "lifespan"),
            "未知分卷或人群")
    # No answer file or prediction is read here. Filters precede within-control selection.
    groups = defaultdict(list)
    for r in people:
        if cohort == "stable" and sensitive(r):
            continue
        if cohort == "verified" and r["item"] not in checked:
            continue
        death = "已知存活年龄（周岁）" in r["common"]["common_facts"]
        if domain != "all" and death != (domain == "lifespan"):
            continue
        key = group(r)
        if fold == "all" or fold == split(key):
            groups[key].append(r)
    chosen = []
    for members in groups.values():
        if panel == "full":
            chosen.extend(members)
        else:
            chosen.append(min(members, key=lambda r: hashed(["distinct-control", SEED, r["item"]])))
    require(bool(chosen), "指定组合无题目")
    return sorted(chosen, key=lambda r: r["item"])


def prompt(r, track):
    require(track in TRACKS, "未知条件")
    # Each prompt is sent as one independent message. IDs are transport metadata only.
    packet = dict(r["common"])
    if track == "branch":
        packet["出生时支（地方平太阳时）"] = r["hour"][1]
    elif track == "pillar":
        packet["出生时柱（地方平太阳时，子初换日）"] = r["hour"]
    return packet


def batch(settings):
    people, checked = material()
    selected = select(people, checked, **settings)
    prompts = {}
    unit_map = {}
    for track in TRACKS:
        mapping = {}
        packets = []
        for r in selected:
            payload = prompt(r, track)
            uid = hashed([SCHEMA, settings, track, r["item"], payload])[:24]
            require(uid not in mapping, "单元号重复")
            mapping[uid] = r["item"]
            packets.append({"unit": uid, "input": payload})
        prompts[track] = sorted(packets, key=lambda p: p["unit"])
        unit_map[track] = mapping
    plan = {"schema": SCHEMA, "settings": settings, "n": len(selected),
            "groups": len({group(r) for r in selected}),
            "packet_hashes": {t: hashed(rows) for t, rows in prompts.items()}}
    return selected, prompts, unit_map, plan


def prepare(settings, dest):
    _, prompts, _, plan = batch(settings)
    dest.mkdir(parents=True, exist_ok=False)
    emit(dest / "plan.json", plan)
    for t, rows in prompts.items():
        emit_lines(dest / (t + ".jsonl"), rows)
    return plan


def check_plan(directory):
    plan = obj(directory / "plan.json")
    selected, _, units, original = batch(plan["settings"])
    require(pack(original) == pack(plan), "分卷计划与冻结版本不符")
    for t in TRACKS:
        require(hashed(list(lines(directory / (t + ".jsonl")))) == plan["packet_hashes"][t],
                t + " 题面有变动")
    return selected, units, plan


def read_answers(file, mapping):
    received = {}
    for raw in lines(file):
        uid = raw.get("unit")
        require(isinstance(uid, str) and uid in mapping, "答卷含其他试卷的单元号")
        item = mapping[uid]
        require(item not in received, "同一单元多份回答。补答请另存、另评")
        if set(raw) == {"unit", "value"} and type(raw["value"]) is int and 0 <= raw["value"] <= 130:
            result = ("answered", raw["value"])
        elif set(raw) == {"unit", "abstain"} and raw["abstain"] is True:
            result = ("abstain", None)
        elif set(raw) == {"unit", "failure"} and raw["failure"] in (
                "timeout", "filtered", "unknown", "transport", "invalid"):
            result = (raw["failure"], None)
        else:
            result = ("invalid", None)
        received[item] = result
    return received


def rounded(value):
    return None if value is None else round(value, 6)


def avg(numbers):
    return rounded(fmean(numbers)) if numbers else None


def metrics(selected, answers, labels):
    counts = Counter()
    group_errors = defaultdict(list)
    errors, signed, by_event, group_coverage = [], [], defaultdict(list), defaultdict(list)
    for r in selected:
        item = r["item"]
        state, answer = answers.get(item, ("missing", None))
        counts[state] += 1
        group_coverage[group(r)].append(int(answer is not None))
        by_event[labels[item]["event"]].append(r)
        if answer is None:
            continue
        delta = answer - labels[item]["age"]
        signed.append(delta)
        errors.append(abs(delta))
        group_errors[group(r)].append(abs(delta))
    n, valid = len(selected), len(errors)
    correct = errors.count(0)
    return {
        "n": n, "groups": len(group_coverage), "valid": valid,
        "status": dict(sorted(counts.items())), "coverage": rounded(valid / n),
        "exact": correct, "exact_all": rounded(correct / n),
        "exact_answered": rounded(correct / valid) if valid else None,
        "mae_years": avg(errors), "median_ae_years": rounded(median(errors)) if valid else None,
        "mean_signed_error_years": avg(signed),
        "groups_with_answer": len(group_errors),
        "macro_group_mae_years": avg([fmean(v) for v in group_errors.values()]),
        "macro_group_coverage": avg([fmean(v) for v in group_coverage.values()]),
        "event_counts": {name: len(entries) for name, entries in sorted(by_event.items())},
    }


def stratified(selected, answers, labels):
    events = defaultdict(list)
    for r in selected:
        events[labels[r["item"]]["event"]].append(r)
    return {
        "overall": metrics(selected, answers, labels),
        "by_event": {k: metrics(v, answers, labels) for k, v in sorted(events.items())},
    }


def paired(selected, left, right, labels, samples=5000):
    groups = defaultdict(list)
    covered = Counter()
    for r in selected:
        item = r["item"]
        a = left.get(item, ("missing", None))[1]
        b = right.get(item, ("missing", None))[1]
        if a is None or b is None:
            covered["left_only" if a is not None else "right_only" if b is not None else "neither"] += 1
            continue
        covered["both"] += 1
        actual = labels[item]["age"]
        groups[group(r)].append(abs(b - actual) - abs(a - actual))
    differences = [fmean(groups[k]) for k in sorted(groups)]
    ci = None
    if len(differences) >= 2:
        rng = Random(SEED)
        values = sorted(fmean(rng.choices(differences, k=len(differences))) for _ in range(samples))
        ci = [rounded(values[int(q * (samples - 1))]) for q in (0.025, 0.975)]
    per_case = [x for vs in groups.values() for x in vs]
    return {
        "n": len(selected), "overlap": {k: covered[k] for k in ("both", "left_only", "right_only", "neither")},
        "common_groups": len(groups), "right_minus_left_mae_years": avg(per_case),
        "right_minus_left_equal_group_mae_years": avg(differences),
        "equal_group_percentile_ci95": ci, "bootstrap_seed": SEED, "bootstrap_draws": samples if ci else 0,
        "right_closer": sum(d < 0 for d in per_case), "equal": per_case.count(0),
        "left_closer": sum(d > 0 for d in per_case),
    }


def baseline(selected, labels):
    predictions = {r["item"]: ("answered", labels[r["item"]]["baseline"]) for r in selected}
    return stratified(selected, predictions, labels)


def inventory():
    people, checked = material()
    labels = references()
    require(set(labels) == {r["item"] for r in people}, "题目与核对记录不匹配")
    group_rows = defaultdict(list)
    for r in people:
        group_rows[group(r)].append(r)
    exposed = [v for v in group_rows.values() if len({split(t["item"]) for t in v}) > 1]
    counts = {}
    for panel in ("full", "unique"):
        for fold in ("all", "dev", "test"):
            selected = select(people, checked, fold=fold, panel=panel)
            counts[panel + "_" + fold] = baseline(selected, labels)
    for cohort in ("stable", "verified"):
        selected = select(people, checked, cohort=cohort, fold="all", panel="full")
        counts[cohort + "_full_all"] = baseline(selected, labels)
    return {
        "schema": SCHEMA, "seed": SEED, "n": len(people), "profiles": len(group_rows),
        "profile_sizes": dict(sorted(Counter(len(v) for v in group_rows.values()).items())),
        "original_split": dict(Counter(split(r["item"]) for r in people)),
        "original_shared_profiles": len(exposed), "original_people_in_shared_profiles": sum(map(len, exposed)),
        "new_shared_profiles": len({group(r) for r in people if split(group(r)) == "dev"}
                                   & {group(r) for r in people if split(group(r)) == "test"}),
        "records_checked": len(checked), "records_outstanding": len(people) - len(checked),
        "precision": dict(Counter(r["precision"] for r in people)),
        "civil_differs": sum(r["civil_differs"] for r in people),
        "solar_differs": sum(r["solar_differs"] for r in people),
        "quarter_sensitive": sum(r["quarter_sensitive"] for r in people),
        "sensitive_to_either": sum(sensitive(r) for r in people),
        "baseline": counts,
    }


def add_selection(cmd):
    cmd.add_argument("--fold", choices=("dev", "test", "all"), default="test")
    cmd.add_argument("--panel", choices=("unique", "full"), default="unique")
    cmd.add_argument("--cohort", choices=("all", "stable", "verified"), default="all")
    cmd.add_argument("--domain", choices=("all", "career", "lifespan"), default="all")


def run(args):
    if args.command == "inventory":
        return inventory()
    if args.command in ("paper", "baseline"):
        settings = {k: getattr(args, k) for k in ("fold", "panel", "cohort", "domain")}
        if args.command == "paper":
            return prepare(settings, args.directory)
        selected = select(*material(), **settings)
        return {"settings": settings, "baseline": baseline(selected, references())}
    selected, units, plan = check_plan(args.directory)
    labels = references()
    left = read_answers(args.answers, units[args.track])
    result = {"plan": plan, "track": args.track, "answers_sha256": sha256(args.answers.read_bytes()).hexdigest(),
              "scores": stratified(selected, left, labels)}
    if args.command == "compare":
        require(args.track != args.other_track, "须比较两个不同条件")
        right = read_answers(args.other_answers, units[args.other_track])
        result.update(other_track=args.other_track,
                      other_answers_sha256=sha256(args.other_answers.read_bytes()).hexdigest(),
                      other_scores=stratified(selected, right, labels),
                      differences=paired(selected, left, right, labels))
    return result


def main():
    parser = argparse.ArgumentParser(description="命理 AI 基准集 · 比较有无出生时辰时的年龄预测误差")
    subs = parser.add_subparsers(dest="command", required=True)
    for name in ("inventory", "paper", "baseline", "score", "compare"):
        cmd = subs.add_parser(name)
        cmd.add_argument("--out", type=Path, help="另存报告，不覆盖旧文件")
        if name in ("paper", "baseline"):
            add_selection(cmd)
        if name in ("paper", "score", "compare"):
            cmd.add_argument("directory", type=Path)
        if name in ("score", "compare"):
            cmd.add_argument("track", choices=TRACKS)
            cmd.add_argument("answers", type=Path)
        if name == "compare":
            cmd.add_argument("other_track", choices=TRACKS)
            cmd.add_argument("other_answers", type=Path)
    args = parser.parse_args()
    try:
        report = run(args)
        if args.out:
            emit(args.out, report)
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
