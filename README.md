# ye17-fork-repo

叶十七的 GitHub Fork 品牌化流水线 Skill：把一个别人的 GitHub 仓库或 Agent Skill fork 到自己账号，改造成 `ye17-` 品牌，同时保留持续同步上游更新的能力。

## 做什么

- 先跑 GitHub 环境自检与修复：代理探测、git 连通性、凭据、fork 状态、嵌套仓库检查。
- 给出 3 个 `ye17-` 前缀命名候选，由使用者确认后定名。
- 优先用本机已存的 GitHub 凭据自动 fork、改名、设默认分支，不依赖 `gh`，也不需要去网页手动点 fork；没凭据时才让使用者手动完成一次登录。
- 采用双分支模型：`main` 只做上游镜像（只快进），品牌改动全部放在品牌分支（默认 `ye17`）。
- 按 Skill / 普通仓库两套清单做品牌化改造：改 `SKILL.md` 与 `agents/openai.yaml`、重写 README / NOTICE、保留原 `LICENSE` 与署名、清理旧品牌残留。
- 在仓库根目录生成不切分支的 `sync-upstream.bat`，之后双击即可同步上游并把品牌分支 rebase 到最新。
- WorkBuddy Skill 额外做目录联接安装与 `quick_validate.py` 校验。

完整工作流、命令与红线见 [`SKILL.md`](SKILL.md)。

## 目录结构

```text
ye17-fork-repo/
├── SKILL.md
├── agents/openai.yaml
├── references/
│   ├── fork-playbook.md          # 主流程 0–9 阶段
│   ├── env-troubleshooting.md    # 代理、凭据、推送、rebase 排障
│   └── brand-rebrand.md          # 命名映射、许可合规、改造与残留检查
├── scripts/
│   ├── env_check.py              # 环境自检与修复（仅标准库）
│   └── github_api.py             # 自动 fork / 改名 / 设默认分支（仅标准库）
└── assets/
    ├── README.tpl.md
    ├── NOTICE.tpl.md
    ├── first-push.bat.tpl
    └── sync-upstream.bat.tpl
```

## 使用

把整个目录放进 Agent 的 skills 目录，或让 Agent 读取 `SKILL.md` 后按流程执行。在 WorkBuddy 里可以用 `$ye17-fork-repo` 触发，例如：

```text
使用 ye17-fork-repo 处理 https://github.com/owner/repo
```

它会先做环境自检、给 3 个候选名等你选，然后自动 fork、品牌化改造、推送并设置默认分支。`scripts/github_api.py` 只读取 `GITHUB_TOKEN` / `GH_TOKEN` 或本机 `git credential fill`，不会打印或保存 token。
