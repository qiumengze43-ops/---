"""Publish an organizer's review list without exposing it on the student site."""

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    with (ROOT / "work" / "candidates.jsonl").open(encoding="utf-8") as source:
        candidates = [json.loads(line) for line in source]
    unique = set()
    selected = Counter()
    course_count = Counter()
    reports = ROOT / "reports"
    columns = ["category", "school", "course_name", "title", "estimated_duration_sec",
               "course_id", "video_id", "ccid", "exercises", "preliminary_count", "source_status"]
    with (reports / "shortlist.csv").open("w", encoding="utf-8-sig", newline="") as target:
        writer = csv.DictWriter(target, columns, extrasaction="ignore")
        writer.writeheader()
        for candidate in candidates:
            category, ccid = candidate["category"], candidate["ccid"]
            course = category, candidate["course_name"]
            if (ccid in unique or selected[category] >= 10 or course_count[course] >= 4
                    or candidate["preliminary_count"] < (1 if category == "数学" else 2)):
                continue
            unique.add(ccid)
            selected[category] += 1
            course_count[course] += 1
            writer.writerow(dict(candidate, source_status="缺已核实的可下载原视频"))
    print(dict(selected))


if __name__ == "__main__":
    main()
