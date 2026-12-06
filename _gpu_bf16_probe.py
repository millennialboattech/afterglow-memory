# -*- coding: utf-8 -*-
"""这台机器的 GPU 到底支持不支持 bf16 加速 —— 10 秒出结果。

只拷来跑，不改任何东西。
对比 fp32 / fp16 / bf16 的矩阵乘耗时，看 bf16 是否真的快。
"""
import sys
import time

import torch

print("== 环境 ==")
print("  torch       :", torch.__version__)
print("  cuda        :", torch.version.cuda)
print("  available   :", torch.cuda.is_available())
if torch.cuda.is_available():
    print("  device      :", torch.cuda.get_device_name(0))
    cc = torch.cuda.get_device_capability(0)
    print("  capability  :", cc, "(major.minor)")
    print("  total mem   : %.1f GB" % (torch.cuda.get_device_properties(0).total_memory / 1e9))
    print("  bf16 support:", torch.cuda.is_bf16_supported())
print()


def bench(dtype, n=24, size=4096):
    x = torch.randn(size, size, device="cuda", dtype=dtype)
    y = torch.randn(size, size, device="cuda", dtype=dtype)
    # 预热
    for _ in range(3):
        z = x @ y
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(n):
        z = x @ y
    torch.cuda.synchronize()
    dt = (time.perf_counter() - t0) / n
    tflops = 2 * size ** 3 / dt / 1e12
    return dt * 1000, tflops


if not torch.cuda.is_available():
    print("没有 CUDA，退出")
    sys.exit(0)

print("== 4096x4096 矩阵乘（越大越慢；TFLOPS 越高越好）==")
print(f"  {'dtype':<10}{'ms':>10}{'TFLOPS':>10}")
results = {}
for name, dt in (("float32", torch.float32),
                 ("float16", torch.float16),
                 ("bfloat16", torch.bfloat16)):
    try:
        ms, tf = bench(dt)
        results[name] = (ms, tf)
        print(f"  {name:<10}{ms:>10.2f}{tf:>10.2f}")
    except Exception as e:
        print(f"  {name:<10}  失败: {type(e).__name__}: {e}")

print()
if "float32" in results and "bfloat16" in results:
    r32 = results["float32"][1]
    r16 = results["bfloat16"][1]
    print(f"== 判读 ==")
    print(f"  bf16 / fp32 速度比 : {r16 / r32:.2f}x")
    if r16 / r32 > 3:
        print("  ⇒ 这张卡【有】bf16 Tensor Core 加速（比 fp32 快 3 倍以上）")
    elif r16 / r32 > 1.3:
        print("  ⇒ 有部分加速，但不是满血 Tensor Core")
    else:
        print("  ⇒ 这张卡【没有】bf16 加速 —— bf16 只是省显存，不快")
