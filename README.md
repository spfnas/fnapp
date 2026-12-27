# fnapp — Magpie 的飞牛 fnOS 应用源

这是把 [yetone/magpie](https://github.com/yetone/magpie) 打成飞牛 fnOS 原生 fpk（不用 Docker）的个人第三方应用源，按 [FnDepot 外部源规范 V2](https://github.com/EWEDLCM/FnDepot) 发布。

- 应用名：`magpie`
- 源码/上游：<https://github.com/yetone/magpie>（MIT）
- 上游发布仓库：<https://github.com/yetone/magpie-releases>
- 本仓库同时是 FnDepot 的源：根目录的 `fnpack.json` 就是源清单

## 在飞牛上添加源

在 FnDepot（应用商店 → 第三方源）里添加：

```
https://github.com/spfnas/fnapp
```

（需要支持 V2 源的 FnDepot 客户端，0.0.7 以上。）

装好后的 Magpie：

- Web 管理页：`http://NAS地址:3430`（首次访问用 `http://NAS地址:3430/?k=你的密钥`，登录后浏览器会记住）
- 网关（给 Agent 用）：`http://NAS地址:3425`，也可以用 `http://NAS地址:3430`
- Web 访问密钥 `MAGPIE_WEB_KEY`：安装时在向导里填写（16 位以上，只能包含字母、数字和 `- . _ ~`）；装好后在「应用中心 → Magpie → 应用设置」里能查看和修改
- 数据目录：`@appdata/magpie`（配置在其下的 `config/magpie`）

## 自动构建

`.github/workflows/build.yml` 每 6 小时检查一次 [yetone/magpie-releases](https://github.com/yetone/magpie-releases) 的最新正式版；发现新版本后：

1. 下载 `magpie-cli-linux-amd64` 和 `magpie-cli-linux-arm64`
2. 用 [fnpack](https://developer.fnnas.com/docs/cli/fnpack/) 打两个架构的 fpk（`x86` / `arm`）
3. 在本仓库的 Releases 里发布 `magpie-<版本>`（资产是两个 fpk）
4. 更新 `fnpack.json`（新版本号、sha256、大小、下载地址），保留最近 3 个版本

也可以手动触发：Actions → **Build magpie fpk** → Run workflow（可填指定版本号）。

## 本地打包

```bash
# 需要先装 fnpack（飞牛官方打包工具）
curl -o /usr/local/bin/fnpack https://static2.fnnas.com/fnpack/fnpack-1.3.4-linux-amd64
chmod +x /usr/local/bin/fnpack

GITHUB_OWNER=spfnas bash scripts/build-fpk.sh 0.1.7862 x86 /path/to/magpie-cli-linux-amd64 dist/magpie-0.1.7862-x86.fpk
```

更新源清单：

```bash
python3 scripts/update_fnpack.py 0.1.7862 --owner spfnas \
  --changelog-file changelog.txt \
  --x86 dist/magpie-0.1.7862-x86.fpk --arm dist/magpie-0.1.7862-arm.fpk
```

## 目录

- `template/` — fnpack 项目模板（manifest、cmd 生命周期脚本、wizard 向导、ui 入口配置）
- `scripts/build-fpk.sh` — 按版本/架构打 fpk
- `scripts/update_fnpack.py` — 写 `fnpack.json`（FnDepot V2 源清单）
- `assets/` — 应用图标
- `.github/workflows/build.yml` — 定时检查上游并自动出包

## 说明

- fpk 是未签名包（`fnpack build --nosign`），和 FnDepot 上其他第三方包一样；安装时系统可能会提示非官方来源。
- 本仓库只做打包，不修改 magpie 本身。
