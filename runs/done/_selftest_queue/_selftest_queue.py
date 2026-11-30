"""自测：runs/ 自动队列能不能跑通，以及环境是不是它说的那样。"""

print("== 我做了什么 ==")
print("  跑一个自测脚本：确认队列通了、环境对得上、模型目录可读。")
print()

print("== 原始输出 ==")
import sys, platform, os, time
print(f"  python       {sys.version.split()[0]}")
print(f"  platform     {platform.system()} {platform.release()}")
print(f"  cwd          {os.getcwd()}")
t0 = time.time()
try:
    import torch
    print(f"  torch        {torch.__version__}  cuda={torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"  gpu          {torch.cuda.get_device_name(0)}")
except Exception as e:
    print(f"  torch        FAIL {type(e).__name__}")
try:
    import transformers
    print(f"  transformers {transformers.__version__}")
except Exception as e:
    print(f"  transformers FAIL {type(e).__name__}")

mp = r"D:\qcr\EntropyDrivenAI\models"
print(f"  model dir    {mp}")
print(f"    exists     {os.path.isdir(mp)}")
if os.path.isdir(mp):
    for n in sorted(os.listdir(mp)):
        p = os.path.join(mp, n)
        if os.path.isfile(p) and (n.endswith('.bin') or n in ('config.json','tokenizer.json')):
            print(f"    {n:42} {os.path.getsize(p):>14,} B")

print()
print("== 我没测什么 ==")
print("  · 没加载模型（只看了目录）")
print("  · 没测队列的并发（一次只该有一个脚本）")
print(f"  用时 {time.time()-t0:.2f}s")
