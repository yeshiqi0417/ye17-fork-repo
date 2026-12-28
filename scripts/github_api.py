#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用本机 GitHub 凭据调用 GitHub API：自动 fork、改名、设置默认分支、查仓库信息。

凭据来源：环境变量 GITHUB_TOKEN / GH_TOKEN，否则用 `git credential fill` 读取本机已存凭据。
脚本不打印也不保存 token，不会向别人的仓库推送；只依赖 Python 标准库。

用法：
    python scripts/github_api.py fork --upstream https://github.com/oil-oil/oil-tone --name ye17-writing-tone
    python scripts/github_api.py rename --repo yeshiqi0417/oil-tone --new-name ye17-writing-tone
    python scripts/github_api.py set-default-branch --repo yeshiqi0417/ye17-writing-tone --branch ye17
    python scripts/github_api.py info --repo yeshiqi0417/ye17-writing-tone
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

API = 'https://api.github.com'
UA = 'ye17-fork-repo-github-api'


class ApiError(RuntimeError):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def parse_repo(text):
    raw = str(text or '').strip()
    match = re.search(r'github\.com[:/]+([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$', raw, re.I)
    if not match and re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', raw):
        match = re.fullmatch(r'([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)', raw)
    if not match:
        raise ValueError('仓库地址不合法：%s（应形如 https://github.com/owner/repo 或 owner/repo）' % raw)
    return match.group(1), match.group(2)


def get_token():
    """返回 (token, 来源说明)。只读环境变量或 git credential，不打印 token。"""
    for key in ('GITHUB_TOKEN', 'GH_TOKEN'):
        value = (os.environ.get(key) or '').strip()
        if value:
            return value, '环境变量 ' + key
    env = os.environ.copy()
    env['GIT_TERMINAL_PROMPT'] = '0'
    env['GCM_INTERACTIVE'] = 'never'
    try:
        proc = subprocess.run(
            ['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
            capture_output=True, text=True, timeout=30, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError('读取本机 GitHub 凭据失败：%s' % exc) from exc
    fields = dict(line.split('=', 1) for line in proc.stdout.splitlines() if '=' in line)
    token = (fields.get('password') or '').strip()
    if proc.returncode != 0 or not token:
        raise RuntimeError('本机没有可用的 GitHub 凭据（git credential fill 没返回 token）。'
                           '可先登录 GitHub/GCM，或设置 GITHUB_TOKEN 后再试；也可以网页手动点 fork。')
    return token, 'git credential（%s）' % (fields.get('username') or 'github.com')


def request(token, method, path, payload=None, timeout=30):
    url = path if path.startswith('http') else API + path
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        'Authorization': 'Bearer ' + token,
        'Accept': 'application/vnd.github+json',
        'User-Agent': UA,
        'Content-Type': 'application/json',
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode('utf-8', 'replace')
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode('utf-8', 'replace')
        message = raw
        try:
            parsed = json.loads(raw)
            message = parsed.get('message') or raw
            errors = parsed.get('errors')
            if errors:
                message += '；' + json.dumps(errors, ensure_ascii=False)[:200]
        except Exception:  # noqa: BLE001
            pass
        if exc.code == 401:
            message = 'GitHub 凭据无效或已过期（401）：' + message
        elif exc.code == 403:
            message = 'GitHub 凭据权限不足或触发限流（403）：' + message
        raise ApiError(exc.code, message[:500]) from exc
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError('访问 GitHub API 失败：%s' % exc) from exc


def describe(repo):
    parent = ((repo or {}).get('parent') or {}).get('full_name') or ''
    owner = ((repo or {}).get('owner') or {}).get('login') or ''
    return {
        'full_name': (repo or {}).get('full_name', ''),
        'fork': bool((repo or {}).get('fork')),
        'parent': parent,
        'default_branch': (repo or {}).get('default_branch', ''),
        'html_url': (repo or {}).get('html_url', ''),
        'clone_url': (repo or {}).get('clone_url', ''),
        'owner': owner,
    }


def wait_repo(token, full_name, timeout=60):
    deadline = time.time() + timeout
    last = ''
    while True:
        try:
            _, repo = request(token, 'GET', '/repos/' + full_name)
            if repo:
                return repo
        except ApiError as exc:
            if exc.status != 404:
                raise
            last = str(exc)
        if time.time() >= deadline:
            raise RuntimeError('等待 %s 就绪超时（%s）' % (full_name, last or '404'))
        time.sleep(2)


def cmd_fork(args):
    token, source = get_token()
    owner, repo = parse_repo(args.upstream)
    target = (args.name or repo).strip()
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', target):
        raise ValueError('新仓库名只能包含字母、数字、点、下划线和连字符：%s' % target)
    _, me = request(token, 'GET', '/user')
    login = (me or {}).get('login') or ''
    if not login:
        raise RuntimeError('无法从凭据识别 GitHub 用户名')
    print('GitHub 用户: %s（凭据来源: %s）' % (login, source))

    existing = None
    try:
        _, existing = request(token, 'GET', '/repos/%s/%s' % (login, target))
    except ApiError as exc:
        if exc.status != 404:
            raise
    if existing:
        d = describe(existing)
        if not d['fork'] or d['parent'].lower() != ('%s/%s' % (owner, repo)).lower():
            raise RuntimeError('%s/%s 已存在，但不是 %s/%s 的 fork（parent=%s），请换一个名字'
                               % (login, target, owner, repo, d['parent'] or '无'))
        print('[OK] fork 已存在: %s（默认分支 %s）' % (d['full_name'], d['default_branch']))
        print(json.dumps(d, ensure_ascii=False))
        return 0

    # 之前按上游原名 fork 过、想直接改名的情况：优先复用，避免重复 fork。
    renamed_from = ''
    try:
        _, old = request(token, 'GET', '/repos/%s/%s' % (login, repo))
        if old and old.get('fork') and ((old.get('parent') or {}).get('full_name') or '').lower() == ('%s/%s' % (owner, repo)).lower():
            if repo == target:
                d = describe(old)
                print('[OK] fork 已存在: %s' % d['full_name'])
                print(json.dumps(d, ensure_ascii=False))
                return 0
            _, renamed = request(token, 'PATCH', '/repos/%s/%s' % (login, repo), {'name': target})
            renamed_from = '%s/%s' % (login, repo)
            print('[OK] 已把原 fork %s 改名为 %s' % (renamed_from, (renamed or {}).get('full_name') or (login + '/' + target)))
    except ApiError as exc:
        if exc.status != 404:
            raise

    if not renamed_from:
        payload = {'name': target, 'default_branch_only': False}
        try:
            _, created = request(token, 'POST', '/repos/%s/%s/forks' % (owner, repo), payload)
        except ApiError as exc:
            if exc.status == 422 and target != repo:
                _, created = request(token, 'POST', '/repos/%s/%s/forks' % (owner, repo), {'default_branch_only': False})
            else:
                raise
        print('[OK] 已发起 fork: %s/%s → %s/%s' % (owner, repo, login, target))

    ready = wait_repo(token, '%s/%s' % (login, target), timeout=args.wait)
    d = describe(ready)
    if d['fork'] is False or d['parent'].lower() != ('%s/%s' % (owner, repo)).lower():
        # 某些旧接口忽略 name 参数时会先按原名生成，再改名。
        fallback = wait_repo(token, '%s/%s' % (login, repo), timeout=10)
        full = (fallback.get('parent') or {}).get('full_name') or ''
        if fallback.get('fork') and full.lower() == ('%s/%s' % (owner, repo)).lower():
            request(token, 'PATCH', '/repos/%s/%s' % (login, repo), {'name': target})
            ready = wait_repo(token, '%s/%s' % (login, target), timeout=15)
            d = describe(ready)
    print('[OK] fork 就绪: %s（fork=%s，parent=%s，默认分支 %s）'
          % (d['full_name'], d['fork'], d['parent'] or '无', d['default_branch']))
    print(json.dumps(d, ensure_ascii=False))
    return 0


def cmd_rename(args):
    token, _ = get_token()
    owner, repo = parse_repo(args.repo)
    new_name = args.new_name.strip()
    _, updated = request(token, 'PATCH', '/repos/%s/%s' % (owner, repo), {'name': new_name})
    d = describe(updated)
    print('[OK] 已改名: %s → %s' % (d['full_name'], d['html_url']))
    return 0


def cmd_set_default_branch(args):
    token, _ = get_token()
    owner, repo = parse_repo(args.repo)
    branch = args.branch.strip()
    if not branch:
        raise ValueError('分支名不能为空')
    _, updated = request(token, 'PATCH', '/repos/%s/%s' % (owner, repo), {'default_branch': branch})
    _, check = request(token, 'GET', '/repos/%s/%s' % (owner, repo))
    got = (check or {}).get('default_branch')
    if got != branch:
        raise RuntimeError('设置默认分支失败：请求 %s，实际为 %s' % (branch, got))
    print('[OK] 默认分支已设为 %s: %s' % (branch, (updated or {}).get('full_name') or '%s/%s' % (owner, repo)))
    return 0


def cmd_info(args):
    token, _ = get_token()
    owner, repo = parse_repo(args.repo)
    _, info = request(token, 'GET', '/repos/%s/%s' % (owner, repo))
    print(json.dumps(describe(info), ensure_ascii=False, indent=2))
    return 0


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:  # noqa: BLE001
        pass
    parser = argparse.ArgumentParser(description='用本机 GitHub 凭据调用 GitHub API 处理 fork（不打印 token）')
    sub = parser.add_subparsers(dest='command', required=True)

    p = sub.add_parser('fork', help='创建 fork（可直接指定新仓库名）；已存在同名 fork 会复用')
    p.add_argument('--upstream', required=True, help='上游仓库 URL 或 owner/repo')
    p.add_argument('--name', default='', help='fork 后的仓库名（不填沿用上游仓库名）')
    p.add_argument('--wait', type=float, default=60.0, help='等待 fork 就绪的秒数（默认 60）')
    p.set_defaults(func=cmd_fork)

    p = sub.add_parser('rename', help='重命名仓库')
    p.add_argument('--repo', required=True, help='要改名的仓库（owner/repo）')
    p.add_argument('--new-name', required=True, help='新的仓库名')
    p.set_defaults(func=cmd_rename)

    p = sub.add_parser('set-default-branch', help='设置仓库默认分支')
    p.add_argument('--repo', required=True, help='仓库（owner/repo）')
    p.add_argument('--branch', required=True, help='默认分支名，如 ye17')
    p.set_defaults(func=cmd_set_default_branch)

    p = sub.add_parser('info', help='查看仓库信息（是否 fork、parent、默认分支）')
    p.add_argument('--repo', required=True, help='仓库（owner/repo）')
    p.set_defaults(func=cmd_info)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ApiError, RuntimeError, ValueError) as exc:
        print('[ERROR] %s' % exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
