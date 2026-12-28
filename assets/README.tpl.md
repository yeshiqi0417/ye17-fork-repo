# <NEW_REPO_NAME>

> 基于上游 [<UPSTREAM_OWNER>/<UPSTREAM_REPO>](<UPSTREAM_URL>) fork 改造的叶十七（ye17）品牌版本。
> 上游更新可通过下方「同步上游」流程持续合并，本仓库的品牌化改动保留在 `<BRAND_BRANCH>` 分支。

## 这是什么

<ONE_PARAGRAPH_ABOUT_THIS_REPO>

- 上游项目：<UPSTREAM_URL>
- 上游作者：<UPSTREAM_AUTHOR>
- 原许可证：见 `LICENSE`（保留原协议与署名）
- 本仓库改动：<SUMMARY_OF_CHANGES>

## 目录结构

```text
<NEW_REPO_NAME>/
├── README.md
├── NOTICE.md
├── LICENSE
├── sync-upstream.bat       # 一键同步上游并 rebase 品牌分支（放仓库根目录）
└── <SKILL_OR_CODE_DIR>/    <ONE_LINE_NOTE>
```

## 安装 / 使用

<POWERSHELL_OR_CLI_INSTALL_STEPS>

## 分支模型

| 分支 | 内容 | 说明 |
| --- | --- | --- |
| `main` | 上游镜像 | 只快进，不做任何品牌改动 |
| `<BRAND_BRANCH>` | 品牌线（默认分支） | 叶十七的改造都在这里 |

### 同步上游更新

双击仓库根目录的 `sync-upstream.bat`，或手动：

```bash
git fetch upstream
git switch main && git merge --ff-only upstream/main && git push origin main
git switch <BRAND_BRANCH> && git rebase main
git push --force-with-lease origin <BRAND_BRANCH>
```

> 默认分支改成 `<BRAND_BRANCH>` 后，不要用 GitHub 网页的 **Sync fork** 按钮：它可能把上游直接合进品牌分支。
> 统一用 `sync-upstream.bat`（先快进 `main`，再 rebase 品牌分支）。

## 致谢与许可

- 上游项目：<UPSTREAM_URL>（作者 <UPSTREAM_AUTHOR>）
- 原 `LICENSE` 原样保留；品牌化改造与新增内容归叶十七（ye17）所有，详见 `NOTICE.md`。
