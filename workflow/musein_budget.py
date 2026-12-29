#!/usr/bin/env python3
"""Check local Musein receipts. --quote is an online price inquiry, never a submission."""

import argparse
import hashlib
import json
import subprocess as sp
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def credits(num):
    x = Decimal(str(num))
    if not x.is_finite() or x < 0:
        raise ValueError("Invalid point count")
    return x


def fingerprint(spec, root):
    def image_hash(name):
        img = (root / name).resolve(strict=True)
        if not img.is_relative_to(root) or not img.is_file():
            raise ValueError("Image must be in your project")
        return hashlib.sha256(img.read_bytes()).hexdigest()

    data = [
        spec["model"],
        spec["prompt"].strip(),
        spec["params"],
        [image_hash(x) for x in spec["images"]],
    ]
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def ledger(folder, root, *, allow_missing_inputs=False):
    seen = set()
    total = Decimal("0")
    family = Counter()
    series = Counter()
    paid = {}
    pending = []
    for file in sorted(folder.glob("*.receipt.json")):
        receipt = read(file)
        task = receipt.get("task_id") or receipt.get("take")
        if not task or not receipt.get("status"):
            raise ValueError("Incomplete record " + file.name)
        if task in seen:
            raise ValueError("Duplicate task receipt " + file.name)
        seen.add(task)
        usage = receipt.get("usage") or {}
        if (
            receipt["status"] not in ("succeeded", "failed", "cancelled")
            or "points_consumed" not in usage
        ):
            pending.append(file.name)
            continue
        cost = credits(usage["points_consumed"])
        model = receipt["model_id"]
        total += cost
        family[model] += cost
        series[model] += 1
        specpath = folder / (file.name.removesuffix(".receipt.json") + ".json")
        if specpath.exists():
            spec = read(specpath)
            if spec["model"] != model:
                raise ValueError("Requested / actual model mismatch " + file.name)
            if receipt["status"] == "succeeded":
                if "take" in receipt and not all((root / p).is_file() for p in spec["images"]):
                    if not allow_missing_inputs:
                        raise ValueError("Quote needs the full media pack")
                else:
                    paid[fingerprint(spec, root)] = specpath.stem
    return total, family, series, paid, pending


def online(spec, root):
    # A dry run can still upload its references. Only call for approved material.
    r = [
        "musein",
        "gen",
        "--endpoint",
        "ai",
        "--strict-model",
        "--json",
        "--dry-run",
        "--type",
        "video",
        "-m",
        spec["model"],
        "-p",
        spec["prompt"],
        "-n",
        "1",
        "--timeout",
        "120s",
    ]
    for name in spec["images"]:
        r.extend(["--image", str((root / name).resolve(strict=True))])
    for k, v in spec["params"].items():
        if not isinstance(v, (int, str, float, bool)):
            raise ValueError("Flat JSON parameters required")
        r.extend(["--param", k + "=" + (str(v).lower() if isinstance(v, bool) else str(v))])
    proc = sp.run(r, capture_output=True, timeout=150)
    if proc.returncode:
        raise ValueError(f"Musein 查询未成功，退出码 {proc.returncode}。请先核对登录、模型和参数。")
    doc = json.loads(proc.stdout)
    if doc.get("status") != "estimated" or doc.get("model_id") != spec["model"]:
        raise ValueError("未返回指定模型报价")
    return credits(doc["usage"]["points_estimated"]), credits(doc["usage"]["balance_before"])


def main():
    parser = argparse.ArgumentParser(
        description="默认只汇总本地实际费用。--quote 会向 musein.ai 发送图片和提示词询价，始终不提交任务。"
    )
    parser.add_argument("folder", type=Path, help="包含 *.receipt.json 及同名请求 JSON 的目录")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="图片路径的基准目录")
    parser.add_argument("--cap", type=credits, help="本项目累计积分上限")
    parser.add_argument("--quote", type=Path, nargs="+", help="仅在线询价，附图可能被上传")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not args.folder.is_dir():
        raise ValueError("缺少账本目录")
    total, family, series, paid, pending = ledger(
        args.folder, root, allow_missing_inputs=not args.quote
    )
    for k in sorted(family):
        print(k, "·", series[k], "条 ·", family[k], "积分")
    print("确认消耗", total, "积分")
    if args.cap is not None:
        print("项目余量", args.cap - total, "积分")
    if pending:
        print("存在待核对回执，不能确认可用余额。", " ".join(pending))
        return 2
    planned = Decimal("0")
    available = None
    duplicate = False
    for name in args.quote or []:
        spec = read(name)
        sig = fingerprint(spec, root)
        if sig in paid:
            print(name.stem, "与已记录请求相同，优先复用", paid[sig])
            duplicate = True
        cost, balance = online(spec, root)
        planned += cost
        available = min(available, balance) if available is not None else balance
        paid[sig] = name.stem
        print(
            name.stem,
            spec["model"],
            spec["params"].get("duration"),
            "秒",
            spec["params"].get("resolution"),
            "单条预估",
            cost,
            "积分",
        )
    if available is not None:
        print("报价合计", planned, "账户可用", available, "无任务提交")
    if (available is not None and planned > available) or (
        args.cap is not None and total + planned > args.cap
    ):
        print("超出本项目上限或账户可用积分。")
        return 3
    if duplicate:
        return 4
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, sp.SubprocessError, ArithmeticError) as exc:
        print("无法确认费用。", str(exc)[:180], file=sys.stderr)
        sys.exit(2)
