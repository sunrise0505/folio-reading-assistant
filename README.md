# 拾页 FOLIO · 外刊阅读与词汇积累

## 项目简介

面向大学生的本地外刊阅读助手。导入英文正文，按段落阅读和查词，把词义连同原句收藏，再用原句填空复习。每次安装使用一份本地 SQLite 数据库。

[提交材料](#提交材料) · [项目开发文档（Word）](docs/拾页FOLIO项目开发与验收文档.docx) · [需求与验收](docs/PRD.md) · [技术架构](docs/ARCHITECTURE.md) · [设计规范](docs/DESIGN.md)

## 功能说明

- 文章库支持阅读三篇原创样文、粘贴正文，以及上传 UTF-8 TXT／Markdown、DOCX 和 PDF。上传后先在导入窗口核对、编辑正文，再保存文章。每篇文章的来源可选填，从常用外刊下拉框选择或手动输入。单个 PDF 上限为 50 MB 和 100 页，单个 DOCX 上限为 10 MB，单个 TXT／Markdown 上限为 400 KB。提取的正文上限为 10 万字符。
- PDF 导入会提取可选中的文字。纯图片页使用本地英文 OCR，识别结果可在导入窗口核对、编辑后保存。旧报纸、低清或双栏扫描件可能需要校对。
- 可同时选多个文件。单个文件内可用 Markdown 一级标题、Word 的「标题／标题 1」，或明确的 `Title:`／`标题：` 与 `---` 分隔线标记文章。无法可靠拆分的文件按整篇预览。预览中可勾选或移除草稿、编辑标题与正文，也可把拆分结果恢复成整份文档。
- 可按照 PDF 的顶层书签和起始页拆分合订文章。文章库每篇文章右侧可删除条目，已收藏的例句和打卡记录会保留。
- 点击文章卡片上的书签可收藏或取消收藏，在「已收藏」中集中查看。文章库也可按添加顺序、正文词数或难度星级排序，排序可与搜索和筛选同时使用。
- 阅读器支持调整字号、行距、段宽，保存段落进度。本地词表收录的固定搭配只在每篇文章首次出现时加下划线，标题也计入。可划选整个短语查释义，或点其中一个词再点「查短语」。短语可以连同原句收藏和复习，未收录的短语可自填释义。
- 阅读工具栏支持「纯英文」和「中英双语」。内置文章配有中文译文。导入文章切换到双语模式后，可逐段生成本地英译中草稿，也可手动填写。机译草稿支持逐段对照、修改、重新生成和确认保存。显示时统一为简体中文，译文排在对应英文段落下。
- 已收藏的词在文章标题或正文的收藏位置保留荧光标记。生词本每个单词或短语占一行，右侧显示收藏的释义与可确认的词性。展开「出处与学习记录」可查看原句、编辑备注、标记掌握度或删除单个义项。顶部按不同单词统计四级、六级、雅思和 GRE 词表收录比例。可组合搜索、筛选、排序，并把当前结果导出为 CSV。
- 复习默认每组 10 词，可在复习设置中调为 1–50 词。两种模式都按单词或短语出一张卡。先根据英文选「认识」「模糊」或「忘记」，再一起显示所有已收藏释义及可确认的词性。选「认识」后可点「继续」确认，或点「记错了」留到下一小轮。「模糊」和「忘记」也会进入下一小轮。经典模式在认词完成后每个词做一道原句填空。一次提交更新该词所有到期义项，打卡计一次复习。
- 文章卡片和阅读页同时显示考试难度参考和 1–5 颗星。四级为 1–2 星，六级为 3 星，雅思为 4 星，GRE 为 5 星。标记低频词已掌握后，可看到个人难度。
- 首次安装依赖需要联网，启动后的导入、样文、查词、复习和打卡均可离线运行。安装相应工具或模型后，OCR、长难句解析和翻译也在本机完成。
- 点击阅读工具栏中的段落计数，可输入段号、预览正文并跳转。跳转后键盘焦点位于目标段落，可继续用方向键选词。
- 长难句解析可从阅读工具栏打开，也可在查词卡片点「解析原句」。面板先显示主句，再逐层解释定语从句、状语从句、非谓语结构和并列关系，标出主语、谓语、宾语、表语与修饰对象。安装本地英文模型后可离线使用。

## 使用方式

按下方步骤启动后，打开 [拾页](http://127.0.0.1:8000/)。在文章库可直接打开三篇原创样文，也可点击「导入文章」并核对预览后保存。

1. 打开样文 *What it means to hold rates steady*，在正文点击或划选 `held`，查看词义和原句，选一至两个义项保存。
2. 进入「生词本」，确认 `hold` 只占一行。展开「出处与学习记录」可核对每个义项的原句和学习状态。
3. 进入「复习」，在经典模式先自评，再输入原文词形 `held`。确认结果显示下次复习日期，该词移出当天队列。
4. 回到文章点击「完成阅读」，再打开「打卡」，核对当天的阅读和复习记录。验证其他功能见[验收流程](#验收流程)。

## 技术栈

| 层次 | 技术及用途 |
| --- | --- |
| 前端 | React、TypeScript、Vite、Tailwind CSS。负责阅读、查词、复习和打卡界面。 |
| 后端 | Python 3.12、FastAPI、Uvicorn、Pydantic。提供 API，并同源提供前端构建结果。 |
| 数据层 | SQLAlchemy 与 SQLite。文章、译文、词汇和复习记录保存在本机。 |
| 文档与模型 | python-docx、pypdf、pypdfium2、OpenCC。可选的 Tesseract、spaCy、Argos 或 HY-MT 提供扫描识别、句法解析和翻译。 |

## 从零启动

### 运行环境

- Python **3.12**、Node.js **24**（含 npm）和近期版本的 Chrome、Edge 或 Firefox。
- 基础流程已在 Apple Silicon Mac 上用 Python 3.12.10 和 Node.js 24.23.0 从干净副本验证。下方也提供 Windows PowerShell 和 Linux 命令。
- 首次安装依赖时需要联网。基础功能可在安装后离线使用。扫描 PDF、长难句解析和自动翻译的依赖见本节后半部分。

### 启动步骤

下载或克隆仓库，在终端进入可见 `README.md`、`backend/`、`frontend/` 和 `requirements.lock.txt` 的项目根目录。然后执行对应系统的命令。

**macOS / Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
npm --prefix frontend ci
npm --prefix frontend run build
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

最后一条命令启动服务。终端显示 `Uvicorn running on http://127.0.0.1:8000` 后，在同一台电脑打开 [本地阅读助手](http://127.0.0.1:8000/)。使用期间保持服务进程运行。按 Ctrl+C 会停止服务，下次从项目根目录执行对应平台的最后一条命令即可重新启动。第一次启动会自动建立数据库并加入三篇原创样文，可直接体验基础流程。

下面三项为按需安装的本地增强功能。

### 启用扫描 PDF 的英文 OCR

按上面的启动步骤安装 Python 依赖，再安装 Tesseract OCR：

- macOS 执行 `brew install tesseract`。
- Debian / Ubuntu 执行 `sudo apt install tesseract-ocr tesseract-ocr-eng`。
- Windows 按 [Tesseract 安装说明](https://tesseract-ocr.github.io/tessdoc/Installation.html)安装，并把 Tesseract 的安装目录加入 PATH。

执行 `tesseract --list-langs`，列表里有 `eng` 即可。安装完成后重启拾页。上传扫描 PDF 时，识别在本机进行。已识别的图片页数会显示在导入预览里。带文字层的 PDF、TXT、Markdown 和 DOCX 可直接导入。

### 启用长难句解析

完成基础安装后，从项目根目录安装英文句法模型。这一步需要联网，安装后解析在本机完成，无需 API Key。

- macOS / Linux：`.venv/bin/python -m pip install -c requirements.lock.txt -r requirements-syntax.txt`
- Windows PowerShell：`.\.venv\Scripts\python.exe -m pip install -c requirements.lock.txt -r requirements-syntax.txt`

启动后选中一句英文，点击阅读工具栏的「长难句解析」。也可以直接打开解析面板，从当前段落选择句子。每次解析一句，最长 1600 个字符。复杂省略、歧义和 OCR 错字可能影响自动标注，面板中的英文片段可与原文交叉核对。缺少模型时，解析面板会提示安装。

### 启用离线英译中

完成基础安装后，在项目根目录执行以下命令。模型下载约 71 MB，文件保存在 `data/models/`。安装后翻译在本机完成，无需联网或配置 API Key。

**macOS / Linux**

```bash
.venv/bin/python -m pip install -c requirements.lock.txt -r requirements-translation.txt
.venv/bin/python -m scripts.install_translation_model
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -m pip install -c requirements.lock.txt -r requirements-translation.txt
.\.venv\Scripts\python.exe -m scripts.install_translation_model
```

如果网络下载中断，可以先下载 [官方模型包](https://argos-net.com/v1/translate-en_zh-1_9.argosmodel)，再在安装模型的命令后加 `--archive "模型文件的路径"`。

打开一篇导入文章，切换到「中英双语」，点「生成中文译文」。可逐段对照原文编辑草稿，再点「保存译文」。导入文章已有译文时，可以重新生成草稿，确认后才会覆盖旧译文。缺少模型时仍可手动添加译文。

#### 可选的高质量离线翻译（Apple Silicon Mac）

1. 下载并解压 [llama.cpp b12758 的 macOS arm64 运行包](https://github.com/ggml-org/llama.cpp/releases/download/b12758/llama-b12758-bin-macos-arm64.tar.gz)，将解压后的整个目录放到项目的 `data/models/hy-mt-1.8b/runtime/`。确认该目录直接包含 `llama-server` 及其动态库。
2. 下载 [HY-MT1.5-1.8B Q4_K_M 权重](https://huggingface.co/tencent/HY-MT1.5-1.8B-GGUF/blob/265b2e615a7dc9b06c435dc878829ad99a512ba2/HY-MT1.5-1.8B-Q4_K_M.gguf)（约 1.13 GB），保存为 `data/models/hy-mt-1.8b/model.gguf`。权重 SHA-256 为 `4383ac0c3c8e476de98ff979c2a3f069f8c4fb385e7860cf2d28da896cc477c7`。
3. 按现有步骤启动拾页。它会在生成草稿时按需启动本地翻译进程，逐段生成简体中文译文。长文章需要稍等。安装后无需联网或 API Key。未安装此模型时使用上方轻量方案。要强制使用轻量版，可以在后端启动命令前加 `FOLIO_TRANSLATION_ENGINE=argos`。

### 常见启动问题与数据存放

如果浏览器显示「连接被拒绝」，回到终端检查启动命令是否报错或已经退出。如果页面提示需要构建前端，在项目根目录运行 `npm --prefix frontend run build`（Windows PowerShell 使用 `npm.cmd --prefix frontend run build`），然后重新启动服务。如果启动时显示端口已占用，可改用 `--port 8001` 并访问对应端口。希望用空白记录自验时，按[架构文档中的独立验收步骤](docs/ARCHITECTURE.md#运行与数据存放)启动，并打开该步骤给出的地址。

学习数据默认保存在项目根目录的 `data/reading.sqlite3`。阅读排版偏好存在当前浏览器。想保留学习记录时，停止服务后备份数据库文件即可。不同电脑上各自启动的应用有各自的数据。首次验收建议保留默认的本机绑定地址，个人验收可另用独立端口和 SQLite 文件。

## 验收流程

1. 打开文章库，确认能看到三篇样文。导入一篇自己的英文文本，段落之间空一行，确认标题和正文正确显示。
2. 打开样文 *What it means to hold rates steady*，在正文查 `held`，保存两个义项。再收藏一次同一义项和位置，核对同一出处只记一次。
3. 在生词本中确认 `hold` 只显示一行且右侧列出收藏释义。展开「出处与学习记录」，编辑备注并从例句跳回原文。按文章筛选后可导出当前结果。
4. 打开「复习」，为 `hold` 选择「认识」，查看全部收藏释义后点「记错了」。下一小轮重新认词，再进入原句填空，填写 `held`。确认只记一次复习，当前词离开到期队列。另存一个待复习词即可单独验证翻卡模式。
5. 回到文章底部点击「完成阅读」。打开「打卡」，确认当天有打卡，完成文章数和复习次数各增加一次。
6. 滚动到文章中间一段，停止并重启服务。在文章库重开原文，确认定位到之前的段落，生词和打卡仍在。可在另一台电脑从第一条安装命令重新验证。
7. 启用长难句解析后，打开样文 *The quiet value of urban shade*，点工具栏的「长难句解析」，选择一句英文。核对主谓和修饰关系，再从查词面板点击「解析原句」，确认两条入口显示各自选中的句子。
8. 启用离线英译中后，对两段原文生成简体草稿。逐段核对并保存，重新打开文章确认保存成功。再次生成草稿后取消，确认保留原先保存的内容。

## 开发与测试

- 运行 `npm --prefix frontend run dev` 开启前端热更新，同时保持后端在 8000 端口运行。Vite 将 `/api` 转发到后端。API 文档可在本地服务的 `/docs` 查看。
- macOS / Linux 执行 `.venv/bin/python -m pytest -q`。Windows 执行 `.\.venv\Scripts\python.exe -m pytest -q`。测试使用临时数据库。
- 在项目根目录执行 `node --experimental-strip-types --test tests/test_vocabulary.mjs`，验证生词合并、筛选、排序、CSV 特殊字符和公式前缀处理。使用支持类型擦除的 Node.js 22.6+ 或 24。

难度使用词频排名达到 3500 的已识别词占正文词数的比例，并用平均句长及至少 23 词的句子比例修正。分值为低频词百分比 + 0.8 × 超出 12 词的平均句长 + 0.1 × 长句百分比。3 分起为 2 星，6 分起为六级（3 星），13 分起为雅思（4 星），24 分起为 GRE（5 星）。6 分以下标为四级。这是本应用的相对阅读难度估算，无法与考试原卷或官方分数换算。个人分级会从低频词计数中扣除已掌握词元。词频覆盖率低时，等级仅供参考。

认词自评决定第一阶段的重试顺序。原句拼写答错或跳过会清空连续答对次数，次日再练。连续拼写正确的复习间隔为 2、4、7、14、30 天，之后保持 30 天。连续拼写正确三次可标记为已掌握，也可以手动修改。打卡按运行服务的电脑本地日期统计。每篇文章首次完成只记一次，每张到期卡片一次提交只记一次。

## 提交材料

通过本项目的 GitHub 仓库链接提交作品。仓库集中提供源码、项目演示视频、开发文档和团队成员参与度排名。

| 材料 | 仓库位置 |
| --- | --- |
| 开发文档 | [Word 提交版](docs/拾页FOLIO项目开发与验收文档.docx) · [Markdown 阅读版](docs/PROJECT.md) |
| 演示视频 | [拾页功能演示（MP4，5 分 25 秒）](docs/demo.mp4) |
| 成员参与度排名 | [成员排名与分工](docs/CONTRIBUTORS.md) |

演示视频使用较早版本的界面和示例数据。当前提交版首次启动提供三篇原创样文，复现流程见[使用方式](#使用方式)。

上传项目根目录的 `README.md`、`docs/`、`backend/`、`frontend/`、`scripts/`、`tests/`、`requirements*.txt` 和 `.gitignore`。**`backend/data/` 是随项目提供的样文、词表和许可所必需的目录。** 包管理器使用 `requirements.lock.txt` 与 `frontend/package-lock.json` 重建依赖。

项目根目录的 `data/` 存放本机数据库和可选模型。`.gitignore` 同时排除了依赖目录、环境配置、缓存和前端构建产物。通过 Git 上传时保留本机的 `.git/` 以继续维护仓库。

## 成员参与度排名与分工

1. **郭宗鑫**负责项目整体方案和主要功能开发，包括文章导入与 OCR、阅读器与划词查词、生词收藏、词汇复习、阅读打卡、本地翻译及长难句解析。负责功能集成、手动验收和提交文档整理。
2. **韩承谕**负责阅读器的段落导航，实现按段跳转。负责生词本的筛选、排序和 CSV 导出功能。
3. **李宏宇**负责文章库的收藏和排序功能，并录制项目演示视频。

## 来源和许可

React、Vite、Tailwind CSS 使用 MIT 许可，TypeScript 使用 Apache-2.0 许可。 [React](https://github.com/facebook/react/blob/main/LICENSE) · [Vite](https://github.com/vitejs/vite/blob/main/LICENSE) · [Tailwind CSS](https://github.com/tailwindlabs/tailwindcss/blob/main/LICENSE) · [TypeScript](https://github.com/microsoft/TypeScript/blob/main/LICENSE.txt)

FastAPI、SQLAlchemy 和 Pydantic 使用 MIT 许可，Uvicorn 使用 BSD-3-Clause 许可，SQLite 源码属于公有领域。 [FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE) · [SQLAlchemy](https://github.com/sqlalchemy/sqlalchemy/blob/main/LICENSE) · [Pydantic](https://github.com/pydantic/pydantic/blob/main/LICENSE) · [Uvicorn](https://github.com/Kludex/uvicorn/blob/main/LICENSE.md) · [SQLite](https://sqlite.org/copyright.html)

- 词典和词形索引由 [ECDICT](https://github.com/skywind3000/ECDICT) 的 `ecdict.csv` 生成。选入按词频排名前 25,000 范围内、有英汉释义的词元，约 24,500 条，保留原项目 [MIT 许可证](backend/data/ECDICT-LICENSE.txt)。另有少量样文释义调整。生成脚本在 `scripts/build_dictionary.py`。
- 常见固定搭配及释义和内置文章的中文译文随项目提供，见 [短语词表](backend/data/phrases.tsv)和[内置译文](backend/data/article_translations.json)。
- 首页的城市街景与图书馆实拍采用 Unsplash License 和 CC BY 4.0。摄影者、原图和许可见[文章封面来源](docs/DESIGN.md#文章封面来源)。
- 三篇内置样文由拾页编写。界面图标使用 [Lucide](https://github.com/lucide-icons/lucide)（ISC）。应用框架和库的版本见 `frontend/package-lock.json` 和 `requirements.lock.txt`。
- 长难句解析使用可选的本地 [spaCy](https://github.com/explosion/spaCy)（MIT）与英文 [en_core_web_sm 3.8.0 模型](https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0)（MIT）。中文说明基于句法标签和原句片段组织。
- 译文简繁转换使用 [OpenCC](https://github.com/BYVoid/OpenCC)（Apache-2.0），在本机完成。
- 高质量离线翻译可选用腾讯 [HY-MT1.5-1.8B Q4_K_M](https://huggingface.co/tencent/HY-MT1.5-1.8B-GGUF)（[腾讯混元社区许可](https://github.com/Tencent-Hunyuan/HY-MT/blob/main/License.txt)）与 [llama.cpp](https://github.com/ggml-org/llama.cpp)（MIT）。模型权重与运行包由用户下载，保存在 Git 忽略的 `data/models/`。
- 离线英译中使用 [Argos en→zh 1.9](https://github.com/argosopentech/argospm-index/blob/main/index.json)，由 Jörg Tiedemann 和 Santhosh Thottingal 的 OPUS-MT 模型转换而来。包内说明将上游模型标为 CC BY 4.0，安装时保留该说明。运行依赖为 [CTranslate2](https://github.com/OpenNMT/CTranslate2)（MIT）和 [SentencePiece](https://github.com/google/sentencepiece)（Apache-2.0）。
- 文档提取使用 [python-docx](https://pypi.org/project/python-docx/)（MIT）和 [pypdf](https://pypi.org/project/pypdf/)（BSD-3-Clause）。
- 扫描 PDF 使用 [pypdfium2](https://pypi.org/project/pypdfium2/) 渲染（BSD-3-Clause / Apache-2.0 及依赖许可）、[Pillow](https://pypi.org/project/Pillow/) 处理图片（MIT-CMU）、[Tesseract](https://github.com/tesseract-ocr/tesseract) 本地识别（Apache-2.0）。

## AI 工具使用声明

### 开发阶段

| 工具名称 | 使用环节 | 人机协作方式 |
| --- | --- | --- |
| Kimi | 初版需求与技术方案 | 用于整理候选功能和实现方案。参赛者据此确定题目范围和验收目标。 |
| ChatGPT 与 Codex | 同类项目调研、方案讨论、代码编写与调整、回归测试、文档整理 | 参赛者提出具体需求并确认取舍，例如本地存储、保留两种复习模式、同词合并释义和取消试卷专用导入。工具参与实现与调试。参赛者在本机试用，反馈问题并确认手动验收通过。 |

团队的核心编码与实质性修改见[成员参与度排名与分工](#成员参与度排名与分工)。

### 应用运行时

扫描件 OCR 使用 Tesseract，长难句解析使用 spaCy 英文模型，机器译文由 Argos 或 HY-MT 生成。以上工具或模型安装后在本机处理文章。OCR 结果可在导入预览中修改，机器译文经用户逐段核对后保存。
