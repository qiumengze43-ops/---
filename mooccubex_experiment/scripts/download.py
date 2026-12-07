"""Download the course-only files from the MOOCCubeX distribution."""

import concurrent.futures
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://lfs.aminer.cn/misc/moocdata/data/mooccube2/"
FILES = (
    "entities/course.json", "relations/course-field.json", "entities/school.json",
    "relations/course-school.txt", "relations/video_id-ccid.txt",
    "entities/video.json", "relations/exercise-problem.txt", "entities/problem.json",
)


def download(name):
    target = ROOT / "raw" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(Request(BASE + name, headers={"Range": "bytes=0-0"}), timeout=30) as response:
        expected = int(response.headers["Content-Range"].rsplit("/", 1)[1])
    part = target.with_suffix(".part")
    if not target.exists() or target.stat().st_size != expected:
        offset = part.stat().st_size if part.exists() else 0
        if offset < expected:
            with urlopen(Request(BASE + name, headers={"Range": f"bytes={offset}-{expected - 1}"}), timeout=60) as response:
                if response.status != 206 or response.headers.get("Content-Range") != f"bytes {offset}-{expected - 1}/{expected}":
                    raise ValueError(f"Unexpected range for {name}")
                with part.open("ab") as out:
                    while chunk := response.read(1024 * 1024):
                        out.write(chunk)
        if part.stat().st_size != expected:
            raise ValueError(f"Incomplete file {name}")
        part.replace(target)
    with target.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    print(name, expected, flush=True)
    return {"file": name, "bytes": expected, "sha256": digest, "url": BASE + name}


def main():
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {pool.submit(download, name): name for name in FILES}
        for job in concurrent.futures.as_completed(jobs):
            try:
                results.append(job.result())
            except (OSError, ValueError, KeyError) as exc:
                print(jobs[job], exc, flush=True)
                results.append({"file": jobs[job], "error": str(exc)})
            (reports / "download_manifest.json").write_text(
                json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
            )
    return int(any("error" in row for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
