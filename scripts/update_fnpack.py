#!/usr/bin/env python3
"""把新版本写进 FnDepot 外部源根目录的 fnpack.json（V2）。"""

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

APP = "magpie"
TZ = timezone(timedelta(hours=8))

DISPLAY_NAME = "Magpie"
DESC = ("把已订阅的 Claude、ChatGPT、GitHub Copilot、Gemini、Grok 等套餐以及各类模型配额"
        "汇聚成一个本地 AI 网关，所有 AI Agent 都能共用；某个配额用尽时自动切换到下一个。"
        "Web 管理页端口 3430，网关端口 3425。")
CATEGORIES = ["AI赋能", "编程开发"]
ICON_URL = "assets/icon-256.png"
SERVICE_PORT = "3430"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def version_key(v):
    """数字段按数字比较，其他按字符串；用于排序/取最新几个版本。"""
    parts = re.split(r"[.\-+]", v)
    out = []
    for p in parts:
        out.append((0, int(p)) if p.isdigit() else (1, p))
    return out


def base_source(owner):
    return {
        "schema_version": "2",
        "source_info": {
            "name": "fnapp",
            "author": owner,
            "homepage": f"https://github.com/{owner}/fnapp",
            "description": "个人维护的飞牛 fnOS 第三方应用源",
        },
        "apps": {},
    }


def ensure_app(doc, owner):
    apps = doc.setdefault("apps", {})
    app = apps.setdefault(APP, {})
    app.update({
        "display_name": DISPLAY_NAME,
        "desc": DESC,
        "platform": ["all"],
        "categories": CATEGORIES,
        "icon_url": ICON_URL,
        "maintainer": "yetone",
        "maintainer_url": "https://github.com/yetone/magpie",
        "distributor": owner,
        "distributor_url": f"https://github.com/{owner}/fnapp",
        "run_as": "package",
        "install_type": "",
        "is_docker": False,
        "service_port": SERVICE_PORT,
    })
    app.setdefault("releases", {})
    return app


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", default="fnapp")
    ap.add_argument("--changelog-file")
    ap.add_argument("--x86")
    ap.add_argument("--arm")
    ap.add_argument("--fnpack-json", default="fnpack.json")
    ap.add_argument("--keep", type=int, default=3)
    args = ap.parse_args()

    version = args.version.lstrip("v")

    doc = None
    if os.path.exists(args.fnpack_json):
        with open(args.fnpack_json, encoding="utf-8") as f:
            doc = json.load(f)
    if not isinstance(doc, dict) or doc.get("schema_version") != "2":
        doc = base_source(args.owner)

    app = ensure_app(doc, args.owner)
    releases = app["releases"]

    changelog = ""
    if args.changelog_file and os.path.exists(args.changelog_file):
        changelog = open(args.changelog_file, encoding="utf-8").read().strip()

    packages = {}
    for arch, path in (("x86", args.x86), ("arm", args.arm)):
        if not path:
            continue
        if not os.path.exists(path):
            print(f"missing package: {path}", file=sys.stderr)
            sys.exit(1)
        pkg_name = os.path.basename(path)
        packages[arch] = {
            "download_url": f"https://github.com/{args.owner}/{args.repo}/releases/download/"
                            f"magpie-{version}/{pkg_name}",
            "sha256": sha256_file(path),
            "size": os.path.getsize(path),
        }

    if not packages:
        print("no packages given", file=sys.stderr)
        sys.exit(1)

    release = {
        "updated_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "packages": packages,
    }
    if changelog:
        release["changelog"] = changelog

    releases[version] = release

    # 只保留最新的若干个版本
    ordered = sorted(releases, key=version_key)
    for old in ordered[: max(0, len(ordered) - args.keep)]:
        releases.pop(old, None)

    app["releases"] = {k: releases[k] for k in sorted(releases, key=version_key)}

    with open(args.fnpack_json, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"updated {args.fnpack_json}: magpie {version} ({', '.join(packages)})")


if __name__ == "__main__":
    main()
