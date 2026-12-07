"""Build a focused candidate index from the published JSONL and TSV tables."""

import csv
import json
import re
import sqlite3
from collections import defaultdict
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
PATTERNS = {
    "科普": r"科普|航天|宇宙|天文|地球|环境|生态|物种|生命科学|海洋|地质|气象|食品科学|材料科学|动物|植物|自然科学",
    "艺术": r"艺术|鉴赏|书法|影视|戏曲|绘画|摄影|美术|建筑史|设计史|音乐|舞蹈|非遗",
    "数学": r"数学文化|数学史|数学思想|数学之美|数学与|趣味数学|分形|拓扑|非欧|图论|组合数学|欧氏几何",
}
OVERLAP = re.compile(r"概率|统计|随机|微积分|数学分析|线性代数|高等代数|数理统计|抽样|回归|方差|假设检验|时间序列|试验设计|实验设计|数据分析|机器学习|高等数学")
CHINESE = re.compile(r"[\u4e00-\u9fff]")
MARKUP = re.compile(r"<\s*(?:img|svg|math|video|audio|iframe)\b|\\(?:frac|begin|includegraphics)\b", re.I)


def rows(path):
    with (RAW / path).open(encoding="utf-8-sig") as file:
        for line in file:
            yield json.loads(line)


def tsv(path):
    with (RAW / path).open(encoding="utf-8-sig", newline="") as file:
        yield from csv.reader(file, delimiter="\t")


def category(name):
    if OVERLAP.search(name):
        return None
    return next((label for label, pattern in PATTERNS.items() if re.search(pattern, name)), None)


def course_candidates():
    schools = dict(tsv("relations/course-school.txt"))
    school_names = {row["id"]: row["name"] for row in rows("entities/school.json")}
    videos = defaultdict(list)
    for course in rows("entities/course.json"):
        label = category(course["name"])
        if not label:
            continue
        chapters = defaultdict(list)
        for pos, resource in enumerate(course.get("resource") or []):
            rid = resource.get("resource_id") or ""
            chapter = str(resource.get("chapter") or "").split(".")
            chapters[chapter[0]].append((pos, rid, chapter, resource.get("titles") or []))
        for chapter in chapters.values():
            exercises = [(pos, rid, key) for pos, rid, key, _ in chapter if rid.startswith("Ex_")]
            if not exercises:
                continue
            for pos, rid, key, titles in chapter:
                title = " / ".join(str(x) for x in titles if x)
                if not rid.startswith("V_") or not CHINESE.search(title) or OVERLAP.search(title):
                    continue
                relevant = sorted(exercises, key=lambda x: (x[2][:2] != key[:2], x[0] < pos, abs(pos - x[0])))
                videos[rid].append({
                    "category": label, "course_id": course["id"], "course_name": course["name"],
                    "school": school_names.get(schools.get(course["id"]), ""),
                    "video_id": rid, "chapter": ".".join(key), "title": title,
                    "exercises": [exercise_id for _, exercise_id, _ in relevant[:3]],
                })
    return videos


def single_choice(raw):
    if raw.get("language") != "Chinese" or raw.get("typetext") not in {"单选题", "单选"}:
        return None
    stem, options = raw.get("content"), raw.get("option")
    if not isinstance(stem, str) or not CHINESE.search(stem) or not isinstance(options, dict) or len(options) < 2:
        return None
    if any(not isinstance(text, str) or not text.strip() for text in options.values()):
        return None
    if any(MARKUP.search(text) for text in [stem, *options.values()]):
        return None
    answer = raw.get("answer")
    if isinstance(answer, str):
        try:
            answer = json.loads(answer)
        except json.JSONDecodeError:
            return None
    if not isinstance(answer, list) or len(answer) != 1 or not isinstance(answer[0], str) or answer[0] not in options:
        return None
    return {"problem_id": f"Pm_{raw['problem_id']}", "exercise_id": raw["exercise_id"],
            "stem": stem, "options": options, "answer": answer[0]}


def normalized(text):
    return "".join(CHINESE.findall(re.sub(r"<[^>]+>", "", unescape(text))))


def bigrams(text):
    return {text[i:i + 2] for i in range(len(text) - 1)}


def evidence(video, question):
    answer = normalized(question["options"][question["answer"]])
    if len(answer) < 2:
        return None
    terms = bigrams(normalized(question["stem"]))
    windows = zip(video["start"], video["end"], video["text"])
    captions = list(windows)
    best = None
    for index in range(len(captions)):
        window = captions[index:index + 4]
        text = " ".join(str(sentence) for _, _, sentence in window)
        phrase = normalized(text)
        score = len(terms & bigrams(phrase))
        if answer in phrase and score >= 2 and (best is None or score > best["term_overlap"]):
            best = {"start_sec": window[0][0], "end_sec": window[-1][1], "quote": text, "term_overlap": score}
    return best


def main():
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    courses = course_candidates()
    by_clip = defaultdict(list)
    for video_id, ccid in tsv("relations/video_id-ccid.txt"):
        if video_id in courses:
            by_clip[ccid].extend(courses[video_id])
    clips = {}
    for video in rows("entities/video.json"):
        ccid = video.get("ccid")
        if ccid not in by_clip or not video.get("end") or not video.get("text"):
            continue
        estimate = max(video["end"])
        if 120 <= estimate <= 600 and len(CHINESE.findall(" ".join(video["text"]))) >= 80:
            clips[ccid] = video
    candidates = [dict(row, ccid=ccid, estimated_duration_sec=round(max(clips[ccid]["end"]), 3))
                  for ccid in clips for row in by_clip[ccid]]
    wanted = {exercise for row in candidates for exercise in row["exercises"]}
    ids = {problem for exercise, problem in tsv("relations/exercise-problem.txt") if exercise in wanted}
    questions = defaultdict(list)
    with sqlite3.connect(work / "index.sqlite") as db:
        db.executescript("DROP TABLE IF EXISTS candidates; DROP TABLE IF EXISTS questions;"
                         "CREATE TABLE candidates (ccid TEXT, video_id TEXT, data TEXT);"
                         "CREATE TABLE questions (problem_id TEXT PRIMARY KEY, raw TEXT);")
        for raw in rows("entities/problem.json"):
            if raw.get("exercise_id") not in wanted or f"Pm_{raw.get('problem_id')}" not in ids:
                continue
            question = single_choice(raw)
            if question:
                questions[question["exercise_id"]].append(question)
                db.execute("INSERT OR IGNORE INTO questions VALUES (?, ?)",
                           (question["problem_id"], json.dumps(raw, ensure_ascii=False)))
        ranked = []
        unique = set()
        for row in candidates:
            key = (row["ccid"], row["category"], tuple(row["exercises"]))
            if key in unique:
                continue
            unique.add(key)
            matches = []
            seen = set()
            potential = 0
            for exercise in row["exercises"]:
                for question in questions[exercise]:
                    stem = normalized(question["stem"])
                    if stem in seen:
                        continue
                    seen.add(stem)
                    potential += 1
                    match = evidence(clips[row["ccid"]], question)
                    if match:
                        matches.append(dict(question, evidence=match, review_status="待人工核对"))
            ranked.append(dict(row, potential_mcq_count=potential, preliminary_count=len(matches),
                               matches=matches, status="待核对题目与原视频"))
        ranked.sort(key=lambda row: (row["category"], -row["preliminary_count"],
                                     abs(545 - row["estimated_duration_sec"])))
        with (work / "candidates.jsonl").open("w", encoding="utf-8") as file:
            for row in ranked:
                data = json.dumps(row, ensure_ascii=False)
                file.write(data + "\n")
                db.execute("INSERT INTO candidates VALUES (?, ?, ?)", (row["ccid"], row["video_id"], data))
    columns = ["category", "course_id", "course_name", "school", "video_id", "ccid", "chapter", "title",
               "estimated_duration_sec", "exercises", "potential_mcq_count", "preliminary_count", "status"]
    with (work / "candidates.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(ranked)
    print({name: sum(row["category"] == name for row in ranked) for name in PATTERNS})


if __name__ == "__main__":
    main()
