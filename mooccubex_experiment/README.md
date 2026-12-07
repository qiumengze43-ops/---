# MOOCCubeX 视频与原题筛选

打开 `site/index.html` 查看在线候选及待核对的原题。能嵌入的公开视频在页内提供播放器，其他资源可点链接打开。正式素材包从 `output/` 导入，需有本地原片、授权和题目审核记录。

`reports/shortlist.csv` 是待核查清单，`work/candidates.csv` 是完整初筛结果。字幕末时间仅用于初筛，真正的 10 分钟限制以原文件时长为准。题干及正确选项与字幕有重合，只能用于定位值得检查的原题。

在工程目录使用以下 PowerShell 命令。下载文件和索引占用约 2.3 GB。

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location).ProviderPath '.uv-cache'
uv sync
uv run python scripts/download.py
uv run python scripts/screen.py
uv run python scripts/shortlist.py
uv run python scripts/build_site.py
uv run python scripts/build_preview.py
```
