#!/usr/bin/env bash
# 用 fnpack 打包一个架构的 magpie fpk
#
# 用法: build-fpk.sh <version> <x86|arm> <magpie-cli-binary> <输出 fpk 路径>
# 环境变量:
#   FNPACK         fnpack 可执行文件（默认 fnpack）
#   GITHUB_OWNER   本仓库的 GitHub 用户名/组织名，写进 manifest 的 distributor
set -euo pipefail

VERSION="${1:?usage: build-fpk.sh <version> <x86|arm> <binary> <out.fpk>}"
ARCH="${2:?arch}"
BIN="${3:?binary}"
OUT="${4:?output fpk}"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FNPACK="${FNPACK:-fnpack}"

case "${ARCH}" in
  x86|arm) ;;
  *) echo "arch must be x86 or arm, got: ${ARCH}" >&2; exit 1 ;;
esac

if [ ! -f "${BIN}" ]; then
  echo "binary not found: ${BIN}" >&2
  exit 1
fi

WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT
PROJ="${WORK}/magpie"
cp -R "${ROOT}/template" "${PROJ}"

# 版本与平台
sed -i "s/^version[[:space:]]*=.*/version                    = ${VERSION}/" "${PROJ}/manifest"
sed -i "s/^platform[[:space:]]*=.*/platform                   = ${ARCH}/" "${PROJ}/manifest"

if [ -n "${GITHUB_OWNER:-}" ]; then
  sed -i "s/__GITHUB_OWNER__/${GITHUB_OWNER}/g" "${PROJ}/manifest"
else
  sed -i "s/__GITHUB_OWNER__/fnapp/g" "${PROJ}/manifest"
fi

# 程序与权限
install -m 0755 "${BIN}" "${PROJ}/app/magpie"
chmod +x "${PROJ}"/cmd/*

mkdir -p "${PROJ}/app/ui/images"
cp "${ROOT}/assets/icon-64.png" "${PROJ}/app/ui/images/icon_64.png"
cp "${ROOT}/assets/icon-256.png" "${PROJ}/app/ui/images/icon_256.png"
cp "${ROOT}/assets/icon-256.png" "${PROJ}/ICON_256.PNG"
cp "${ROOT}/assets/icon-64.png" "${PROJ}/ICON.PNG"

(
  cd "${PROJ}"
  FNPACK="${FNPACK}" "${FNPACK}" build --nosign
)

if [ ! -f "${PROJ}/magpie.fpk" ]; then
  echo "fnpack build 没生成 magpie.fpk" >&2
  exit 1
fi

mkdir -p "$(dirname "${OUT}")"
cp "${PROJ}/magpie.fpk" "${OUT}"
echo "built ${OUT}"
