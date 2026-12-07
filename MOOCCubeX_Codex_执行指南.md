# MOOCCubeX 中文视频与原始题库获取指南

> 给 Codex 的完整执行任务书｜适用 Windows + VS Code，也兼容 Linux/WSL｜2026-12-07

## 1. 任务目标

请实际执行数据获取、建立索引、匹配题目、寻找并下载有权使用的原始中文视频、验收和打包。不需要制作实验网页，不需要训练模型，不需要翻译或配音。最终交付六套素材：科普、艺术、数学各两套；另外尽量每类准备一套备选。先找到至少每类五个元数据候选，再按可获取性和题目质量排序，不要一开始下载大量视频。

本任务对应《网课倍速与自动字幕对实际观看效率的影响》课程实验：6名参与者、6段视频、1/1.5/2倍速、字幕开关、每段10道单选题、限时5分钟。实验材料是原生普通话视频和原始中文试题，不使用机器汉化材料。

### 硬性验收条件

- 视频原始语音为普通话，保留原讲解、画面及速度；无持续不可关闭的硬字幕（标题、图表、术语和公式允许）。
- 优先原时长 480–660 秒；候选初筛可放宽至 300–720 秒，最终尽量六段时长相近，放宽时明确报告。不得为了凑时长随意剪接。
- 每段至少10道不重复、答案明确的原始中文单项选择题，优先四选一；题目仅靠该段视频即可作答，且能在5分钟内完成。未凑够10题不得伪装成合格；不自动生成补题。
- 每类两段不同视频，按 `ccid` 去重；尽量选择陌生且无需复杂先修知识的题材，尤其避开统计专业本科生熟悉的基础概率、微积分等内容。
- 原始视频必须本地实际可播放、有音轨、合法可取得用于本次实验的普通视频文件；仅找到课程页面、App 私有缓存、字幕或网页链接不算完成。
- 必须保留题目ID、原始选项及答案、来源、视频匹配证据、许可或授权状态。六套均满足方可宣告完成。

## 2. 官方资料与已知限制

- 项目：https://github.com/THU-KEG/MOOCCubeX
- 中文 README：https://github.com/THU-KEG/MOOCCubeX/blob/main/README-cn.md
- 字段说明：https://github.com/THU-KEG/MOOCCubeX/blob/main/docs/course-cn.md
- 官方下载脚本：https://github.com/THU-KEG/MOOCCubeX/blob/main/scripts/download_dataset.sh
- 学堂在线：https://www.xuetangx.com/
- 项目问题反馈：https://github.com/THU-KEG/MOOCCubeX/issues

官方 README 列出 4,216 门课程、230,263 个视频记录和 358,265 个习题组。视频实体主要是标题和字幕，**不是原始视频文件**；公开文档没有承诺从 `ccid` 直接获得 MP4 的接口。`context_id` 是相关 leaf_id 的数组，不可直接当成 `video_id`。同章节不代表一对一对应。旧课程可能已改版或下架。官方数据文件下载可用性、真实字段类型、平台视频可下载性均需运行验证。

## 3. 环境和项目结构

建议 Python 3.11、16GB以上可用磁盘空间（原始文件约2GB，加索引、缓存和视频）；无需 GPU，若进行本地语音核对则 GPU 可选。安装 Git、FFmpeg（含 ffprobe）、Python。Windows 可使用以下 PowerShell 命令：

```powershell
mkdir mooccubex_experiment
cd mooccubex_experiment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install requests tqdm ijson orjson beautifulsoup4 jieba rank-bm25
ffmpeg -version
ffprobe -version
```

Linux: 使用 `python3 -m venv .venv`，`source .venv/bin/activate`，`python -m pip ...`。Windows 也可使用 uv 或 WSL，避免因 PowerShell 激活策略而停工。Codex 负责检查依赖并锁定实际版本。仅需文本检索时不安装 PyTorch。可选本地 ASR 使用 faster-whisper，单独环境安装。

```text
mooccubex_experiment/
  raw/                 # 官方数据，保持原样
    entities/
    relations/
  scripts/             # Codex 实际编写的脚本
  work/                # SQLite索引、候选及证据
  incoming/            # 已授权用户提供的原始视频
  output/
    science_01/ science_02/
    art_01/ art_02/
    math_01/ math_02/
    reserve/
  reports/
  config.json
  README.md
```

将 `raw/`、`work/`、`incoming/`、`output/`、`.venv/` 加入 `.gitignore`，不把第三方媒体或题库上传到公开仓库。

## 4. 下载最小数据集

不要直接执行官方的全量下载脚本，会下载大量无关学生行为数据。官方脚本的下载根地址为：

`https://lfs.aminer.cn/misc/moocdata/data/mooccube2/`

必须尝试的文件（大小为官方 README 标称，映射文件大小未标注）：

| 相对路径 | 用途 | 约大小 |
|---|---|---|
| entities/course.json | 课程、资源顺序和章节 | 43 MB |
| entities/video.json | ccid、字幕和时间戳 | 580 MB |
| entities/problem.json | 题干、选项、答案 | 1.2 GB |
| relations/video_id-ccid.txt | V_ ID 到 ccid | 未标注 |
| relations/exercise-problem.txt | Ex_ ID 到 Pm_ ID | 129 MB |
| relations/course-field.json | 学科标注 | 62 KB |
| entities/school.json | 学校名称 | 613 KB |
| relations/course-school.txt | 课程所属学校 | 未标注 |

其中学校和学科补充表若缺失，可以从课程元数据或官网补齐；关键三张实体表和视频映射不能无声跳过。若 exercise-problem 文件失败，可以在验证 `problem.exercise_id` 完整后用其重建映射，并标记来源。

PowerShell 下载示例（实际执行并生成日志；链接来自官方脚本，未在本指南环境下载验证）：

```powershell
$base = 'https://lfs.aminer.cn/misc/moocdata/data/mooccube2'
$files = @('entities/course.json','entities/video.json','entities/problem.json',
  'relations/video_id-ccid.txt','relations/exercise-problem.txt',
  'relations/course-field.json','entities/school.json','relations/course-school.txt')
foreach ($f in $files) {
  $dest = Join-Path 'raw' $f
  New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
  if (Test-Path $dest) { Write-Host "Already present, validate: $dest"; continue }
  curl.exe --fail --location --retry 3 --retry-delay 3 --connect-timeout 30 `
    --continue-at - --output "$dest.part" "$base/$f"
  if ($LASTEXITCODE -eq 0) { Move-Item "$dest.part" $dest }
  else { Write-Warning "Download failed: $f" }
}
```

Linux 可用 `curl -fL --retry 3 -C - -o raw/...part URL`，完成后改名。如果服务器不支持 Range，则仅在确认失败原因后删除该 `.part` 并从头重试。禁止将网页错误内容当成 JSON。核对响应状态、文件大小、实际格式，计算 SHA256（本地完整性记录，不声称官方校验值），保存 `reports/download_manifest.json`。失败时检查官方 README 的当前链接、网络和仓库 issue；不使用来历不明的镜像、不无限重试、不下载学生个人信息或行为日志。

## 5. 检查实际数据格式和建索引

Codex 编写 `scripts/inspect_data.py`，首先只读取文件头部、抽样记录和字段统计。扩展名 `.json` 不保证是 JSON 数组：可能是 JSONL、数组或对象。JSONL 按行解析，数组用 ijson，若为对象则根据实际结构流式处理。禁止一次性 `json.load` 1.2GB 的题目表。

官方文档描述的字段（实际类型需抽样核对）：

| 表 | 关键字段 |
|---|---|
| course | `id, name, about, field, prerequisites, resource` |
| course.resource 中的元素 | `resource_type, resource_id, chapter, titles` |
| video | `ccid, name, start, end, text`（后三个是字幕相关数组） |
| problem | `id, exercise_id, language, title, content, option, answer, score, type, typetext, location, context_id` |
| video_id-ccid | TSV，左侧 V_ 视频ID，右侧 ccid |
| exercise-problem | TSV，左侧 Ex_ 习题组ID，右侧 Pm_ 问题ID |
| course-field | `course_id, course_name, field` |
| course-school | TSV，课程ID与学校ID |

README 中习题映射为 `.txt`，课程说明的一处正文写成 `.json`，应以官方脚本及真实文件为准。不要依据字段名字猜测选项、答案编码（A/B、数字、文本或数组）；先输出若干实际样例和统计，编写针对真实样例的解析测试。

`start/end` 的时间单位先抽样检查，并用可访问视频时长校准；不要无条件认定为秒。最后一条字幕结束时间只能作为时长估计，最终以 ffprobe 为准。

建立 SQLite（WAL，分批提交）或等价本地索引：courses、resources（保留原顺序 pos）、video_map、videos（字幕原文及估算时长）、exercise_problem、problems。ID 建索引；对映射缺失、重复或不一致的行计数和日志。记录 `course_id`、`video_id`、`ccid`、`exercise_id`、`problem_id` 全链路。若需要可选概念辅助索引，官方文件 `relations/concept-video.txt` 和 `relations/concept-problem.txt` 可再下载；它们只能提供相关性，不证明一道题可由视频回答。

## 6. 候选课程和视频筛选

编写 `scripts/select_candidates.py`：

1. 根据课程名、课程简介、学科标签和先修条件识别三类。科普关键词：科普、宇宙、天文、地球、生命、生物、环境、材料、自然科学、食品科学。艺术：艺术概论、艺术鉴赏、美术、绘画、建筑艺术、音乐鉴赏、设计史。数学：数学思想、数学文化、数学史、图论、分形、拓扑、组合数学、非欧几何。关键词是检索种子而非真实课程名称。
2. 按 `course.resource` 顺序遍历视频；`resource_type=video` 的 V_ ID 通过映射表转到 ccid，再取字幕。
3. 去掉没有字幕、时间轴异常、明显非中文、显著过长过短的候选。中文字幕不能证明中文语音，实际下载后再次核对。
4. 记录课程所属学校、视频标题路径、章节及同章节习题组位置。优先同课程相邻习题、同知识点和视频标题路径一致的候选；不要让全章测验自动成为该视频题库。
5. 先输出每类至少20个候选（若实际不足则输出全部），优先 8–11 分钟且至少10个潜在单选题。候选不要全来自同一个课程主题。选取每类前5个进入人工/语义核验。

输出 `work/candidates.csv`（UTF-8 BOM 便于 Excel 打开），字段含 category、course_id、course_name、school、video_id、ccid、chapter、titles、estimated_duration_sec、subtitle_language、candidate_exercise_ids、potential_mcq_count、score、reason。

## 7. 原始题目匹配与质量检查（核心）

### 7.1 关联流程

```text
course.resource(video V_)
  -> video_id-ccid -> video(ccid) -> timed transcript
course.resource(exercise Ex_)
  -> exercise-problem -> problem(Pm_)
  -> 中文单选过滤 -> 与该视频字幕做证据匹配
```

每个视频优先搜索同一标题层级、视频之后相邻的练习，再放宽至同一章节，按章节距离、知识点重叠和字幕证据排序。`problem.location` 与 `context_id` 只在实际核对含义后作为附加线索。可用 jieba + BM25 对题干和正确选项检索字幕段落；不要仅因某个正确选项词出现在字幕中就判定匹配。

### 7.2 单选题解析

- 保存原始 JSON，提取题干、选项、答案、类型、来源题ID。用真实 `typetext/type` 样例识别单选，不把多选/判断/填空混入。
- 解析 HTML 时保留有意义的数学符号、公式及图片引用；依赖缺失图片、复杂公式渲染不全的题先排除。
- 中文题目、至少两个有效选项、恰好一个正确选项；优先四选一。答案映射必须可验证，不允许猜测 0/1 基索引。
- 用原始题ID、归一化题干和选项进行去重；不擅自新增、删减干扰选项或改动原答案。可调整显示排版。

### 7.3 证据审核

每题保留时间区间、证据文字、简短解释、题型分类、是否能仅凭常识作答、审核状态。可用本地 LLM/已有 Codex 模型评估，但不使用付费 API，模型判断只能作为初筛。证据必须是原字幕中的真实片段，校验引用确实存在；视觉信息相关题还要检查实际视频帧。无法可靠匹配则拒绝。题目若需要其他视频知识、前置课程或大量推导，一律排除。

建议每段10题大致覆盖记忆5、理解3、简单应用2（优先真实题，不为凑比例造题），覆盖视频不同时间区间；避免十题只考片头的一句话。记录每段未筛选的原始题数量、过滤原因与最终数量。需要至少10道通过的原始题才能进入下载优先列表。

## 8. 获取原始视频（与题库下载分开执行）

官方 MOOCCubeX 未发布原 MP4，本步骤不能简单根据 ccid 拼出 CDN 地址。实现 `scripts/resolve_sources.py` 和 `scripts/acquire_media.py`，先找少量通过题库匹配的候选，不进行全站抓取。

### 8.1 找到正确的公开课程和视频

- 通过课程名、学校、教师（若有）在学堂在线官网及高校公开课网站搜索；进一步搜索视频完整标题、章节标题和一两句独特字幕。
- 对候选记录课程页面 URL、视频页面 URL、当前是否可访问、获取日期、上传者或版权方、开放许可或授权依据。
- 如学堂在线旧课不可用，寻找同一学校/教师正式发布的同版本视频（高校公开课、官方公开媒体页面等）；不因为标题一致就认定同一个视频。
- 利用原字幕中的开头/中段/结尾至少三个锚点核对同版本；新版若删除了关键知识点或时间轴不同，需要重新检查所有题目，否则拒绝。
- 允许使用正常浏览器或 Playwright 进行公开页面查找与检查；遵守平台条款、访问频率限制及权限。验证码、登录等由用户正常完成；不采集账号密码、不将 cookie 或令牌写入报告。

### 8.2 下载路径（按优先级）

1. 版权方提供的官方 MP4 下载按钮、开放媒体下载链接或公开授权课程素材包：直接下载并验证。
2. 使用学校/课程教师提供的有权用于实验的原视频文件，放入 `incoming/`，记录来源与许可。对于允许下载的公开媒体，可使用受平台支持的下载工具。
3. 学堂在线官方 App 如仅提供离线缓存，不能据此推断允许导出 MP4。若只能 App 播放，则列为 `app_only` 并更换候选；如有授权，联系版权方索取独立文件。
4. 无下载许可、需绕过 DRM/付费墙/访问控制、视频已删除、无法确认版本的，一律跳过并找下一候选。不得把字幕重新合成的视频当作原视频。

仅对已验证且有权下载的直接 MP4 地址使用示例命令：

```powershell
curl.exe --fail --location --retry 3 --output incoming/science_01.mp4 "<授权的实际MP4地址>"
ffprobe -v error -show_format -show_streams -of json incoming/science_01.mp4
```

如果得到的是许可允许下载的普通无加密 HLS 公开播放列表，可用 FFmpeg 直接封装；仅在平台/版权方允许且无需绕过限制时使用：

```powershell
ffmpeg -i "<已授权的公开m3u8地址>" -map 0:v:0 -map 0:a:0 -c copy incoming/science_01.mp4
```

占位 URL 不得直接执行；实际地址必须来自经过核验的来源，不编造固定 URL 规则，不破解签名/加密。下载失败保存状态和错误，切换下一候选。

### 8.3 获取后验证

ffprobe 检查时长、音轨、视频轨、编码、分辨率；ffmpeg 完整解码检测损坏。播放抽样开头、中间、结尾，核对普通话与原字幕一致、没有持续硬字幕、没有缺失章节和题目证据。可选用 faster-whisper 对全片转写并比对三个以上字幕锚点；机器匹配仅供初审。保存原视频文件 SHA256，不改变音频内容、帧速率或播放时长。若必须转封装，保留原文件，记录操作和哈希；只有确实需要兼容性时才转码。

## 9. 字幕输出

由官方 `start/end/text` 构造 UTF-8 SRT，确认单位、起止、顺序、与真实视频时间轴匹配，不烧录字幕。输出 `reference.zh.srt`，标注来源是数据集的原字幕；不能直接称其为自动识别字幕。

若试验需要自动字幕，建议使用同一个本地 ASR 模型对所有六段原始普通话音轨生成 `auto.zh.srt`，统一模型、解码参数、标点设置，记录版本；不手动修正自动字幕后再冒称自动字幕。原字幕只作匹配依据。此步骤可选，但最终若用于自动字幕条件必须有独立可开关的自动字幕文件。无字幕条件加载不带字幕的视频，同一视频不生成不同画面版本。

## 10. 输出文件规范

每套目录应有：

```text
output/science_01/
  original.mp4            # 原始视频，或已授权的无内容改动封装版
  reference.zh.srt        # 数据集字幕（时间轴匹配时）
  auto.zh.srt             # 若执行统一ASR生成
  questions.json          # 10道原始单选题和答案，含证据及来源
  questions_student.md    # 仅题干、选项，无答案
  answer_key.md           # 独立答案表
  source.json             # 课程/视频/题目来源及许可
  raw_questions.json      # 选中题的原始数据记录
```

`questions.json` 单题建议结构（以下仅为格式示例，非真实题）：

```json
{
  "problem_id": "<真实Pm_ID>",
  "exercise_id": "<真实Ex_ID>",
  "stem": "<原题>",
  "options": [{"id":"A","text":"<原选项>"}],
  "correct_option_id": "<真实解析后的答案>",
  "original_answer": null,
  "evidence": [{"start_sec": 0, "end_sec": 0, "quote": "<真实字幕证据>"}],
  "review_status": "pending",
  "question_source": "MOOCCubeX"
}
```

实际 options 必须填全，`original_answer` 必须来自原数据；不要交付占位示例。学生版不暴露答案和证据。答案固定或按预设种子打乱选项时必须同步更新答案映射，不因参与者或倍速条件改变题目内容。

`source.json` 记录 category、course_id、video_id、ccid、course_name、video_title、school、course_url、video_page_url、source_type、license_or_permission、permission_status、retrieved_at、actual_duration_sec、audio_language、hard_subtitle_status、version_match_evidence、sha256、question_ids、subtitle_source。

## 11. 执行顺序与断点续跑

以下是 Codex 需要实际创建并运行的 CLI 约定，并非上游项目已有脚本。所有脚本支持 `--help`，可按需调整参数但在 README 记录真实命令。

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py scripts/inspect_data.py --raw raw --report reports/schema.md
& $py scripts/build_index.py --raw raw --db work/mooccubex.sqlite
& $py scripts/select_candidates.py --db work/mooccubex.sqlite --out work/candidates.csv
& $py scripts/match_questions.py --db work/mooccubex.sqlite --candidates work/candidates.csv --out work/matches.jsonl
& $py scripts/resolve_sources.py --matches work/matches.jsonl --out work/sources.jsonl
& $py scripts/acquire_media.py --sources work/sources.jsonl --incoming incoming
& $py scripts/export_materials.py --db work/mooccubex.sqlite --sources work/sources.jsonl --out output
& $py scripts/validate_outputs.py --out output --report reports/qa_summary.md
```

第一轮先做每类一套样例，验证映射、原题答案、媒体获取均可行，再补全每类第二套和备选。每阶段产生清晰状态：`metadata_ready`、`questions_matched`、`source_found`、`permission_confirmed`、`media_downloaded`、`qa_passed`；失败写原因并继续下一候选。SQLite事务、下载临时文件和来源记录支持断点续跑。不因单个文件失败全局重跑，不重复下载已经验收的内容。

## 12. 交付和最终验收

输出 `reports/qa_summary.md` 及 `reports/final_manifest.csv`，每行一套素材：类别、视频标题、时长、课程/学校、真实题数、答案核验数、原视频路径、硬字幕状态、来源/许可、验收状态。附 `reports/rejected_candidates.csv`（实际筛选过的候选及拒绝原因）、`reports/manual_review.md`（仍需人工核对的题、截图/时间点及音画问题）。

检查：

- 科普、艺术、数学各2套，6个唯一 ccid；每套10道真实原题，共60题。
- 视频文件不是空文件、网页、私有缓存或合成音频；能正常完整播放，普通话，符合时长，无硬字幕。
- 题目选项、唯一答案、字幕证据与原始题记录可追溯；不漏答案、不用其他视频的知识点冒充。
- 只有许可/授权得到核实且视频真实下载完成的素材才算完成；需要人工评估的明确列为 provisional，不冒充最终通过。
- 参与正式实验之前，建议另找2–3名不参与正式实验的同学检查难度、是否看视频才能答题、5分钟是否足够。此人工步骤由组员完成，不虚构结果。
- 若最终不足6套，交付已取得的真实素材，并逐类列出差多少套、缺多少题、原视频获取失败原因和最接近的替代候选。不要自行改变实验设计或生成题目填数。

## 13. 直接给 Codex 的执行指令

请完整阅读本指南并立即执行。先核实官方文件是否可下载，建立最小数据索引，确认原视频到字幕、课程到题库的实际映射。优先寻找题库足够且能够合法获得原始中文 MP4 的候选。最终目标不是一份代码或候选名单，而是科普、艺术、数学各两套实际下载到本地的视频与对应10道原始中文单选题（含正确答案和证据）。先做三类样例，再批量完成；自动完成可以完成的操作，只有登录/授权或确实无法获取的素材才需要我配合。不要训练模型、翻译视频、生成补充题目、使用付费 API 或开发实验网站。若无法全部完成，请真实交付已完成的部分及失败日志，不能虚构来源、链接、答案或下载结果。

## 14. 资料核对边界

本指南根据官方中文 README、字段文档及下载脚本编写；命令、数据库结构、筛选阈值、输出目录和验收方案为本任务设计，并非官方提供的现成流水线。编写指南时尚未下载约2GB数据、未实测全部直链、未筛出实际六套题库、未取得任何原视频。特别是原视频授权与可下载性属于独立阻碍，不能保证 MOOCCubeX 最终足够覆盖三类。Codex 执行时务必保留上述限制并报告实测结果。
