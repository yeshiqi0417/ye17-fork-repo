#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GitHub fork 环境自检与修复。

用法:
    python env_check.py --upstream https://github.com/owner/repo [--user GH_USER]
                        [--fork-name 仓库名] [--dest 目标目录] [--fix] [--timeout 8]

检查项: git / gh、GitHub 连通性（直连 + 自动探测本机代理）、git 代理配置、GitHub 凭据、
        fork 仓库是否存在、目标目录是否嵌套在另一个 git 仓库里。
--fix 会写入 `git config --global http.https://github.com.proxy`。
只依赖 Python 标准库，退出码 0 = 可用，1 = 有阻塞项。
"""
import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

COMMON_PROXY_PORTS = [7890, 7897, 7891, 7898, 10809, 10808, 1080, 8888, 2080, 20171, 33210, 12333, 6152]
UA = {"User-Agent": "ye17-fork-repo-env-check"}


def _dec(b):
    for enc in ("utf-8", "gbk", "mbcs"):
        try:
            return b.decode(enc)
        except Exception:
            continue
    return b.decode("utf-8", "replace")


def run(cmd, timeout=15):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout)
        return p.returncode, _dec(p.stdout + p.stderr).strip()
    except FileNotFoundError:
        return 127, "not found"
    except Exception as e:  # noqa: BLE001
        return -1, str(e)


def http_req(url, proxy=None, timeout=8):
    """返回 (reachable, status_or_error, elapsed, body_bytes, final_url, headers)。"""
    handlers = [urllib.request.ProxyHandler({"http": proxy, "https": proxy} if proxy else {})]
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, headers=UA)
    t0 = time.time()
    try:
        with opener.open(req, timeout=timeout) as r:
            return True, r.status, time.time() - t0, r.read(), r.geturl(), dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:  # noqa: BLE001
            body = b""
        return True, e.code, time.time() - t0, body, url, dict(e.headers or {})
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:90], time.time() - t0, b"", url, {}


def api_json(url, proxy, timeout):
    """GET GitHub API，跟随 301/302 重定向；返回 (status_or_error, dict_or_none)。"""
    ok, st, _, body, final, hdr = http_req(url, proxy, timeout)
    if not ok:
        return st, None
    if st in (301, 302, 307, 308):
        loc = hdr.get("Location") or hdr.get("location")
        if loc:
            ok2, st2, _, body2, _, _ = http_req(loc, proxy, timeout)
            if ok2 and st2 == 200:
                try:
                    return 200, json.loads(body2.decode("utf-8", "replace"))
                except Exception:  # noqa: BLE001
                    return st2, None
            return st2, None
    if st == 200:
        try:
            return 200, json.loads(body.decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            return 0, None
    return st, None


def norm_proxy(v):
    v = (v or "").strip().strip('"')
    if not v:
        return None
    if "://" not in v:
        v = "http://" + v
    return v.rstrip("/")


def env_proxies():
    out = []
    for k in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY"):
        v = os.environ.get(k)
        if v:
            out.append(norm_proxy(v))
    return [p for p in out if p]


def git_config(key):
    rc, out = run(["git", "config", "--global", "--get", key])
    return out.strip() if rc == 0 and out else ""


def git_proxies():
    out = []
    for key in ("http.https://github.com.proxy", "http.proxy", "https.proxy"):
        v = git_config(key)
        if v and v.lower() != "none":
            out.append(norm_proxy(v))
    return out


def system_proxy():
    if os.name != "nt":
        return None
    rc, out = run(["reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings"])
    if rc != 0:
        return None
    enabled = re.search(r"ProxyEnable\s+REG_DWORD\s+0x1", out)
    server = re.search(r"ProxyServer\s+REG_SZ\s+(\S+)", out)
    if not (enabled and server):
        return None
    raw = server.group(1)
    if "=" in raw:  # 形如 http=127.0.0.1:7890;https=127.0.0.1:7890
        m = re.search(r"https?=([^;]+)", raw)
        raw = m.group(1) if m else raw
    return norm_proxy(raw)


def open_local_ports(ports):
    alive = []
    for port in ports:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.15)
        try:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                alive.append(port)
        finally:
            s.close()
    return alive


def parse_repo(url):
    m = re.search(r"github\.com[:/]+([^/]+)/([^/#?]+?)(?:\.git)?/?$", url.strip())
    return (m.group(1), m.group(2)) if m else (None, None)


def gh_credentials():
    """返回 (是否找到, 用户名)。仅查看，不读取也不打印密钥。"""
    if os.name == "nt":
        rc, out = run(["cmdkey", "/list"], timeout=20)
        if rc != 0:
            return False, ""
        blocks = re.split(r"\r?\n\s*\r?\n", out)
        for b in blocks:
            if "git:https://github.com" in b.lower():
                m = re.search(r"(?:用户|user)[:：]\s*(.+)", b, re.I)
                user = m.group(1).strip() if m else ""
                user = re.sub(r"\s+", " ", user).split(" ")[0]
                return True, user
        return False, ""
    p = os.path.expanduser("~/.git-credentials")
    if os.path.exists(p):
        txt = open(p, encoding="utf-8", errors="replace").read()
        if "github.com" in txt:
            m = re.search(r"https://([^:@\s]+)@github\.com", txt)
            return True, (m.group(1) if m else "")
    return False, ""


def git_probe(url, timeout=30):
    """用真实 git 协议探测上游可达性（会走 git 自己的代理配置）。"""
    rc, out = run(["git", "ls-remote", "--heads", url], timeout=timeout)
    return rc == 0, (out.splitlines()[0] if rc == 0 and out else out[:120])


def find_outer_git(dest):
    if not dest:
        return None
    cur = os.path.abspath(dest)
    if os.path.isfile(cur):
        cur = os.path.dirname(cur)
    orig = cur
    while True:
        if os.path.isdir(os.path.join(cur, ".git")):
            return None if os.path.abspath(cur) == orig else cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

    ap = argparse.ArgumentParser(description="GitHub fork 环境自检与修复")
    ap.add_argument("--upstream", required=False, help="上游仓库 URL，如 https://github.com/owner/repo(.git)")
    ap.add_argument("--user", default="", help="你的 GitHub 用户名（缺省时从凭据管理器推断）")
    ap.add_argument("--fork-name", default="", help="fork 后的仓库名（缺省用上游原仓库名）")
    ap.add_argument("--dest", default="", help="计划放置仓库的本地目录，用于检查嵌套 git 仓库")
    ap.add_argument("--fix", action="store_true", help="自动写入 git 代理配置")
    ap.add_argument("--timeout", type=float, default=8.0, help="单次网络探测超时秒数")
    args = ap.parse_args()

    blockers = []
    warnings = []
    infos = []

    print("== 1. 基础工具 ==")
    rc, out = run(["git", "--version"])
    git_ok = rc == 0
    if git_ok:
        print("[OK] git: " + out.splitlines()[0])
    else:
        print("[ACTION] 未找到 git。请先安装 Git for Windows / Git，再重新运行。")
        blockers.append("git missing")
    rc_gh, out_gh = run(["gh", "--version"])
    if rc_gh == 0:
        print("[OK] gh CLI: " + out_gh.splitlines()[0])
        infos.append("已装 gh：可用 `gh repo fork`，也可用 `scripts/github_api.py fork` 直接创建 fork 并命名")
    else:
        print("[INFO] 未装 gh CLI：有 GitHub 凭据时用 `scripts/github_api.py fork --name <新名字>` 自动 fork，无需 gh、无需网页点 Fork。")

    print("\n== 2. GitHub 连通性与代理探测 ==")
    direct_ok, direct_info, direct_t, _, _, _ = http_req("https://github.com", None, args.timeout)
    print(("[OK] 直连 github.com 可用 (%.2fs)" % direct_t) if direct_ok else "[INFO] 直连不通: " + str(direct_info))

    chosen = None
    if not direct_ok:
        cands = []
        for p in env_proxies():
            cands.append(("环境变量", p))
        for p in git_proxies():
            cands.append(("git config", p))
        sp = system_proxy()
        if sp:
            cands.append(("Windows 系统代理", sp))
        alive = open_local_ports(COMMON_PROXY_PORTS)
        for port in alive:
            cands.append(("本机监听端口", "http://127.0.0.1:%d" % port))
        seen = set()
        tried = []
        for src, p in cands:
            if not p or p in seen:
                continue
            seen.add(p)
            ok, info, t, _, _, _ = http_req("https://github.com", p, args.timeout)
            tried.append("%s %s -> %s" % (src, p, "OK" if ok else "失败"))
            if ok:
                chosen = p
                print("[OK] 通过 %s %s 访问 github.com 成功 (%.2fs)" % (src, p, t))
                break
        if not chosen:
            for line in tried:
                print("     " + line)
            print("[ACTION] 找不到可用代理。启动你的代理客户端（如 FlClash / Clash），或用 --timeout 放宽后重试；")
            print("         若用 SSH 远端也可改用 git@github.com: 地址（但需另配 SSH key）。")
            blockers.append("github unreachable")
    else:
        if git_proxies():
            warnings.append("直连已可用，但 git 里仍配置着代理 %s（若 git 实测正常可保留；git 超时再 unset）" % git_proxies()[0])

    api_ok, api_info, _, _, _, _ = http_req("https://api.github.com", chosen if not direct_ok else None, args.timeout)
    if api_ok:
        print("[OK] api.github.com 可访问 (HTTP %s)" % api_info)
    else:
        print("[WARN] api.github.com 不可用（%s）：fork 存在性检查会跳过，不影响 git 操作。" % api_info)
        warnings.append("api.github.com unreachable")

    print("\n== 3. git 代理配置 ==")
    cur = git_config("http.https://github.com.proxy")
    if not direct_ok and chosen:
        if norm_proxy(cur) == chosen:
            print("[OK] http.https://github.com.proxy = %s" % cur)
        else:
            cmd = "git config --global http.https://github.com.proxy %s" % chosen
            if args.fix:
                rc2, out2 = run(["git", "config", "--global", "http.https://github.com.proxy", chosen])
                if rc2 == 0:
                    print("[FIX] 已写入全局配置: %s" % cmd)
                else:
                    print("[ACTION] 写入失败：%s（%s）" % (cmd, out2))
                    blockers.append("git proxy config failed")
            else:
                print("[ACTION] 需要执行: %s" % cmd + "（加 --fix 可自动写入）")
                blockers.append("git proxy not configured")
    elif direct_ok:
        if cur:
            print("[INFO] 当前 http.https://github.com.proxy = %s（直连可用，可保留或 unset）" % cur)
        else:
            print("[OK] 未配置专门代理，git 直连 GitHub。")
    else:
        print("[WARN] 网络不可用，跳过代理配置检查。")

    print("\n== 3b. git 实测 ==")
    if git_ok and args.upstream:
        ok_lr, info_lr = git_probe(args.upstream)
        if ok_lr:
            print("[OK] git ls-remote 上游成功: " + info_lr)
        else:
            print("[WARN] git ls-remote 失败: " + info_lr[:100])
            fixed = False
            if args.fix and git_config("http.https://github.com.proxy") and direct_ok:
                run(["git", "config", "--global", "--unset", "http.https://github.com.proxy"])
                ok2, info2 = git_probe(args.upstream)
                if ok2:
                    print("[FIX] 已移除失效的 http.https://github.com.proxy，git 直连成功: " + info2)
                    fixed = True
            if not fixed:
                print("[ACTION] git 走不通 GitHub：检查代理客户端是否在运行，或执行 "
                      "`git config --global http.https://github.com.proxy http://127.0.0.1:<端口>`；"
                      "直连可用时也可 unset 该配置。")
                blockers.append("git cannot reach github")
    elif git_ok:
        print("[INFO] 未提供 --upstream，跳过 git 实测。")

    print("\n== 4. GitHub 凭据 ==")
    helper = git_config("credential.helper") or run(["git", "config", "--get", "credential.helper"])[1]
    print("[INFO] credential.helper: %s" % (helper or "(未配置，将使用系统默认)"))
    has_cred, cred_user = gh_credentials()
    if os.name == "nt":
        if has_cred:
            print("[OK] Windows 凭据管理器里有 git:https://github.com（用户: %s）" % (cred_user or "未知"))
        else:
            print("[INFO] 凭据管理器里还没有 GitHub 凭据：首次 push 会弹浏览器/终端登录，需用户亲自完成一次。")
    else:
        print(("[OK] ~/.git-credentials 中已有 GitHub 条目" if has_cred else "[INFO] 未发现 GitHub 凭据，首次 push 需用户交互登录。"))

    print("\n== 5. fork 仓库检查 ==")
    user = args.user or cred_user
    owner = repo = None
    if args.upstream:
        owner, repo = parse_repo(args.upstream)
    if not (owner and repo):
        print("[INFO] 未提供或无法解析 --upstream，跳过 fork 检查。")
    elif not user:
        print("[INFO] 不知道 GitHub 用户名（可用 --user 指定），跳过 fork 检查。")
    elif not api_ok:
        print("[WARN] API 不可用，跳过 fork 检查。")
    else:
        px = None if direct_ok else chosen
        want = args.fork_name or repo
        st, detail = api_json("https://api.github.com/repos/%s/%s" % (user, want), px, args.timeout)
        resolved = detail if (st == 200 and isinstance(detail, dict)) else None
        renamed_from = ""
        if resolved is None and st == 404:
            # fork 后可能改过名，去上游 forks 列表里按 owner 找
            fst, flist = api_json(
                "https://api.github.com/repos/%s/%s/forks?per_page=100&sort=newest" % (owner, repo), px, args.timeout)
            if fst == 200 and isinstance(flist, list):
                for fd in flist:
                    if ((fd.get("owner") or {}).get("login") or "").lower() == user.lower():
                        resolved = fd
                        renamed_from = "%s/%s" % (owner, repo)
                        break
        if resolved:
            full = resolved.get("full_name") or ""
            parent = ((resolved.get("parent") or {}).get("full_name")) or ""
            has_parent = bool(resolved.get("fork"))
            print("[OK] fork 已存在: %s（默认分支 %s%s）" % (full, resolved.get("default_branch"),
                                                          "，来自 " + parent if parent else ""))
            if renamed_from and full.split("/")[-1] != repo:
                print("[INFO] 你名下的 fork 已从 %s 改名为 %s（fork 关系保留）。" % (renamed_from, full))
            if parent and parent.lower() != ("%s/%s" % (owner, repo)).lower():
                print("[WARN] 这个 fork 的父仓库是 %s，不是 %s/%s，请确认没拿错仓库。" % (parent, owner, repo))
                warnings.append("fork parent mismatch")
            db = resolved.get("default_branch") or ""
            if db == "main" or db == "master":
                print("[INFO] 默认分支还是 %s：推完品牌分支后到 Settings → Default branch 改成品牌分支。" % db)
            if args.fork_name and full and full.split("/")[-1] != args.fork_name:
                print("[INFO] 实际仓库名是 %s（请求的是 %s）。" % (full, args.fork_name))
        elif st == 404:
            print("[ACTION] 还没有 fork：有本机凭据时用 `python scripts/github_api.py fork --upstream https://github.com/%s/%s --name %s` 自动创建；" % (owner, repo, want))
            print("         没凭据时再打开 https://github.com/%s/%s/fork 在 Repository name 填 %s 后点 Create fork。" % (owner, repo, want))
            print("         fork 关系与上游同步不受改名影响。")
            blockers.append("fork missing")
        else:
            print("[WARN] 查询 fork 失败（HTTP %s），跳过。" % st)
            warnings.append("fork check failed")

    print("\n== 6. 本地落点检查 ==")
    if args.dest:
        dest = os.path.abspath(args.dest)
        outer = find_outer_git(dest)
        if outer:
            print("[WARN] 目标 %s 位于另一个 git 仓库内（外层仓库: %s）。" % (dest, outer))
            print("       会造成嵌套仓库/误提交：换到仓库外的目录，或在外层 .gitignore 里忽略该目录后再继续。")
            warnings.append("nested git repo")
        else:
            print("[OK] 目标目录不在其他 git 仓库内: %s" % dest)
        if os.path.exists(dest) and os.listdir(dest):
            print("[INFO] 目标目录已存在且非空，clone 前确认是否清空或换目录。")

    print("\n== 汇总 ==")
    print("模式: %s" % ("直连" if direct_ok else ("代理 " + chosen if chosen else "不可用")))
    print("GitHub 用户: %s" % (user or "未确定"))
    if warnings:
        print("提醒:")
        for w in warnings:
            print("  - " + w)
    if infos:
        for i in infos:
            print("  - " + i)
    if blockers:
        print("阻塞项: " + "；".join(blockers))
        return 1
    print("环境检查通过，可继续 fork 流程。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
