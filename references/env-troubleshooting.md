# GitHub fork 环境排障手册

按症状查。命令默认在 Git Bash 下执行；涉及 Windows 控制台的命令用 PowerShell 或 `cmd //c`。

## 1. `Failed to connect to github.com port 443 after 21001 ms` / `Could not resolve host`

原因：终端没有走代理，而直连被墙；或代理客户端没开。

```bash
# 看 git 现在给 github 配了什么代理
git config --global --get http.https://github.com.proxy
# 看系统代理开关（Windows）
reg query "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" | grep -i proxy
# 找代理客户端进程
tasklist | grep -i -E "clash|verge|v2ray|mihomo|sing-box|nekoray"
# 找它监听的本地端口（常见 7890 / 7897 / 1080 / 10809）
netstat -ano | grep LISTENING | grep -E "127.0.0.1:(7890|7897|1080|10808|10809)\b"
# 验证某个端口可用后再写入 git
curl -sS -m 8 -x http://127.0.0.1:7890 -o /dev/null -w "%{http_code}\n" https://github.com
git config --global http.https://github.com.proxy http://127.0.0.1:7890
```

只对 `github.com` 生效（`http.https://github.com.proxy`），不要设 `http.proxy` 全局，免得拖慢 gitee 等直连仓库。端口以后变了改这一条即可。`scripts/env_check.py --fix` 会自动完成上述探测与写入。

## 2. 直连能用，但 git 仍然超时

可能 git 里还留着失效的代理配置。`env_check.py --fix` 会在「直连可用 + 代理配置坏掉」时自动 unset；手动做法：

```bash
git config --global --unset http.https://github.com.proxy
git ls-remote --heads https://github.com/<owner>/<repo>.git | head -3
```

## 3. 路径写错：`cd: ...: No such file or directory`，后面满屏 `not a git repository`

多行命令粘贴时 `&&` 只连了前两句，后面的命令在错误目录空跑。做法：一条命令一段 `&&` 串起来，或先 `mkdir -p "<绝对路径>" && cd "<绝对路径>"`。所有路径用绝对路径并加引号。

## 4. 把仓库 clone 进了另一个 git 仓库（嵌套仓库）

症状：外层 `git status` 出现 `xxx/` 未跟踪目录或 `modified: xxx (new commits)`，提交时变成 gitlink。

处理（任选其一）：
- 换到外层仓库之外的目录；
- 或在外层 `.gitignore` 追加 `/目录名/` 并确认外层 `git status` 里该目录消失。

`env_check.py --dest <目标目录>` 会提前警告。

## 5. 首次 `git push` 卡住 / 弹不出登录

- Git Credential Manager 需要交互：非交互环境（`GIT_TERMINAL_PROMPT=0`）会直接失败或挂起。
- 先看凭据在不在：PowerShell `cmdkey /list | Select-String github`（Git Bash 里直接 `cmdkey /list` 会被路径转换吃掉参数，`/list` 被当成路径，报「命令行参数不正确」）。
- 有凭据（目标 `git:https://github.com`，用户你的 GitHub 用户名）时推送应无需交互；若仍卡住，多半是网络/代理慢。
- 没凭据时生成 `first-push.bat` 让用户双击，在 GitHub 登录窗口完成一次授权；之后凭据会存进 Windows 凭据管理器。不要在对话里索要密码或 PAT。

## 6. 大仓库 push 看起来「没反应」

- 日志里出现 `== Info: upload completely sent off: <N> bytes` 说明已传完，正在等服务器处理，再等几秒到几十秒。
- 上传阶段 4–5MB 经代理约 1 分钟属正常；不要 25 秒就判失败。
- 反复超时可尝试 `git config --global http.postBuffer 524288000`（对大仓库有帮助）；仍不行就分两次推：先 `git push origin main`，再 `git push origin <品牌分支>`。
- 务必用 `git ls-remote --heads origin` 或 GitHub API 复核远端真实状态，不要只看本地日志。

## 7. 推送成功但看不到 tag / 分支

- `git push -u origin <分支>` 不会推 tag，单独 `git push origin --tags`。
- 只推了 `main` 没推品牌分支：`git branch -vv` 里没有 `[origin/<品牌分支>]` 就是没推。

## 8. fork 后改过名，API 查不到 / 网页提示 `Heads up! ... was renamed to '...'`

- 改名后旧路径的 API 返回 404，不代表 fork 不存在：去 `https://api.github.com/repos/<owner>/<repo>/forks?per_page=100` 按 `owner.login` 找，或直接查新名字。`env_check.py` 已内置这个反查。
- 把 GitHub 的 `main` 改名成品牌分支后，远端 `main` 会消失；同步脚本 `git push origin main` 会把它重新建回上游镜像，并出现 `Heads up! The branch 'main' that you pushed to was renamed to '<品牌分支>'`，这是 GitHub 的改名提示，不是错误。
- 默认分支是品牌分支时，网页 **Sync fork** 可能把上游合进品牌分支——避免使用，走 `sync-upstream.bat`。

## 9. rebase 冲突

```bash
git status                 # 看冲突文件
git add <file> && git rebase --continue
git push --force-with-lease origin <品牌分支>
# 想放弃本次同步
git rebase --abort
```

`git config --global rerere.enabled true` 可记住同类冲突的解法。上游改到品牌重写过的文件（SKILL.md / prompt-template.md 等）时：以品牌版为主，把上游新增条目手工并进来，而不是直接 `--theirs`。

## 10. `gh` 没装 / `gh auth` 未登录

没有 `gh` 不影响整个流程：用 `scripts/github_api.py` 走 GitHub API 自动完成，无需 `gh`。它优先读环境变量 `GITHUB_TOKEN`/`GH_TOKEN`，否则用 `git credential fill` 读本机已存的 `git:https://github.com` 凭据（不打印 token）：

```bash
python scripts/github_api.py fork --upstream https://github.com/<owner>/<repo> --name <新名字>
python scripts/github_api.py set-default-branch --repo <user>/<新名字> --branch <品牌分支>
python scripts/github_api.py info --repo <user>/<新名字>
```

只有脚本报「本机没有可用的 GitHub 凭据」或 API 返回 401/403 时，才需要用户先在浏览器登录 GitHub（或设置 `GITHUB_TOKEN`）；之后让用户打开 `https://github.com/<owner>/<repo>/fork` 把 Repository name 直接填成新名字并点 Create fork。装了 `gh` 但未登录时 `gh repo fork` 会失败，可改用本脚本或先 `gh auth login`。

## 11. API 限流

未认证访问 `api.github.com` 每小时 60 次；`env_check.py` 一次只发 1–3 个请求，正常不会触发。返回 403 时稍后再试，或改用 `git ls-remote` 判断可达性。

## 12. 中文路径与编码

- Git Bash 下中文路径加双引号；提交日志乱码会显示成 `\346\226\207`，用 `git -c core.quotepath=false status/log` 正常显示。
- 写 `.bat` 文件用 ASCII 内容 + 开头 `chcp 65001 >nul`，避免中文注释在 cmd 下乱码导致脚本解析失败。
