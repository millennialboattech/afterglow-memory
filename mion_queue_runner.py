"""runs/ 自动队列的跑手。

用法：
    python mion_queue_runner.py --token-file <path> [--once] [--interval 600]

做什么：
    1. 拉 afterglow-memory 的 runs/pending/ 列表
    2. 对每个 .py：
       a. 先扫一遍，看它有没有碰那四个禁读目录（碰到就拒跑，写进 result.json）
       b. 下载到 D:\\qcr\\sandbox_zhiwei\\runs\\<name>\\
       c. 跑（subprocess，超时 600 秒，stdout+stderr 全文留下）
       d. 把 脚本原文 / output.txt / env.json / result.json 推到 runs/done/<name>/
       e. 从 pending 删掉
    3. --once 跑一轮就退；否则每 --interval 秒一轮

规矩（本仓库 runs/README.md §一 / §四）：
    · 脚本一字不改地跑，也一字不改地留在 done 里
    · output.txt 是全文，不删不摘要
    · 不解释结果
    · 跑不动 / 超时 / 报错，也原样记下

token 不写死：仓库里这份不含任何 token 路径，运行时由 --token-file 传入。
"""
import argparse
import base64
import json
import os
import platform
import shutil
import subprocess
import sys
import time

import requests

REPO = "millennialboattech/afterglow-memory"
BRANCH = "main"
PENDING = "runs/pending"
DONE = "runs/done"
WORKROOT = r"D:\qcr\sandbox_zhiwei\runs"
TIMEOUT = 600
SENSITIVE = (
    r"D:\qcr\Mion-harness-home",
    r"D:\qcr\Mion",
    r"D:\qcr\OpenClaw",
    r"D:\qcr\deepseek-harness",
)


def session(token):
    s = requests.Session()
    s.trust_env = False
    s.proxies = {"http": None, "https": None}
    s.headers.update({
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "mion-queue-runner",
    })
    return s


def api(s, method, path, **kw):
    r = s.request(method, f"https://api.github.com/repos/{REPO}{path}", timeout=60, **kw)
    return r


def list_pending(s):
    r = api(s, "GET", f"/contents/{PENDING}?ref={BRANCH}")
    if r.status_code == 404:
        return []
    r.raise_for_status()
    return [x for x in r.json() if x["name"].endswith(".py")]


def fetch_file(s, path):
    r = api(s, "GET", f"/contents/{path}?ref={BRANCH}")
    r.raise_for_status()
    j = r.json()
    return base64.b64decode(j["content"]), j["sha"]


def put_file(s, path, content_bytes, message):
    body = {
        "message": message,
        "content": base64.b64encode(content_bytes).decode(),
        "branch": BRANCH,
    }
    r = api(s, "PUT", f"/contents/{path}", json=body)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"PUT {path} -> {r.status_code}: {r.text[:300]}")
    return r.json()


def delete_file(s, path, sha, message):
    r = api(s, "DELETE", f"/contents/{path}", json={
        "message": message, "sha": sha, "branch": BRANCH})
    if r.status_code not in (200, 204):
        raise RuntimeError(f"DELETE {path} -> {r.status_code}: {r.text[:300]}")


def scan_forbidden(text):
    hits = [p for p in SENSITIVE if p.lower() in text.lower()]
    return hits


def env_record():
    rec = {
        "python": sys.version.split()[0],
        "platform": f"{platform.system()} {platform.release()}",
        "cwd": None,
        "torch": None,
        "transformers": None,
        "cuda": None,
        "gpu": None,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    try:
        import torch
        rec["torch"] = torch.__version__
        rec["cuda"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            rec["gpu"] = torch.cuda.get_device_name(0)
    except Exception:
        pass
    try:
        import transformers
        rec["transformers"] = transformers.__version__
    except Exception:
        pass
    return rec


def run_one(s, item, token_file=""):
    name = item["name"]
    stem = name[:-3]
    print(f"--- {name} ---")

    raw, sha = fetch_file(s, item["path"])
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", "replace")

    hits = scan_forbidden(text)
    if hits:
        msg = f"拒跑：脚本提到禁读路径 {hits}"
        print(f"  {msg}")
        put_file(s, f"{DONE}/{stem}/result.json",
                 json.dumps({"status": "REFUSED", "reason": msg,
                             "sensitive_hits": hits},
                            ensure_ascii=False, indent=2).encode(),
                 f"runs: {stem} 拒跑（禁读路径）")
        delete_file(s, item["path"], sha, f"runs: {stem} 已拒跑，移出 pending")
        return

    workdir = os.path.join(WORKROOT, stem)
    if os.path.isdir(workdir):
        shutil.rmtree(workdir, ignore_errors=True)
    os.makedirs(workdir, exist_ok=True)
    script_path = os.path.join(workdir, name)
    with open(script_path, "wb") as f:
        f.write(raw)

    env = env_record()
    env["cwd"] = workdir

    t0 = time.time()
    timed_out = False
    try:
        p = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", name],
            cwd=workdir, capture_output=True, timeout=TIMEOUT,
        )
        out = p.stdout + p.stderr
        code = p.returncode
    except subprocess.TimeoutExpired as e:
        timed_out = True
        out = (e.stdout or b"") + (e.stderr or b"")
        code = None
    dur = round(time.time() - t0, 1)

    env["duration_s"] = dur
    result = {"status": "TIMEOUT" if timed_out else ("OK" if code == 0 else "ERROR"),
              "exit_code": code, "duration_s": dur, "timeout_s": TIMEOUT}

    print(f"  {result['status']}  exit={code}  {dur}s  {len(out)} B 输出")

    base = f"{DONE}/{stem}"
    put_file(s, f"{base}/{name}", raw, f"runs: {stem} 脚本原文（一字未改）")
    put_file(s, f"{base}/output.txt", out, f"runs: {stem} 原始输出（stdout+stderr 全文）")
    put_file(s, f"{base}/env.json",
             json.dumps(env, ensure_ascii=False, indent=2).encode(),
             f"runs: {stem} 环境记录")
    put_file(s, f"{base}/result.json",
             json.dumps(result, ensure_ascii=False, indent=2).encode(),
             f"runs: {stem} 结果（{result['status']}）")
    delete_file(s, item["path"], sha, f"runs: {stem} 已跑完，移出 pending")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token-file", required=True)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=int, default=600)
    a = ap.parse_args()

    with open(a.token_file, "r", encoding="utf-8") as f:
        token = f.read().strip()
    s = session(token)

    while True:
        try:
            items = list_pending(s)
            if items:
                print(f"[{time.strftime('%H:%M:%S')}] pending {len(items)} 项")
                for it in items:
                    run_one(s, it)
            else:
                print(f"[{time.strftime('%H:%M:%S')}] pending 空")
        except Exception as e:
            print(f"  轮询出错: {type(e).__name__}: {e}")
        if a.once:
            break
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
