"""Build a student-facing catalogue from reviewed local material packages."""

import csv
import json
import re
from html import unescape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]


def plain(text):
    return unescape(re.sub(r"<[^>]+>", "", text)).strip()


def materials():
    seen = set()
    for source in sorted((ROOT / "output").glob("*/source.json")):
        info = json.loads(source.read_text(encoding="utf-8"))
        video = source.with_name("original.mp4")
        questions = source.with_name("questions.json")
        if (info.get("status") != "qa_passed" or not video.is_file() or not video.stat().st_size
                or not questions.is_file() or not 0 < info["actual_duration_sec"] <= 600
                or not info.get("ccid") or info["ccid"] in seen
                or info.get("permission_status") != "permission_confirmed"):
            continue
        originals = json.loads(questions.read_text(encoding="utf-8"))
        if not originals or any(
                not row.get("problem_id") or row.get("review_status") != "verified"
                for row in originals):
            continue
        seen.add(info["ccid"])
        seconds = int(info["actual_duration_sec"])
        yield {
            "category": info["category"], "id": source.parent.name,
            "title": info["video_title"], "course": info["course_name"], "school": info.get("school"),
            "duration": f"{seconds // 60}:{seconds % 60:02}",
            "video": "../" + quote(video.relative_to(ROOT).as_posix()),
            "questions": [{"stem": plain(row["stem"]),
                           "options": {option["id"]: plain(option["text"]) for option in row["options"]}}
                          for row in originals],
        }


def main():
    entries = list(materials())
    (ROOT / "site" / "materials.js").write_text(
        "window.MOOC_MATERIALS = " + json.dumps(entries, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8"
    )
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    with (reports / "final_manifest.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["category", "video_title", "actual_duration_sec", "file",
                         "verified_questions", "permission_status", "status"])
        for entry in entries:
            directory = ROOT / "output" / entry["id"]
            source = json.loads((directory / "source.json").read_text(encoding="utf-8"))
            writer.writerow([entry["category"], entry["title"], source["actual_duration_sec"],
                             f"output/{entry['id']}/original.mp4", len(entry["questions"]),
                             source["permission_status"], source["status"]])
    print(f"{len(entries)} packages")


if __name__ == "__main__":
    main()
