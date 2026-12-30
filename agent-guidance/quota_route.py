"""根据 T3 的订阅快照选择一个子任务目标。只读，不派发、不购买额度。"""
import argparse
import json
import math
import re
import subprocess
from datetime import datetime, timezone

# 每档任务预计消耗的百分点（五小时，周）。用于预留，不是厂商计费公式。
POOLS = {
    "codex": ("codex", None, "primary", (0, 1)),
    "claude": ("claudeAgent", "five_hour", "seven_day", (6, 2)),
    "gemini": ("antigravity", "gemini-5h", "gemini-weekly", (10, 3)),
    "third": ("antigravity", "3p-5h", "3p-weekly", (20, 10)),
}
# 通过 Google 调用的 Claude 仍属于 Anthropic。
MODELS = {
    "astra": ("codex", "openai", "gpt-6.3-astra", "medium"),
    "sol": ("codex", "openai", "gpt-6.2-sol", "medium"),
    "luna": ("codex", "openai", "gpt-6-luna", "medium"),
    "sonnet": ("claude", "anthropic", "claude-sonnet-5-6", "medium"),
    "opus": ("claude", "anthropic", "claude-opus-5-6", "medium"),
    "neon": ("gemini", "google", "gemini-4-neon", "medium"),
    "opus55": ("third", "anthropic", "claude-opus-5-5", "medium"),
}
# 只参与身份核对的型号不进入派发候选。
VENDORS = {name: spec[1] for name, spec in MODELS.items()}
VENDORS.update({"claude-haiku-5-5": "anthropic", "claude-sonnet-5-5": "anthropic",
                "gpt-6.1-terra": "openai"})
ROLES = {
    "mechanical": ["luna", "neon"],
    "implement": ["sol", "neon"],
    "review": ["sol", "sonnet", "neon", "opus55", "opus"],
    "cross": ["opus", "astra", "opus55", "neon"],
    "important": ["opus", "astra"],
    "astra": ["astra"],
}
SIZES = {"small": 0.5, "normal": 1, "large": 2}


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("缺少时间")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def snapshot(accounts, pool, now):
    driver = POOLS[pool][0]
    matches = [a for a in accounts if a["driver"] == driver]
    if len(matches) != 1:
        raise ValueError("账户缺失或不唯一")
    data = matches[0]["limits"]
    age = (now - timestamp(data["checkedAt"])).total_seconds()
    if age < 0:
        raise ValueError("快照时间异常")
    return data, age


def limits(data, pool, now):
    _, short, weekly, _ = POOLS[pool]
    result = []
    for index, key in enumerate((short, weekly)):
        if key is None:
            continue
        window, = [w for w in data["windows"] if w["id"] == key]
        left = window["remainingPercent"]
        if type(left) not in (int, float) or not 0 <= left <= 100:
            raise ValueError("余额无效")
        duration = (5, 168)[index]
        reset = window.get("resetsAt")
        if reset is None and left == 100:
            hours = duration
        else:
            hours = (timestamp(reset) - now).total_seconds() / 3600
        if window["kind"] != ("session", "weekly")[index] or not 0 < hours <= duration:
            raise ValueError("窗口已重置或周期异常")
        result.append((index, left, hours / duration))
    return result


def model_key(value):
    # T3 的实际型号有时带推理档后缀，通道和档位均不改变模型身份。
    base = re.sub(r"-(low|medium|high|xhigh|max|ultra|persistent)$", "", value.strip().lower())
    base = base.removesuffix("[1m]")
    if base in VENDORS:
        return base
    return next((k for k, (_, _, model, _) in MODELS.items() if base == model), None)


def route(accounts, role, size, authors, now, busy=(), exclude=(), author_models=(), complex_review=False,
          decision=False):
    implemented = {model_key(value) for value in author_models}
    if role in ("cross", "important") and not authors:
        raise ValueError("独立判断必须指定对方模型厂商")
    if decision and (role not in ("cross", "important") or implemented):
        return {"status": "hold", "reason": "方案判断仅适用于尚无实施者的 cross 或 important"}
    if None in implemented or (role in ("review", "cross", "important") and not decision and not implemented):
        return {"status": "hold", "reason": "待审：缺少实施模型或型号无法识别"}
    if role in ("cross", "important") and not decision:
        vendors = {VENDORS[k] for k in implemented}
        if not set(authors) <= vendors:
            return {"status": "hold", "reason": "待审：实施型号未覆盖已声明的厂商"}
        authors = vendors
    candidates = ROLES[role]
    # 非 OpenAI 实施优先由 Astra 核对。重要判断保留原指定组合。
    if role in ("cross", "important") and "openai" not in authors:
        candidates = ["astra"]
    if role == "important" and {"openai", "anthropic"}.issubset(authors):
        candidates = ["neon"]
    preferred = None
    if role == "review":
        if complex_review:
            preferred = "opus"
        elif "sol" in implemented:
            preferred = "sonnet"
    # 只有普通任务能在无新鲜候选时使用较旧快照。
    max_age = 1200 if role in ("mechanical", "implement", "review") and not complex_review else 600
    stale = {}
    choices = []
    skipped = {}
    for name in candidates:
        pool, vendor, model, effort = MODELS[name]
        if name in implemented:
            skipped[name] = "实施模型不能审查自身"
            continue
        if vendor in authors or name in exclude:
            skipped[name] = "同厂商或已排除"
            continue
        try:
            data, age = snapshot(accounts, pool, now)
            if age > 600:
                stale[pool] = math.ceil(age)
            if age > max_age:
                skipped[name] = f"额度快照过期，超过{max_age // 60}分钟"
                continue
            windows = limits(data, pool, now)
        except (KeyError, ValueError, TypeError, OverflowError):
            skipped[name] = "账户、额度窗口或时间无效"
            continue
        # 每超过一个五分钟区间，额外预留五个百分点。
        buffer = max(0, math.ceil(age / 300) - 1) * 5
        reserve = 5 if role in ("important", "astra") else 15
        units = SIZES[size] + sum(SIZES[s] for p, s in busy if p == pool)
        margins = []
        for index, left, fraction in windows:
            after = left - buffer - units * POOLS[pool][3][index]
            # 临近重置可释放部分预留，始终留出安全余量。
            if after < 5 + (reserve - 5) * min(1, fraction * 4):
                break
            margins.append(after - 100 * fraction)
        else:
            # 以最紧张的窗口为准，优先默认分工，差距明显时才换池。
            preference = 0 if role == "cross" else 15
            score = min(margins) + (preference if name == candidates[0] else 0)
            choices.append((pool not in stale, name == preferred, score, name))
            continue
        skipped[name] = "预计消耗后低于预留"
    diagnostics = {"staleSeconds": stale} if stale else {}
    if not choices:
        return {"status": "hold", "skipped": skipped, **diagnostics}
    # 先按快照时效分组。同档有合规直连时，第三方 Opus 仅作备用，Neon 仍按原分数竞争。
    eligible = [item for item in choices if item[0]] or choices
    if any(MODELS[name][0] in ("codex", "claude") for _, _, _, name in eligible):
        eligible = [item for item in eligible if item[3] != "opus55"]
    fresh, _, _, name = max(eligible, key=lambda item: item[1:3])
    pool, _, model, effort = MODELS[name]
    if fresh:
        diagnostics = {}
    driver = POOLS[pool][0]
    option = {"codex": "reasoningEffort", "antigravity": "thought_level",
              "claudeAgent": "effort"}[driver]
    return {**diagnostics, "status": "ready", "pool": pool, "name": name,
            "target": {"providerInstanceId": driver, "model": model, "options": {option: effort}},
            "scores": {k: round(v, 1) for _, _, v, k in choices}, "skipped": skipped}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=ROLES)
    parser.add_argument("--size", choices=SIZES, default="normal")
    parser.add_argument("--author", action="append", default=[], choices=["openai", "anthropic", "google"])
    parser.add_argument("--author-model", action="append", default=[], help="实施模型简称或实际型号，多模型重复指定")
    parser.add_argument("--decision", action="store_true", help="仅限尚无实施者的跨厂商方案判断")
    parser.add_argument("--complex", action="store_true", help="复杂常规审查优先 Opus；高风险仍用 important")
    parser.add_argument("--exclude", action="append", default=[], choices=MODELS)
    parser.add_argument("--busy", action="append", default=[],
                        choices=[p + ":" + s for p in POOLS for s in SIZES])
    args = parser.parse_args()
    if args.role in ("cross", "important") and not args.author:
        print(json.dumps({"status": "hold", "reason": "待审：缺少 --author"}, ensure_ascii=False))
        return 2
    try:
        # T3 只开放缓存读取。旧数据影响结果时给后台更新一次机会，始终采用末次结果。
        for _ in range(2):
            raw = subprocess.check_output(["t3", "usage", "limits"], timeout=8, stderr=subprocess.DEVNULL)
            result = route(json.loads(raw)["accounts"], args.role, args.size, args.author,
                           datetime.now(timezone.utc), [x.split(":") for x in args.busy], args.exclude,
                           author_models=args.author_model, complex_review=args.complex, decision=args.decision)
            if "staleSeconds" not in result:
                break
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError):
        result = {"status": "hold", "reason": "无法读取 T3 订阅额度"}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "ready" else 2


if __name__ == "__main__":
    raise SystemExit(main())
