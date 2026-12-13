"""Extract the hour-only study from a frozen, access-controlled archive. No names or exact dates."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path

UPSTREAM = "6e5eb41548114fb38d78b79c4622a0162e049d99"
FILES = {
    "participant/no_chart/questions.jsonl": "9f53ffeac9ac34130aa2f09862dffb362aff06ee23e84d6b1d8711690978f96b",
    "participant/bazi/questions.jsonl": "fe92ba1a662231db4bf614a3c6b90193646b37496a746adb93c1b8680dc11532",
    "private/time-audit.jsonl": "4a5e6f1c58744072f52118ed9dca914ddc662aac23a604999b0f7456356a84db",
    "raw/archive-and-other-sources/originals/archive-research-key-v1.1.jsonl": "82f07a00df1adfefddd04d2ee6aff5942c6d461409967e3f2020d72ad8f78e37",
    "atlas/no-clock-answers.jsonl": "595dc2490f199654a026adba6b1319dde18065384741f97c2e2e2e2d0e45c623",
    "birth-registers/records.json": "3fa4ea3f9e13a9af0621954bf225b8fb8895023622052a3a54c78ee6ca63a19d",
}
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def normalized(file):
    return file.read_bytes().replace(b"\r\n", b"\n")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True,
                       allow_nan=False) + "\n").encode("utf8")


def read_sources(raw, study):
    data = {}
    for name, expected in FILES.items():
        if name.startswith("participant/no_chart/"):
            root = study / "archive-integers-v1.1"
        elif name.startswith(("private/", "participant/bazi/")):
            root = study / "archive-chinese-v1.1"
        else:
            root = raw / "data"
        content = normalized(root / name)
        require(digest(content) == expected, "source has changed: " + name)
        if name.endswith(".jsonl"):
            items = [json.loads(line) for line in content.splitlines()]
            index = {r["item_id"]: r for r in items}
            require(len(items) == len(index) == 305, "invalid archive inventory")
            data[name] = index
        else:
            data[name] = content
    return data


def project(data):
    base, charts, times, answers, controls, _ = data.values()
    for table in (charts, times, answers, controls):
        require(set(base) == set(table), "identifiers do not agree")
    inputs, labels = [], []
    for item, q in sorted(base.items()):
        chart, t, key = charts[item], times[item], answers[item]
        require({k: v for k, v in chart.items() if k != "chart"} == q, "common inputs changed")
        require(set(q) == {"item_id", "question", "common_facts", "response_format"},
                "unknown question field")
        facts = q["common_facts"]
        require(set(facts) in ({"出生年", "性别"}, {"出生年", "性别", "已知存活年龄（周岁）"}),
                "unapproved personal fields")
        local_hour = datetime.fromisoformat(t["local_mean"]).hour
        civil_hour = datetime.fromisoformat(t["source_local"]).hour
        apparent_hour = datetime.fromisoformat(t["local_apparent"]).hour
        index = (local_hour + 1) // 2 % 12
        pillars = chart["chart"]["四柱"]
        stem = (STEMS.index(pillars["day"][0]) * 2 + index) % 10
        require(pillars["hour"] == STEMS[stem] + BRANCHES[index], "invalid hour pillar")
        solar = index != (apparent_hour + 1) // 2 % 12
        require(solar == t["apparent_changes_hour_branch"], "solar sensitivity changed")
        inputs.append({
            "item": item,
            "common": {k: q[k] for k in ("question", "common_facts", "response_format")},
            "hour": pillars["hour"],
            "precision": t["record_minute_class"],
            "civil_differs": index != (civil_hour + 1) // 2 % 12,
            "solar_differs": solar,
            "quarter_sensitive": t["quarter_hour_changes_hour_branch"],
        })
        labels.append({"item": item, "event": key["stratum"], "age": key["answer"],
                       "baseline": controls[item]["answer"]})
    return inputs, labels


def prepare(upstream, study, dest, additional):
    data = read_sources(upstream, study)
    inputs, labels = project(data)
    early = data["birth-registers/records.json"]
    update = json.loads(additional.read_text("utf8"))
    require(update["prior_table_sha256_lf"] == digest(early), "wrong original page list")
    require(len(set(update["eligible_ids"])) == 14 and set(update["eligible_ids"]) <=
            {r["item"] for r in inputs}, "wrong register inventory")
    parts = {
        "forms.jsonl": b"".join(map(encoded, inputs)),
        "reference.jsonl": b"".join(map(encoded, labels)),
        "paris-5.json": early,
        "paris-14.json": normalized(additional),
    }
    manifest = dict(schema="five-arts/clock-v1", seed=20261212, records=len(inputs),
                    upstream_revision=UPSTREAM, upstream_sha256_lf=FILES,
                    components_sha256_lf={n: digest(data) for n, data in parts.items()},
                    events=dict(Counter(r["event"] for r in labels)))
    parts["manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
    # Allow a retry after a partial write only if every existing file matches.
    for key, data in parts.items():
        if (dest / key).exists():
            require(normalized(dest / key) == data, "refusing to replace " + key)
    dest.mkdir(parents=True, exist_ok=True)
    for key, data in parts.items():
        if not (dest / key).exists():
            with (dest / key).open("xb") as f:
                f.write(data)
    print(len(inputs), "cases;", len(update["eligible_ids"]), "registers")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("study", type=Path)
    parser.add_argument("additional", type=Path)
    parser.add_argument("dest", type=Path)
    opts = parser.parse_args()
    prepare(opts.upstream, opts.study, opts.dest, opts.additional)
