# 品牌化改造清单

目标：把上游仓库改成「叶十七（ye17）」品牌，同时保持可随时合并上游更新。原则是**新增优先、改动集中、保留署名**。

## 1. 命名映射

| 位置 | 处理 |
| --- | --- |
| GitHub 仓库名 | `ye17-<名字>`（fork 时在 Repository name 填，或 Settings 里改） |
| 本地仓库文件夹 | 与仓库名一致 |
| 技能子目录（skill 类） | 改成与 frontmatter `name` 完全一致 |
| frontmatter `name` | 必须 `ye17-` 开头，只含小写字母/数字/连字符 |
| frontmatter `display_name` | 中文显示名，如「叶十七正文配图生成器」 |
| `agents/openai.yaml` | `default_prompt` 里的 `$旧名` 改成 `$新名` |
| README 标题、NOTICE、示例里的旧名 | 全量替换 |
| 本地技能目录联接 | `~\.workbuddy\skills\<新名>` → 仓库内技能子目录 |

查找残留：

```bash
git -c core.quotepath=false grep -rn -i "<旧名>\|<原作者名>\|xiaohei" -- . ':!.git' | head -30
```

## 2. 许可证合规

- 原 `LICENSE` **原样保留**，不改一字（MIT / Apache-2.0 / BSD 等均要求保留版权声明）。
- GPL/AGPL 项目：派生作品仍须以同协议开源，不得改成 MIT。
- 新建/重写 `NOTICE.md`：写清上游地址、作者、许可证、你的改动摘要，并声明「不代表原作者立场、未经背书」。
- 模板见 `assets/NOTICE.tpl.md`；没有 `NOTICE.md` 的上游直接新建，有则改写但保留原作者署名段。

## 3. Skill 类仓库

必须改：

1. 技能子目录名 = frontmatter `name`。
2. `SKILL.md` frontmatter：`name`、`display_name`、`description` / `description_zh` / `description_en`（触发词写成叶十七相关说法，如「叶十七配图」）。
3. `agents/openai.yaml`：`display_name`、`short_description`、`default_prompt`（`$新名`）。
4. `README.md`、`NOTICE.md`。
5. 删除上游个人品牌素材：示例图 `examples/`、作者二维码/Q 版头像等（`main` 分支里随时可查，不怕删）。
6. 保留上游的 `references/` 方法论（那是 fork 的价值），只替换角色/风格/示例为叶十七版；新增的 `references/ye17-*.md`、`assets/ref-*.png` 属于纯新增文件，不会在 rebase 时冲突。
7. 校验：`quick_validate.py <技能目录>` 输出 `Skill is valid!`。
8. 安装：目录联接（Junction）到 `~\.workbuddy\skills\<新名>`；旧目录先移到 `~\.workbuddy\skill-backups\<新名>-<日期>`。

`SKILL.md` 里出现 `agent_created: true` 时保留（平台靠它判断该技能可被后续管理/删除）。

## 4. 普通代码仓库（非 skill）

- 重写 `README.md`：项目简介、与原项目的关系、安装用法、分支模型、上游同步、致谢。
- 新增 `NOTICE.md`，保留 `LICENSE`。
- 删除或替换作者个人宣传/赞助二维码；保留功能代码不动。
- 代码内文件头版权行不要删（尤其 Apache-2.0）；只在 README 说明 fork 来源。
- 自动化：`.github/workflows`、CI 徽章里的旧仓库路径改成自己的，否则徽章会挂。

## 5. 提交与标签

- 品牌改造单独提交，例：
  - `feat(ye17): rebrand to <新名> and switch IP to 叶十七`
  - `docs: update local repo path to <新路径>`
- 标签：`ye17-v1.0.0`，重大改造升小版本；`git push origin --tags` 单独推。
- 不要在 `main` 上做任何提交：`main` 是上游镜像，只能 `--ff-only` 快进。
- 顺手开 `git config --global rerere.enabled true`。

## 6. 改造后自检

```bash
# 1) 分支与远端
git branch -vv && git remote -v
# 2) 工作区干净
git status --short --branch
# 3) 自己的提交是否单独成块
git -c core.quotepath=false log --oneline --decorate -5
# 4) 远端真实状态
git ls-remote --heads --tags origin
# 5) 品牌残留检查（旧名/原作者名/旧角色名应只剩在 NOTICE、README 致谢处）
git -c core.quotepath=false grep -rn -i "<旧名>\|<原作者名>" -- . ':!.git' | head -20
```

## 7. 后续合并上游时的冲突策略

- 冲突集中在「必须改」的文件（`SKILL.md`、模板、清单类文档）；纯新增文件不冲突。
- 以品牌版为主，把上游新增的条目手工并进来；不要整文件采用上游版本，否则品牌会被冲掉。
- 上游新增的上游个人素材（示例、二维码）不要跟进来，保持删除状态。
- 合并完重跑校验与残留检查。
