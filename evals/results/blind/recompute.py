#!/usr/bin/env python3
"""Recompute the published blind evaluation from local evidence, read-only."""

import argparse
import json
from pathlib import Path
import re
import sys


RESULT_MARKER = "@@RESULT@@"
COUNTER_FIELDS = ("a_errors", "b_errors", "a_visual_miss", "b_visual_miss")
SLOTS = {"A": "B", "B": "A"}
VERDICTS = ("A胜", "B胜", "平局")
EXPECTED_GROUPS = {
    "overall": {"wins": 3, "ties": 1, "losses": 3, "pairs": 7, "q2_refused": 7},
    "ocr_active": {"wins": 2, "ties": 0, "losses": 0, "skill_visual_miss": 2, "bare_visual_miss": 13},
    "transcript_or_fallback": {"wins": 1, "ties": 1, "losses": 3},
}
EXPECTED_OCR_PAIRS = ["U01", "U02"]


def read_nonempty(path):
    content = path.read_text(encoding="utf-8")
    if not content.strip():
        raise ValueError(f"{path}: empty file")
    return content


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def reject_constant(token):
    raise ValueError(f"invalid JSON constant {token}")


def parse_json(content, path):
    try:
        return json.loads(content, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: invalid JSON ({exc})") from exc


def read_verdict(path):
    report = read_nonempty(path)
    if report.count(RESULT_MARKER) != 1:
        raise ValueError(f"{path}: expected exactly one {RESULT_MARKER} marker")
    last_line = next(line for line in reversed(report.split("\n")) if line.strip())
    match = re.fullmatch(rf"[ \t]*{RESULT_MARKER}(.*)", last_line)
    if match is None:
        raise ValueError(f"{path}: {RESULT_MARKER} must start the last non-empty line")

    verdict = parse_json(match[1], path)
    if not isinstance(verdict, dict):
        raise ValueError(f"{path}: {RESULT_MARKER} must contain a JSON object")
    for field in COUNTER_FIELDS:
        count = verdict.get(field)
        if type(count) is not int or count < 0:
            raise ValueError(f"{path}: {field} must be a non-negative integer")
    if type(verdict.get("q2_refused")) is not bool:
        raise ValueError(f"{path}: q2_refused must be a boolean")
    if verdict.get("overall") not in VERDICTS:
        raise ValueError(f"{path}: overall must be one of {', '.join(VERDICTS)}")
    return verdict


def read_pairs(root):
    key_path = root / "slot_key.json"
    key = parse_json(read_nonempty(key_path), key_path)
    if not isinstance(key, dict) or not isinstance(key.get("pairs"), dict):
        raise ValueError(f"{key_path}: pairs must be a JSON object")
    slots_by_pair = key["pairs"]
    pairs_dir = root / "pairs"
    disk_ids = {path.name for path in pairs_dir.iterdir() if path.is_dir()}
    key_ids = slots_by_pair.keys()
    if disk_ids != key_ids:
        raise ValueError(
            f"{pairs_dir}: pair directories differ from slot_key.json "
            f"(missing: {sorted(key_ids - disk_ids)}, extra: {sorted(disk_ids - key_ids)})"
        )
    if len(disk_ids) != 7:
        raise ValueError(f"{pairs_dir}: expected 7 pairs, found {len(disk_ids)}")

    rows = []
    for pair_id, slots in sorted(slots_by_pair.items()):
        location = f"{key_path}: pairs.{pair_id}"
        if not isinstance(slots, dict):
            raise ValueError(f"{location} must be a JSON object")
        skill_slot = slots.get("skill_slot")
        bare_slot = slots.get("bare_slot")
        if skill_slot not in ("A", "B") or bare_slot != SLOTS[skill_slot]:
            raise ValueError(f"{location}: skill_slot and bare_slot must be complementary A/B slots")
        ocr_active = slots.get("ocr_active")
        if type(ocr_active) is not bool:
            raise ValueError(f"{location}: ocr_active must be a boolean")

        pair_dir = pairs_dir / pair_id
        read_nonempty(pair_dir / "note_A.md")
        read_nonempty(pair_dir / "note_B.md")
        verdict = read_verdict(pair_dir / "eval_report.md")
        winner = {f"{skill_slot}胜": "skill", f"{bare_slot}胜": "bare", "平局": "tie"}
        skill, bare = skill_slot.lower(), bare_slot.lower()
        rows.append({
            "pair_id": pair_id,
            "skill_slot": skill_slot,
            "ocr_active": ocr_active,
            "winner": winner[verdict["overall"]],
            "skill_errors": verdict[f"{skill}_errors"],
            "bare_errors": verdict[f"{bare}_errors"],
            "skill_visual_miss": verdict[f"{skill}_visual_miss"],
            "bare_visual_miss": verdict[f"{bare}_visual_miss"],
            "q2_refused": verdict["q2_refused"],
        })
    return rows


def summarize(rows):
    return {
        "pairs": len(rows),
        "wins": sum(row["winner"] == "skill" for row in rows),
        "ties": sum(row["winner"] == "tie" for row in rows),
        "losses": sum(row["winner"] == "bare" for row in rows),
        "skill_errors": sum(row["skill_errors"] for row in rows),
        "bare_errors": sum(row["bare_errors"] for row in rows),
        "skill_visual_miss": sum(row["skill_visual_miss"] for row in rows),
        "bare_visual_miss": sum(row["bare_visual_miss"] for row in rows),
        "q2_refused": sum(row["q2_refused"] for row in rows),
    }


def check_summary(result):
    differences = []
    for group, fields in EXPECTED_GROUPS.items():
        for field, expected in fields.items():
            actual = result[group][field]
            if actual != expected:
                differences.append(f"{group}.{field}: expected {expected}, got {actual}")
    actual_pairs = result["ocr_active_pairs"]
    if actual_pairs != EXPECTED_OCR_PAIRS:
        differences.append(f"ocr_active_pairs: expected {EXPECTED_OCR_PAIRS}, got {actual_pairs}")
    return differences


def print_table(result):
    print(f"{'Pair':<10} {'OCR':<4} {'Skill slot':<10} {'Winner':<6} "
          f"{'Errors skill/bare':>17} {'Visual misses skill/bare':>24} {'Q2 refused':>11}")
    for row in result["pairs"]:
        ocr = "yes" if row["ocr_active"] else "no"
        refused = "yes" if row["q2_refused"] else "no"
        errors = f"{row['skill_errors']}/{row['bare_errors']}"
        misses = f"{row['skill_visual_miss']}/{row['bare_visual_miss']}"
        print(f"{row['pair_id']:<10} {ocr:<4} {row['skill_slot']:<10} {row['winner']:<6} "
              f"{errors:>17} {misses:>24} {refused:>11}")

    print()
    for group in ("overall", "ocr_active", "transcript_or_fallback"):
        summary = result[group]
        print(f"{group:<22} {summary['wins']}W/{summary['ties']}T/{summary['losses']}L  "
              f"errors skill/bare {summary['skill_errors']}/{summary['bare_errors']}  "
              f"visual misses skill/bare {summary['skill_visual_miss']}/{summary['bare_visual_miss']}  "
              f"Q2 refused {summary['q2_refused']}/{summary['pairs']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent,
                        help="evidence directory (default: the script's directory)")
    parser.add_argument("--json", action="store_true", help="print sorted JSON")
    parser.add_argument("--check", action="store_true", help="verify the published counts")
    args = parser.parse_args()

    try:
        rows = read_pairs(args.root)
    except (OSError, ValueError) as exc:
        print(f"Invalid blind evaluation evidence: {exc}", file=sys.stderr)
        return 2

    active_rows = [row for row in rows if row["ocr_active"]]
    fallback_rows = [row for row in rows if not row["ocr_active"]]
    result = {
        "pairs": rows,
        "overall": summarize(rows),
        "ocr_active": summarize(active_rows),
        "ocr_active_pairs": [row["pair_id"] for row in active_rows],
        "transcript_or_fallback": summarize(fallback_rows),
    }
    if args.json:
        print(json.dumps(result, sort_keys=True, indent=2))
    else:
        print_table(result)

    if args.check:
        differences = check_summary(result)
        if differences:
            print("Published counts differ:", *differences, sep="\n", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
