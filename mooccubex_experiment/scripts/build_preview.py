"""Build an online preview catalogue from shortlisted records."""

import csv
import json

from build_site import ROOT, plain

COURSES = {
    "组合数学": "https://www.xuetangx.com/course/THU08091000450",
    "自然科学概论": "https://next.xuetangx.com/course/xijing04011002514/1520037",
    "实验动物学": "https://www.classcentral.com/course/xuetangx-369063",
    "自然保护与生态安全：拯救地球家园": "https://www.icourse163.org/course/JNU-1001929015",
    "建筑环境学": "https://x.08nm.com/course/playview/THU08051001343/9074133/1",
    "环境影响评价": "https://www.bilibili.com/video/BV1MV411g7mj/",
    "宝玉石鉴赏": "https://www.xuetangx.com/course/THU06011001075",
    "中国建筑史——史前至两宋辽金": "https://www.bilibili.com/video/BV1nA411r7Pw/",
    "定格身边的美——数码摄影攻略": "https://www.icourse163.org/course/ZZU-1206695840?tid=1470160464",
    "计算机音乐": "https://x.08nm.com/course/sign/buptP0854002118/",
}

# 公开 B 站分 P，分 P 标题、时长和 cid 来自公开的投稿信息。
BILIBILI = {
    "V_537211": ("BV1nA411r7Pw", 51, 990274317, "B 站单集 · 8:34"),
    "V_537224": ("BV1nA411r7Pw", 59, 990273843, "B 站单集 · 8:38 · 版本待核"),
    "V_208301": ("BV1MV411g7mj", 34, 1186139981, "B 站同课程小节 · 8:08 · 版本待核"),
}
OTHER_EPISODES = {
    "V_325900": ("https://www.youtube.com/watch?v=HygPOIuasB0", "YouTube 同名单集"),
}


def main():
    with (ROOT / "reports" / "shortlist.csv").open(encoding="utf-8-sig", newline="") as file:
        selected = {(row["ccid"], row["video_id"]) for row in csv.DictReader(file)}
    entries = []
    with (ROOT / "work" / "candidates.jsonl").open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            key = row["ccid"], row["video_id"]
            if key not in selected:
                continue
            selected.remove(key)
            course = row["course_name"]
            source = COURSES[course]
            label = "原课程入口 · 进入后选择对应小节"
            embed = None
            if row["video_id"] in BILIBILI:
                bv, page, cid, label = BILIBILI[row["video_id"]]
                source = f"https://www.bilibili.com/video/{bv}/?p={page}"
                embed = f"https://player.bilibili.com/player.html?bvid={bv}&cid={cid}&p={page}&autoplay=0"
            elif row["video_id"] in OTHER_EPISODES:
                source, label = OTHER_EPISODES[row["video_id"]]
            elif course == "建筑环境学":
                label = "第三方单集索引 · 可用性待核"
            elif course in {"实验动物学", "计算机音乐"}:
                label = "第三方课程目录 · 可用性待核"
            entries.append({
                "id": row["video_id"], "title": row["title"], "course": course,
                "category": row["category"], "school": row["school"], "url": source,
                "label": label, "embed": embed, "preview": True,
                "questions": [{"stem": plain(q["stem"].removesuffix("- 未答复").strip()),
                               "options": {code: plain(value) for code, value in q["options"].items()}}
                              for q in row["matches"]],
            })
    embed_order = {video_id: index for index, video_id in enumerate(BILIBILI)}
    entries.sort(key=lambda row: (embed_order.get(row["id"], len(embed_order)),
                                  row["url"] == COURSES[row["course"]]))
    (ROOT / "site" / "preview.js").write_text(
        "window.MOOC_PREVIEWS = " + json.dumps(entries, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8"
    )
    print(f"{len(entries)} previews, {sum(bool(row['embed']) for row in entries)} embeds")


if __name__ == "__main__":
    main()
