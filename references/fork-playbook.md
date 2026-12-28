# fork 全流程操作手册

按阶段执行。每一步失败时先去 `env-troubleshooting.md` 查对应症状，不要硬试。

## 阶段 0 · 确认输入与命名

开工前必须拿到 4 项：

| 输入 | 说明 |
| --- | --- |
| 上游仓库 URL | 只有 `owner/repo` 或页面链接也行，先补成 `https://github.com/owner/repo(.git)` |
| fork 后的新名字 | **必须让用户自己选**（除非用户已明确给出）。先读懂上游仓库是做什么的，给出恰好 **3 个 `ye17-` 前缀候选**，用选项让用户三选一或自己输入 |
| 本地放哪 | 推荐 `D:\叶十七的AI工作台\ye17-skills\<新名字>`（仓库目录），脚本放它的上一级 |
| 是不是 WorkBuddy skill | 决定要不要改 `SKILL.md` / `agents/openai.yaml`、要不要做目录联接与校验 |

命名建议规则：

- 前缀固定 `ye17-`（用户所有 skill / 仓库统一品牌前缀）。
- **每次执行都要给恰好 3 个候选名**，不许只给一个；用 `AskUserQuestion` 把 3 个候选作为选项（header 写「仓库命名」），并在每个选项的 description 里写清命名理由与适用场景，用户可用界面下方的输入框自己起名。
- 3 个候选要拉开角度，不要只是同义词微调，推荐组合：
  1. **直译型**：保留原仓库的识别词，只去旧品牌前缀——`someguy-pdf-tools` → `ye17-pdf-tools`；
  2. **功能型**：按它实际解决的事重新概括，更好念——`pdf-tools` → `ye17-pdf-kit`；
  3. **短词型**：更短更顺口的品牌词，方便口头传播——`ye17-pdftool` / `ye17-forkhq` 一类（保持语义可辨，别为短而猜谜）。
- 推荐的那个放在选项第一位，并在 description 里注明「推荐」及理由。
- 名字只能小写字母、数字、连字符（skill 的 frontmatter 校验要求），12–28 个字符为宜，别用纯数字结尾。
- 升级示例（`ian-xiaohei-illustrations`）：`ye17-article-illustrations`（直译，保留 article illustrations 含义）/ `ye17-blog-illustrations`（功能，强调正文配图场景）/ `ye17-scribble`（短词，点出随手画怪诞草图的调性）。
- 给候选时一次问清：名字 + 是否顺便把 GitHub 仓库名也改成它 + 品牌分支是否用 `ye17`。

## 阶段 1 · 环境自检与修复

```bash
python "<skill_dir>/scripts/env_check.py" \
  --upstream https://github.com/<owner>/<repo> \
  --fork-name <新名字> \
  --dest "<计划放置的父目录>" \
  --fix
```

脚本会逐项给出 `[OK] / [FIX] / [WARN] / [ACTION]`：

- git / gh 是否存在；
- GitHub 直连是否可用，不可用时自动探测环境变量、`git config`、Windows 系统代理、本机常见代理端口（7890/7897/1080/10809…）；
- 写入 `git config --global http.https://github.com.proxy <可用代理>`（`--fix` 时）；
- 用真实 `git ls-remote` 验证 git 是否真的能到 GitHub；直连可用但旧代理配置坏掉时自动 unset；
- 查凭据管理器里有没有 `git:https://github.com`，得到 GitHub 用户名；
- 查 fork 是否已存在（含「fork 后改过名」的反查：去上游 forks 列表按 owner 匹配）；
- 检查目标目录是否落在另一个 git 仓库里（嵌套仓库警告）。

退出码非 0 时，按输出里的 `[ACTION]` 逐条修，修完重跑直到通过。常见故障处理见 `env-troubleshooting.md`。

## 阶段 2 · 创建 fork（如尚未 fork）

优先自动 fork（**不需要 `gh`，也不需要用户手动点网页**）：本机有 GitHub 凭据（`GITHUB_TOKEN`/`GH_TOKEN` 或 git credential 里的已存凭据）时，在技能目录运行：

```bash
python scripts/github_api.py fork --upstream https://github.com/<owner>/<repo> --name <新名字>
```

脚本会从 `git credential fill` 或环境变量取 token（不打印），自动识别登录用户：已有同名 fork 就复用；之前按上游原名 fork 过就改名；没有就按 `<新名字>` 直接创建并等待就绪，最后输出 `full_name`、`fork`、`parent`、`default_branch`。核对 `parent` 必须是上游仓库，`fork` 必须为 true。

- 已装且登录 `gh`：也可 `gh repo fork <owner>/<repo> --clone=false --remote=false`，再 `gh repo rename <新名字> -R <user>/<repo>`。
- 脚本报「没有可用的 GitHub 凭据」时，才让用户打开 `https://github.com/<owner>/<repo>/fork`，**在 fork 页面的 Repository name 里直接填新名字**，点 Create fork；或设置 `GITHUB_TOKEN` 后重跑脚本。
- 已经 fork 过原名的，可 `python scripts/github_api.py rename --repo <user>/<old-name> --new-name <新名字>`，或直接重跑 `fork` 子命令（脚本会自动复用并改名）。
- fork 改名不影响父子关系、`Sync fork` 与向上游提 PR 的资格。

## 阶段 3 · 克隆并建立两条分支

```bash
mkdir -p "<父目录>" && cd "<父目录>"
git clone https://github.com/<user>/<新名字>.git
cd <新名字>
git remote add upstream https://github.com/<owner>/<repo>.git
git remote set-url --push upstream no_push
git fetch upstream
git switch -c <品牌分支，默认 ye17>
```

要点：

- 仓库不要 clone 进另一个 git 仓库的工作区内部（Obsidian vault 等）；必须放里面时，先对外层 `.gitignore` 加 `/目录名/`。
- `upstream` 的 push URL 设成 `no_push`，彻底杜绝误推到原作者仓库。
- 确认 `git remote -v`：`origin` 指向你的 fork，`upstream` fetch 指原作者、push 为 `no_push`。

## 阶段 4 · 品牌化改造并提交

按 `brand-rebrand.md` 的清单改。改完：

```bash
git add -A
git commit -m "feat(ye17): rebrand to <新名字> and switch to Ye Shiqi brand"
git tag ye17-v1.0.0
git log --oneline --decorate -3
```

- 品牌改动单独成 1–3 个 commit，方便后续 rebase 时识别自己的补丁。
- 开 `git config --global rerere.enabled true`，重复冲突自动复用解法。
- 如果只是普通代码仓库（非 skill）：仍要重写 `README.md`、补 `NOTICE.md`、保留 `LICENSE`，但**不要改上游源码**，把改造限制在文档/品牌素材层。

## 阶段 5 · 推送

```bash
GIT_TERMINAL_PROMPT=0 git push -u origin <品牌分支> 2>&1 | tail -5
git push origin --tags
```

- 首次推送若凭据管理器里还没有 GitHub 凭据，非交互会失败或卡住：把 `assets/first-push.bat.tpl` 填好占位符放到仓库上一级目录，让用户双击、在弹窗/浏览器里完成一次登录；之后再推送就无需交互。
- 仓库较大（>3MB）经代理上传可能要 1–2 分钟，期间无输出属正常；不要因为 25 秒没动静就判定失败。要确认进度看 `tasklist` 里是否有 `git-remote-https.exe`，或看日志里的 `upload completely sent off`。
- 推送成功的标志：输出 `* [new branch] <品牌分支> -> <品牌分支>` 或 `<旧>..<新>  <品牌分支> -> <品牌分支>`，以及 `branch '<品牌分支>' set up to track 'origin/<品牌分支>'`。
- 用 `git ls-remote --heads --tags origin` 复核：`main` 应停在上游主线提交，品牌分支应为你最新的品牌提交，tag 也在。

## 阶段 6 · 改默认分支

用脚本直接改（本机有 GitHub 凭据时自动完成，不需要用户去 Settings）：

```bash
python scripts/github_api.py set-default-branch --repo <user>/<新名字> --branch <品牌分支>
```

本机有 `gh` 时也可 `gh repo edit <user>/<新名字> --default-branch <品牌分支>`；脚本和 gh 都没凭据时，再让用户到 `https://github.com/<user>/<新名字>/settings` → Default branch 改成品牌分支。

注意：用户在 GitHub 上把 `main` 直接改名成品牌分支也能达到「默认分支变了」的效果，但远端 `main` 会消失；之后首次跑同步脚本时 `git push origin main` 会把 `main` 重新建回上游镜像，GitHub 会提示 `Heads up! The branch 'main' that you pushed to was renamed to '<品牌分支>'`——这是改名提示不是报错。

## 阶段 7 · 生成同步脚本

把 `assets/sync-upstream.bat.tpl` 复制到**仓库根目录**并命名为 `sync-upstream.bat`，替换 `<BRAND_BRANCH>`（默认 `ye17`）；若上游默认分支不叫 `main`，同步替换脚本里的 `main`/`upstream/main`。脚本用 `cd /d "%~dp0"`，不需要 `<REPO_DIR>` 占位符。不要放在上一级公共目录：`ye17-skills` 下多个仓库会互相覆盖；技能库的「同步」按钮按「Skill 目录 → 仓库根目录 → ye17-skills 根目录」查找，放在仓库根目录才能被找到。

脚本执行的等价命令（**不要切到 `main`**：脚本只存在于品牌分支，`git switch main` 会让 cmd 读不到后续行并报 `The batch file cannot be found.`；改为原地把本地 `main` 快进到上游）：

```bash
git switch <品牌分支>
git fetch upstream
git fetch upstream main:main          # 不切分支，原地快进本地 main
git push origin main
git rebase main
git push --force-with-lease origin <品牌分支>
```

- 如果 `main` 被误提交或分叉，`git fetch upstream main:main` 会拒绝更新，先按红线处理（`main` 只能是上游镜像）。
- 手动改分支（不是跑脚本）时当然仍可用 `git switch main && git merge --ff-only upstream/main && git push origin main`，但脚本里不要这样做。

- 默认分支改成品牌分支后，**不要用 GitHub 网页的 Sync fork 按钮**：可能把上游直接合进品牌分支，冲掉已删掉的上游品牌素材。统一走 `sync-upstream.bat`。
- rebase 冲突时的处理：`git status` 看文件 → 以品牌版为主、手工并进上游新增条目 → `git add .` → `git rebase --continue` → `git push --force-with-lease origin <品牌分支>`。想放弃回到同步前：`git rebase --abort`。
- 不想 force push 就把脚本里的 `rebase main` 换成 `merge main`，代价是历史里多几个合并提交。

## 阶段 8 · 若是 WorkBuddy skill：安装与校验

```powershell
$link = "C:\Users\Administrator\.workbuddy\skills\<新名字>"
$target = "D:\叶十七的AI工作台\ye17-skills\<新名字>\<技能子目录>"  # SKILL.md 所在目录，如 skills\<新名字>
if (Test-Path $link) {
  New-Item -ItemType Directory -Force "C:\Users\Administrator\.workbuddy\skill-backups" | Out-Null
  Move-Item $link "C:\Users\Administrator\.workbuddy\skill-backups\<新名字>-<日期>"
}
New-Item -ItemType Junction -Path $link -Target $target
```

- 用目录联接（Junction）而不是复制：以后 `git pull` / `rebase` 完，技能自动就是最新。
- 校验：`python "D:/Program Files/WorkBuddy/versions/<当前版本>/resources/app.asar.unpacked/resources/plugins/workbuddy-builtin/skills/skill-creator/scripts/quick_validate.py" "<link>"`，必须输出 `Skill is valid!`。
- 校验脚本路径随 WorkBuddy 版本号变化；找不到时用 `Glob` 搜 `**/skill-creator/scripts/quick_validate.py`。

## 阶段 9 · 交付

给用户的收尾清单：仓库本地路径、远端地址、分支与 tag、接下来要用户亲手做的动作（fork、改名、设默认分支已由 `github_api.py` 自动完成时写「无需操作」；只有没凭据时才写「打开 fork 页创建」或「双击 first-push.bat 登录一次」）、同步上游的方法、以及改动的文件清单。并把仓库位置、分支模型、代理端口写进当天的 `.workbuddy/memory/YYYY-MM-DD.md`。
