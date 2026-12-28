---
name: ye17-fork-repo
version: "1.0.0"
display_name: 叶十七 GitHub Fork 品牌化流水线
display_name_en: Ye Shiqi GitHub Fork and Rebrand Pipeline
description: |-
  fork 别人的 GitHub 仓库或 skill，改造成叶十七（ye17-）品牌并推送到自己的 GitHub，同时保留持续同步上游更新的能力。用于「fork 这个仓库/skill」「把别人的项目改成我自己的」「改名成 ye17-xxx 上传到自己 GitHub」「检查/修复 GitHub 环境」「拉取上游更新」「同步 fork」「fork 后怎么跟原作者更新」等任务；包含 GitHub 环境自检与修复（代理探测与配置、git 连通性、凭据、fork 状态、嵌套仓库检查）、让用户自己命名 fork 后的仓库、用已存 GitHub 凭据自动 fork/改名/设默认分支（无需 gh 或网页手动点 fork）、main 上游镜像 + 品牌分支双分支模型、许可证与署名合规、WorkBuddy skill 的目录联接安装与校验、一键同步上游脚本。
description_zh: |-
  fork 别人的 GitHub 仓库或 skill，改造成叶十七（ye17-）品牌并推送到自己的 GitHub，同时保留持续同步上游更新的能力。用于「fork 这个仓库/skill」「把别人的项目改成我自己的」「改名成 ye17-xxx 上传到自己 GitHub」「检查/修复 GitHub 环境」「拉取上游更新」「同步 fork」「fork 后怎么跟原作者更新」等任务；包含 GitHub 环境自检与修复（代理探测与配置、git 连通性、凭据、fork 状态、嵌套仓库检查）、让用户自己命名 fork 后的仓库、用已存 GitHub 凭据自动 fork/改名/设默认分支（无需 gh 或网页手动点 fork）、main 上游镜像 + 品牌分支双分支模型、许可证与署名合规、WorkBuddy skill 的目录联接安装与校验、一键同步上游脚本。
description_en: |-
  Fork someone else's GitHub repo or WorkBuddy skill, rebrand it under the ye17- prefix, push it to the user's own GitHub fork, and keep syncing upstream updates. Covers GitHub environment checks and fixes (proxy detection, git connectivity, credentials, fork status, nested-repo check), letting the user name the forked repo, automatic fork/rename/default-branch setup via the GitHub API with stored credentials (no gh CLI required), a main-mirror plus brand-branch model, license/attribution compliance, junction install and validation for skills, and a one-click sync-upstream script.
agent_created: true
---

# 叶十七 · GitHub Fork 品牌化流水线

把「fork 别人的仓库 → 改成自己的 ye17- 品牌 → 推到自己 GitHub → 以后还能持续拉上游更新」这一整套流程固化下来。fork（而不是 clone）是为了保留父子关系：能 Sync、能向上游提 PR，也能随时把上游更新合回来。

## 先读这些参考

按需读取，不要一次全塞进上下文：

- `references/fork-playbook.md`：**主流程** 0–9 阶段的完整命令与判断（先读它再动手）。
- `references/env-troubleshooting.md`：GitHub 连不上、代理、凭据弹窗、大仓库推送慢、改名重定向、rebase 冲突等排障。
- `references/brand-rebrand.md`：命名映射、许可证合规、skill 与普通仓库两套改造清单、残留检查。
- `scripts/env_check.py`：环境自检与修复（只依赖标准库）。
- `scripts/github_api.py`：用本机已有 GitHub 凭据（`GITHUB_TOKEN` 或 git credential）调 GitHub API，自动 `fork`、`rename`、`set-default-branch`、`info`；不打印 token，只依赖标准库。
- `assets/*.tpl`：`sync-upstream.bat`、`first-push.bat`、`README.md`、`NOTICE.md` 四个模板，填占位符后写入目标仓库。

## 核心原则

1. **必须 fork，不能直接 clone 上游**：clone 只是本地拷贝，GitHub 上无父子关系、不能同步。
2. **先检测环境，再动手**：所有网络/git 操作前先跑 `env_check.py`，不要假设 GitHub 能连上。
3. **名字让用户定，且必须给 3 个候选**：fork 后的仓库名统一 `ye17-` 前缀，但最终叫什么由用户决定。执行时先读懂上游仓库是做什么的，给出 **3 个候选名**（每个附一句命名理由），让用户三选一或自己输入；不得只给一个名字，也不得擅自替用户决定。用户已明确给出名字时直接采用。
4. **双分支**：`main` 永远只做上游镜像（只快进、不提交）；品牌改动全在品牌分支（默认 `ye17`）。
5. **保留署名**：原 `LICENSE` 原样保留，`NOTICE.md` 保留原作者署名并注明改动；不把别人的作品说成原创。
6. **能自动完成的不要推给用户**：只要本机有 GitHub 凭据（或 `GITHUB_TOKEN`），fork、改名、设默认分支都用 `scripts/github_api.py` 自动完成，不依赖 `gh`，也不要求用户去网页点 fork；只有完全没凭据时才让用户在浏览器完成一次登录或点 fork，并在交付里写清这一步。

## 工作流

### 1. 确认四件事

开工前问清或从上下文确认：上游仓库 URL；**fork 后的新名字**（必须给出 3 个 `ye17-` 前缀候选并附理由，让用户选一个或自己输入，例如 `ian-xiaohei-illustrations` → `ye17-article-illustrations`）；本地放哪（推荐 `D:\叶十七的AI工作台\ye17-skills\<新名字>`，不要放进别的 git 仓库里）；是不是 WorkBuddy skill（决定要不要改 SKILL.md 与做目录联接）。用一次提问把这几项问完，别来回追问。

### 2. 环境自检与修复

```bash
python "<本技能目录>/scripts/env_check.py" --upstream <上游URL> --fork-name <新名字> --dest "<计划父目录>" --fix
```

按输出逐项处理：`[FIX]` 已自动修复；`[ACTION]` 需要执行（如开启代理客户端；`fork missing` 用下面的 `github_api.py fork` 自动创建）；`[WARN]` 在交付里说明。`fork missing` 是尚未 fork 的提示，不等于环境不能用，第 3 步会自动补上。代理端口探测、失效代理清理、凭据与 fork 识别细节见 `env-troubleshooting.md`。

### 3. fork 与克隆

先尝试自动 fork（本机凭据或 `GITHUB_TOKEN` 可用时无需 `gh`，也无需用户点网页）：

```bash
python "<本技能目录>/scripts/github_api.py" fork --upstream <上游URL> --name <新名字>
```

脚本会：确认登录用户 → 已有同名 fork 则复用、之前按原名 fork 过则改名、否则直接按 `<新名字>` 创建并等就绪；随后输出 `fork=true`、`parent` 与默认分支，必须核对 parent 是上游。若脚本提示没有凭据，再请用户到 `https://github.com/<owner>/<repo>/fork` 把 Repository name 填成新名字点 Create fork（已装 `gh` 且登录时也可用 `gh repo fork ... --clone=false --remote=false`）。

克隆自己的 fork 到目标目录，加 `upstream` 远端并把它的 push URL 设为 `no_push`，`git fetch upstream`，切出品牌分支：

```bash
git clone https://github.com/<user>/<新名字>.git
cd <新名字>
git remote add upstream https://github.com/<owner>/<repo>.git
git remote set-url --push upstream no_push
git fetch upstream && git switch -c <品牌分支>
```

### 4. 品牌化改造

按 `brand-rebrand.md` 执行。skill 类：技能子目录名 = frontmatter `name`，改 `name/display_name/description`、`agents/openai.yaml` 里的 `$新名`，删上游个人品牌示例，重写 README/NOTICE，保留 LICENSE；普通仓库：README + NOTICE + 去个人二维码，不动源码。提交品牌改造并打 tag（`ye17-v1.0.0`），品牌提交单独成块。

### 5. 推送并设默认分支

```bash
GIT_TERMINAL_PROMPT=0 git push -u origin <品牌分支>
git push origin --tags
```

大仓库经代理可能 1–2 分钟只传 4–5MB，别提前判失败；用 `git ls-remote --heads --tags origin` 复核。首次无凭据时，用 `assets/first-push.bat.tpl` 生成 `first-push.bat` 让用户双击完成一次登录；不要在对话里索要密码或 token。推送后自动把默认分支设为品牌分支（不需要用户去 Settings）：

```bash
python "<本技能目录>/scripts/github_api.py" set-default-branch --repo <user>/<新名字> --branch <品牌分支>
```

已装且登录 `gh` 时也可 `gh repo edit <user>/<新名字> --default-branch <品牌分支>`；脚本没凭据时才请用户在 GitHub Settings 里改。

### 6. 同步上游与安装

把 `assets/sync-upstream.bat.tpl` 填好写到**仓库根目录**并命名 `sync-upstream.bat`（脚本内用 `cd /d "%~dp0"`，只需替换 `<BRAND_BRANCH>`，上游默认分支不是 `main` 时同步替换 `main`/`upstream/main`）。脚本不切到 `main`，而是用 `git fetch upstream main:main` 原地快进本地 `main` 再 push / rebase，避免脚本随切分支消失导致 cmd 报 `The batch file cannot be found.`。技能库的「同步」按钮会按「Skill 目录 → 仓库根目录 → ye17-skills 根目录」查找这个脚本，放仓库根目录最稳；不要放 `ye17-skills` 公共父目录，多个仓库会互相覆盖。提醒用户：默认分支变成品牌分支后不要点网页 Sync fork，统一双击该脚本。skill 类仓库用目录联接安装到 `~/.workbuddy/skills/<新名字>` 并跑 `quick_validate.py` 校验通过（路径随 WorkBuddy 版本变，找不到用 Glob 搜 `**/skill-creator/scripts/quick_validate.py`）。

### 7. 交付

汇报：本地路径、远端地址、分支与 tag 状态、还需要用户做的动作（没有就写无需操作）、同步上游的方法、改动文件清单；把仓库位置、分支模型、代理端口记进当天 `.workbuddy/memory/YYYY-MM-DD.md`。

## 红线

- 不把上游 clone 当 fork 用，不向 `upstream` 推送，不在 `main` 上提交品牌改动。
- 不删除或改写原 `LICENSE`；不隐藏作者署名；GPL 类不改协议。
- 不擅自替用户决定仓库名；不把仓库 clone 进另一个 git 仓库的工作区而不加忽略。
- 不用网页 Sync fork 合并上游（默认分支改过之后）。
- 交付前必须确认远端真实状态（`git ls-remote` 或 GitHub API），不能只凭本地命令输出。
