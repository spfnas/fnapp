#!/usr/bin/env python3
"""放开 magpie 的 CSP frame-ancestors，让飞牛桌面的 iframe 能嵌进来。

飞牛桌面用 iframe 打开 iframe 类型应用，magpie 响应头里带
Content-Security-Policy: frame-ancestors 'self'，跨源祖先链会被浏览器整帧拒绝（灰屏）。
对二进制做等长字节替换：不改文件大小、不动 Go 段偏移，可重复执行。
必须在进程停止后执行（运行中二进制是 Text file busy）。
设置环境变量 MAGPIE_KEEP_CSP=1 可跳过（保留原 CSP 头）。
"""
import os
import sys

PAIRS = [
    (b"frame-ancestors 'self'", b"frame-ancestors *     "),
    (b"Content-Security-Policy", b"X-Content-Security-Poli"),
]


def main():
    if os.environ.get("MAGPIE_KEEP_CSP") == "1":
        print("MAGPIE_KEEP_CSP=1, csp patch skipped")
        return 0
    if len(sys.argv) < 2:
        print("usage: patch_csp.py <magpie-binary>")
        return 2
    path = sys.argv[1]
    if not os.path.isfile(path):
        print("binary not found: %s" % path)
        return 0
    with open(path, "rb") as f:
        data = f.read()
    buf = data
    changed = 0
    for old, new in PAIRS:
        if len(old) != len(new):
            raise SystemExit("length mismatch")
        n = buf.count(old)
        if n:
            buf = buf.replace(old, new)
            changed += n
    if changed == 0:
        print("already patched or nothing to do")
        return 0
    st = os.stat(path)
    tmp = path + ".csp.tmp"
    with open(tmp, "wb") as f:
        f.write(buf)
    os.chmod(tmp, st.st_mode & 0o7777)
    os.replace(tmp, path)
    print("csp patched (%d occurrences)" % changed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
