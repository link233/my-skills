#!/usr/bin/env python3
"""精致生活选股筛选器 (A股 + 港股)。

不做任何网络请求：所有数字由调用方先从 cn-markets / web-search 取好再喂进来。
子命令:
  gate       硬性门槛 G1~G12
  score      四支柱加权评分 + 调整项 + 分层
  portfolio  选股 + 配权 + 组合校验
"""

import argparse
import json
import math
import re
import sys

# --- default config -------------------------------------------------------

DEFAULT_CONFIG = {
    "markets": ["A股", "港股"],
    "allow_bse": False,
    "min_listed_years": 1.0,
    # 单位：百万本币 (A股=人民币百万, 港股=百万港元)
    "mkt_cap_floor": {"A股": 5000.0, "港股": 3000.0},
    "adv20_floor": {"A股": 50.0, "港股": 20.0},
    "gross_margin_floor": {"品牌": 40.0, "渠道": 25.0, "服务": 35.0},
    "roe_floor": 12.0,
    "roe_floor_mature": 9.0,
    "ocf_ni_floor": 0.8,
    "ocf_ni_hard_fail": 0.5,
    "debt_cap": 60.0,
    "debt_cap_relaxed": 70.0,
    "mature_ocf_floor": 1.0,
    "pe_mature_cap": 25.0,
    "ni_cagr_mature_floor": -5.0,
    # 港股财务无数据源：保留标的但跳过财报类门槛，评分-5且港股权重上限降至30%
    "allow_unverified_hk": True,
    "dim_cap_pct": 40.0,
    "sector_cap_pct": 30.0,
    "hk_cap_unverified_pct": 30.0,
    "mod_overseas_pct": {"min": 20.0, "delta": 3.0},
    "mod_dividend": {"min": 3.0, "delta": 2.0},
    "mod_peg_cheap": {"max": 0.8, "delta": 3.0},
    "mod_ocf_strong": {"min": 1.2, "delta": 2.0},
    "mod_leverage_high": {"min": 50.0, "delta": -3.0},
    "mod_ni_negative": {"delta": -8.0},
    "mod_thin_liquidity": {"multiple": 2.0, "delta": -2.0},
    "mod_hk_unverified": {"delta": -5.0},
    "tier_thresholds": [(80, "优选"), (70, "标配"), (60, "观察")],
}

RISK_PROFILES = {
    "conservative": {"peg_cap": 1.0, "single_cap_pct": 10.0, "hk_cap_pct": 30.0,
                     "min_growth": 8.0, "mature_div_floor": 4.0},
    "balanced": {"peg_cap": 1.2, "single_cap_pct": 15.0, "hk_cap_pct": 40.0,
                 "min_growth": 10.0, "mature_div_floor": 3.0},
    "aggressive": {"peg_cap": 1.5, "single_cap_pct": 20.0, "hk_cap_pct": 40.0,
                   "min_growth": 15.0, "mature_div_floor": 2.5},
}

SCORE_WEIGHTS = {
    "theme_purity": 0.30,
    "moat": 0.25,
    "growth_quality": 0.25,
    "valuation_discipline": 0.20,
}

TIERS = [(80, "优选"), (70, "标配"), (60, "观察")]

RE_A_CODE = re.compile(r"^\d{6}$")
RE_HK_CODE = re.compile(r"^\d{5}$")


# --- helpers --------------------------------------------------------------

def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as exc:
        raise SystemExit(f"无法读取 {path}: {exc}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path} 不是合法 JSON: {exc}")


def metric(cand, key):
    """Return float or None (missing)."""
    val = cand.get("metrics", {}).get(key)
    if val is None or val == "" or val == "N/A":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def score_of(cand, key):
    val = cand.get("scores", {}).get(key)
    if val is None:
        return None
    try:
        return max(0.0, min(100.0, float(val)))
    except (TypeError, ValueError):
        return None


def deep_update(dst, src):
    for key, val in src.items():
        if isinstance(val, dict) and isinstance(dst.get(key), dict):
            deep_update(dst[key], val)
        else:
            dst[key] = val
    return dst


def load_config(path):
    """返回 (合并后的配置, 用户显式覆盖项)。用户覆盖优先级最高。"""
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    user = load_json(path) if path else {}
    deep_update(cfg, user)
    return cfg, user


def profile(cfg, user, risk):
    if risk not in RISK_PROFILES:
        raise SystemExit(f"unknown risk: {risk} (choose from {sorted(RISK_PROFILES)})")
    out = dict(cfg)
    out.update(RISK_PROFILES[risk])
    return deep_update(out, user)


def limits(cfg):
    """回显本次实际生效的阈值，便于复跑核对。"""
    return {k: cfg[k] for k in ("peg_cap", "single_cap_pct", "min_growth", "mature_div_floor",
                                "hk_cap_pct", "dim_cap_pct", "sector_cap_pct", "roe_floor",
                                "ocf_ni_floor", "debt_cap", "pe_mature_cap", "allow_bse")
            if k in cfg}


# --- gates ----------------------------------------------------------------

def hk_unverified(cand):
    return bool(cand.get("metrics", {}).get("hk_financials_unverified"))


def is_mature(cand, cfg):
    """成熟龙头通道：高股息 + 强现金流。"""
    dy = metric(cand, "dividend_yield")
    ocf = metric(cand, "ocf_to_ni_3y")
    if dy is None or ocf is None:
        return False
    return dy >= cfg["mature_div_floor"] and ocf >= cfg["mature_ocf_floor"]


def gate_candidate(cand, cfg):
    """Return (passed, reasons). reasons 为空表示通过。"""
    r = []
    code = str(cand.get("code", "")).strip()
    name = cand.get("name", code)
    market = cand.get("market")
    f = cand.get("flags", {}) or {}

    # G1 市场
    if market not in cfg["markets"]:
        r.append(f"G1 市场非法: {market!r}（仅 A股/港股，美股与 ADR 直接淘汰）")
        return False, r, []
    if re.match(r"^[A-Za-z]", code):
        r.append(f"G1 疑似美股/ADR 代码: {code}")

    # G2 代码规范
    if market == "A股" and not RE_A_CODE.match(code):
        r.append(f"G2 A股代码须为6位数字: {code!r}")
    if market == "港股" and not RE_HK_CODE.match(code):
        r.append(f"G2 港股代码须为5位补零: {code!r}")

    # G3 状态
    if f.get("st"):
        r.append("G3 ST/*ST")
    if f.get("suspended"):
        r.append("G3 停牌中")
    if f.get("audit_standard") is False:
        r.append("G3 非标准审计意见")
    if f.get("under_investigation"):
        r.append("G3 立案调查中")
    years = f.get("listed_years")
    if years is None:
        r.append("G3 数据缺失:listed_years")
    elif float(years) < cfg["min_listed_years"]:
        r.append(f"G3 上市不满{cfg['min_listed_years']}年: {years}")

    # G11 北交所
    if market == "A股" and code.startswith("8") and not cfg["allow_bse"]:
        r.append("G11 北交所标的默认不入组合（allow_bse=false）")

    # G4 规模 / G5 流动性
    cap_floor = cfg["mkt_cap_floor"].get(market, 0)
    adv_floor = cfg["adv20_floor"].get(market, 0)
    mcap = metric(cand, "mkt_cap")
    adv = metric(cand, "adv20")
    if mcap is None:
        r.append("G4 数据缺失:mkt_cap")
    elif mcap < cap_floor:
        r.append(f"G4 总市值 {mcap:.0f} 百万 {market} < {cap_floor:.0f}")
    if adv is None:
        r.append("G5 数据缺失:adv20")
    elif adv < adv_floor:
        r.append(f"G5 近20日日均成交额 {adv:.0f} 百万 < {adv_floor:.0f}")

    # 港股财务未验证：跳过 G6~G10 财报类门槛，但仍须过 G1~G5 与 G12
    skip_financials = hk_unverified(cand) and market == "港股" and cfg["allow_unverified_hk"]
    mature = is_mature(cand, cfg)
    miss = []

    def need(key, gate_id):
        v = metric(cand, key)
        if v is None and not skip_financials:
            miss.append(f"{gate_id} 数据缺失:{key}")
        return v

    # G6 毛利率（按业务模型）
    biz = cand.get("business", "品牌")
    gm_floor = cfg["gross_margin_floor"].get(biz, cfg["gross_margin_floor"]["品牌"])
    gm = metric(cand, "gross_margin")
    if not skip_financials:
        if gm is None:
            miss.append("G6 数据缺失:gross_margin")
        elif gm < gm_floor:
            r.append(f"G6 {biz}型毛利率 {gm:.1f}% < {gm_floor:.0f}%")

    # G7 ROE
    roe = need("roe_3y_avg", "G7")
    if roe is not None and not skip_financials:
        floor = cfg["roe_floor_mature"] if mature else cfg["roe_floor"]
        if roe < floor:
            r.append(f"G7 ROE近3年均值 {roe:.1f}% < {floor:.0f}%"
                     + ("（成熟通道）" if mature else ""))

    # G8 成长
    rev = need("rev_cagr_3y", "G8")
    ni = need("ni_cagr_3y", "G8")
    if not skip_financials and rev is not None and ni is not None:
        if mature:
            bad = rev < 0 or ni < cfg["ni_cagr_mature_floor"]
            why = f"G8 成熟通道要求 营收CAGR≥0 且 净利CAGR≥{cfg['ni_cagr_mature_floor']:.0f}"
        else:
            bad = rev < cfg["min_growth"] or ni < cfg["min_growth"]
            why = f"G8 3年CAGR须≥{cfg['min_growth']:.0f}%（营收 {rev:.1f}% / 净利 {ni:.1f}%）"
        if bad:
            r.append(why)

    # G9 盈利质量
    ocf = need("ocf_to_ni_3y", "G9")
    if ocf is not None and not skip_financials:
        if ocf < cfg["ocf_ni_hard_fail"]:
            r.append(f"G9 OCF/NI {ocf:.2f} < {cfg['ocf_ni_hard_fail']}（收现质量差）")
        elif ocf < cfg["ocf_ni_floor"]:
            r.append(f"G9 OCF/NI {ocf:.2f} < {cfg['ocf_ni_floor']}")

    # G10 杠杆
    debt = need("debt_to_asset", "G10")
    if debt is not None and not skip_financials:
        cap = cfg["debt_cap_relaxed"] if f.get("contract_liability_heavy") else cfg["debt_cap"]
        if debt > cap:
            r.append(f"G10 资产负债率 {debt:.1f}% > {cap:.0f}%")

    # G12 估值纪律
    peg = metric(cand, "peg")
    pe = metric(cand, "pe_ttm")
    dy = metric(cand, "dividend_yield")
    if peg is not None:
        if ni is not None and ni < 0:
            r.append("G12 净利3年CAGR为负不得计算PEG，须走成熟通道")
        elif peg > cfg["peg_cap"]:
            r.append(f"G12 PEG {peg:.2f} > {cfg['peg_cap']}"
                     f"（{cand.get('metrics', {}).get('peg_basis') or '口径未说明'}）")
        elif not cand.get("metrics", {}).get("peg_basis"):
            r.append("G12 缺少 peg_basis（须标注“一致预期”或“历史口径”）")
    else:
        ok_mature = (pe is not None and pe <= cfg["pe_mature_cap"]
                     and dy is not None and dy >= cfg["mature_div_floor"]
                     and ocf is not None and ocf >= cfg["mature_ocf_floor"])
        if skip_financials:
            pass  # 港股财务未验证，估值门槛待补数据后复核
        elif ok_mature:
            pass  # 成熟通道放行
        else:
            detail = []
            if pe is None or pe > cfg["pe_mature_cap"]:
                detail.append(f"PE(TTM)={pe if pe is not None else 'N/A'}>上限{cfg['pe_mature_cap']:.0f}")
            if dy is None or dy < cfg["mature_div_floor"]:
                detail.append(f"股息率={dy if dy is not None else 'N/A'}<{cfg['mature_div_floor']}%")
            if ocf is None or ocf < cfg["mature_ocf_floor"]:
                detail.append(f"OCF/NI={ocf if ocf is not None else 'N/A'}<{cfg['mature_ocf_floor']}")
            r.append("G12 无PEG且未通过成熟通道：" + "；".join(detail))

    reasons = miss + r
    notes = []
    if skip_financials:
        notes.append("港股财务未经数据源验证：G6~G10 暂跳过，需补年报数据后复核；"
                     f"港股权重上限降至 {cfg['hk_cap_unverified_pct']:.0f}%")
    return (len(reasons) == 0), reasons, notes



# --- scoring --------------------------------------------------------------

def score_candidate(cand, cfg):
    """四支柱加权 + 调整项 -> {total, tier, base, adjustments, missing_pillars}."""
    base = 0.0
    missing = []
    for pillar, weight in SCORE_WEIGHTS.items():
        val = score_of(cand, pillar)
        if val is None:
            missing.append(pillar)
            val = 0.0
        base += weight * val

    adj = []

    def apply(label, cond, key):
        if cond:
            adj.append({"label": label, "delta": cfg[key]["delta"]})

    overseas = metric(cand, "overseas_rev_pct")
    apply("海外收入占比≥20%", overseas is not None and overseas >= cfg["mod_overseas_pct"]["min"],
          "mod_overseas_pct")

    dy = metric(cand, "dividend_yield")
    apply("股息率≥3%且连续分红", dy is not None and dy >= cfg["mod_dividend"]["min"]
          and bool(cand.get("metrics", {}).get("dividend_3y_continuous")), "mod_dividend")

    peg = metric(cand, "peg")
    apply("PEG≤0.8", peg is not None and peg > 0 and peg <= cfg["mod_peg_cheap"]["max"],
          "mod_peg_cheap")

    ocf = metric(cand, "ocf_to_ni_3y")
    apply("OCF/NI≥1.2", ocf is not None and ocf >= cfg["mod_ocf_strong"]["min"], "mod_ocf_strong")

    debt = metric(cand, "debt_to_asset")
    apply("资产负债率≥50%", debt is not None and debt >= cfg["mod_leverage_high"]["min"],
          "mod_leverage_high")

    ni = metric(cand, "ni_cagr_3y")
    apply("净利3年CAGR<0", ni is not None and ni < 0, "mod_ni_negative")

    adv = metric(cand, "adv20")
    adv_floor = cfg["adv20_floor"].get(cand.get("market"), 0)
    apply("流动性贴近下限", adv is not None and adv_floor
          and adv < adv_floor * cfg["mod_thin_liquidity"]["multiple"], "mod_thin_liquidity")

    apply("港股财务未验证", hk_unverified(cand), "mod_hk_unverified")

    total = base + sum(a["delta"] for a in adj)
    total = max(0.0, min(100.0, round(total, 1)))
    tier = "淘汰"
    for threshold, label in cfg["tier_thresholds"]:
        if total >= threshold:
            tier = label
            break
    return {"base": round(base, 1), "adjustments": adj, "total": total,
            "tier": tier, "missing_pillars": missing}


def build_portfolio(pool, cfg, top):
    """pool: 已通过门槛且带 score 的结果列表。返回组合与校验报告。"""
    ranked = sorted([p for p in pool if p["tier"] != "淘汰"],
                    key=lambda x: (-x["score"]["total"], x["code"]))

    hk_cap = cfg["hk_cap_pct"]
    if any(hk_unverified(p["candidate"]) for p in ranked):
        hk_cap = min(hk_cap, cfg["hk_cap_unverified_pct"])

    # 数量配额只是“先分散挑选”的手段；真正的约束是后面的权重上限。
    # 配额不足时回填，宁可多给标的，也不要让权重集中。
    dim_quota = max(1, math.floor(cfg["dim_cap_pct"] / 100.0 * top))
    hk_quota = max(1, math.floor(hk_cap / 100.0 * top))
    sector_quota = max(1, math.floor(cfg["sector_cap_pct"] / 100.0 * top))
    used_dim, used_sector, used_hk = {}, {}, 0

    def bump(cand):
        nonlocal used_hk
        d, sec = cand.get("dimension"), cand.get("sector")
        if d:
            used_dim[d] = used_dim.get(d, 0) + 1
        if sec:
            used_sector[sec] = used_sector.get(sec, 0) + 1
        if cand.get("market") == "港股":
            used_hk += 1

    def quota_reason(cand):
        d, sec = cand.get("dimension"), cand.get("sector")
        if d and used_dim.get(d, 0) >= dim_quota:
            return f"维度配额已满（{d} 上限 {dim_quota} 只）"
        if sec and used_sector.get(sec, 0) >= sector_quota:
            return f"细分赛道配额已满（{sec} 上限 {sector_quota} 只）"
        if cand.get("market") == "港股" and used_hk >= hk_quota:
            return f"港股配额已满（上限 {hk_quota} 只 / {hk_cap:.0f}%）"
        return None

    selected, dropped, blocked = [], [], []
    for p in ranked:
        c = p["candidate"]
        if len(selected) >= top:
            dropped.append({"code": c["code"], "name": c.get("name"),
                            "reason": f"超出目标数量 {top}"})
            continue
        why = quota_reason(c)
        if why:
            blocked.append((p, why))
            continue
        selected.append(p)
        bump(c)

    # 回填：因配额被挡下的高分标的，在数量不足时放回（权重上限仍会约束其占比）
    for p, why in blocked:
        c = p["candidate"]
        if len(selected) < top:
            selected.append(p)
            bump(c)
            dropped.append({"code": c["code"], "name": c.get("name"),
                            "reason": f"配额放宽后回填（原限制：{why}）"})
        else:
            dropped.append({"code": c["code"], "name": c.get("name"), "reason": why})

    warnings = []
    if not selected:
        return {"selected": [], "checks": {}, "warnings": ["无合格标的，不得降低门槛凑数"],
                "dropped": dropped}
    if len(selected) < top:
        warnings.append(f"合格标的仅 {len(selected)} 只，少于目标 {top} 只——按纪律不凑数")

    # 配权：观察仓半权 → 归一化 → 单票上限 → 维度/赛道/港股权重上限。
    # 各上限冲突时留出缺口并告警，绝不靠再归一化把违规抹平。
    raw = {p["code"]: (0.5 if p["tier"] == "观察" else 1.0) for p in selected}
    s = sum(raw.values())
    weights = {k: v / s * 100.0 for k, v in raw.items()}
    cap = cfg["single_cap_pct"]
    _apply_cap(weights, cap)

    dims = {p["candidate"].get("dimension") for p in selected if p["candidate"].get("dimension")}
    sectors = {p["candidate"].get("sector") for p in selected if p["candidate"].get("sector")}
    groups = [(cfg["dim_cap_pct"], {p["code"] for p in selected
                                    if p["candidate"].get("dimension") == d}) for d in dims]
    groups += [(cfg["sector_cap_pct"], {p["code"] for p in selected
                                        if p["candidate"].get("sector") == sec}) for sec in sectors]
    groups.append((hk_cap, {p["code"] for p in selected
                            if p["candidate"].get("market") == "港股"}))
    for _ in range(3):
        for group_cap, members in groups:
            if members:
                _apply_group_cap(weights, members, group_cap, cap)

    unallocated = 100.0 - sum(weights.values())
    if unallocated > 0.5:
        warnings.append(f"集中度上限下容量不足：{len(selected)} 只标的最多容纳 "
                        f"{sum(weights.values()):.1f}%，未分配 {unallocated:.1f}pp。"
                        f"应增加合格标的，或在用户同意下放宽上限")
    weights = {c: round(v, 1) for c, v in weights.items()}

    by_code = {p["code"]: p for p in selected}
    rows = [{"code": c, "name": by_code[c]["candidate"].get("name"),
             "market": by_code[c]["candidate"].get("market"),
             "dimension": by_code[c]["candidate"].get("dimension"),
             "sector": by_code[c]["candidate"].get("sector"),
             "tier": by_code[c]["tier"], "score": by_code[c]["score"]["total"],
             "weight_pct": w, "notes": by_code[c].get("notes") or [],
             "source": by_code[c]["candidate"].get("source")}
            for c, w in sorted(weights.items(), key=lambda kv: -kv[1])]

    dim_pct, sector_pct = {}, {}
    for row in rows:
        if row["dimension"]:
            dim_pct[row["dimension"]] = round(dim_pct.get(row["dimension"], 0) + row["weight_pct"], 1)
        if row["sector"]:
            sector_pct[row["sector"]] = round(sector_pct.get(row["sector"], 0) + row["weight_pct"], 1)
    hk_pct = round(sum(r["weight_pct"] for r in rows if r["market"] == "港股"), 1)

    checks = {
        "weight_sum": round(sum(r["weight_pct"] for r in rows), 1),
        "max_single_pct": round(max(r["weight_pct"] for r in rows), 1),
        "single_cap_pct": cap,
        "dimension_pct": dim_pct,
        "dim_cap_pct": cfg["dim_cap_pct"],
        "sector_pct": sector_pct,
        "sector_cap_pct": cfg["sector_cap_pct"],
        "hk_pct": hk_pct,
        "hk_cap_pct": hk_cap,
        "count": len(rows),
    }
    for dim, w in dim_pct.items():
        if w > cfg["dim_cap_pct"] + 0.05:
            warnings.append(f"维度“{dim}”权重 {w}% 超上限 {cfg['dim_cap_pct']:.0f}%，需增删标的再平衡")
    for sec, w in sector_pct.items():
        if w > cfg["sector_cap_pct"] + 0.05:
            warnings.append(f"细分赛道“{sec}”权重 {w}% 超上限 {cfg['sector_cap_pct']:.0f}%")
    if abs(checks["weight_sum"] - 100.0) > 0.5:
        warnings.append(f"权重合计 {checks['weight_sum']}% ≠ 100%，请检查单票上限与标的数量")

    return {"selected": rows, "checks": checks, "warnings": warnings, "dropped": dropped}


def _apply_cap(weights, cap):
    """单票上限水填：超限的削到 cap，削掉的权重按剩余容量比例补给未触顶的标的。

    就地修改 weights。若已无剩余容量，权重合计会小于 100，由调用方作为“未分配”告警。
    """
    for _ in range(50):
        over = {k: v for k, v in weights.items() if v > cap + 1e-9}
        if not over:
            return
        excess = sum(v - cap for v in over.values())
        for k in over:
            weights[k] = cap
        room = {k: cap - v for k, v in weights.items() if k not in over and v < cap - 1e-9}
        total_room = sum(room.values())
        if total_room <= 1e-9:
            return
        for k, rm in room.items():
            weights[k] += excess * rm / total_room


def _apply_group_cap(weights, members, group_cap, single_cap):
    """组内合计上限：把一组标的（同维度/同赛道/同为港股）合计压到 group_cap 以内。

    压缩出来的权重回补给组外标的，回补时仍受单票上限约束。就地修改 weights。
    """
    group_w = sum(weights[c] for c in members if c in weights)
    if group_w <= group_cap + 1e-9:
        return
    factor = group_cap / group_w
    for c in members:
        if c in weights:
            weights[c] *= factor
    released = group_w - group_cap
    room = {c: single_cap - w for c, w in weights.items()
            if c not in members and w < single_cap - 1e-9}
    total_room = sum(room.values())
    if total_room <= 1e-9:
        return
    for c, rm in room.items():
        weights[c] += released * rm / total_room


# --- cli ------------------------------------------------------------------

def _slim(entry, with_score):
    out = {"code": entry["code"], "name": entry["name"], "market": entry["market"],
           "dimension": entry["dimension"], "sector": entry["candidate"].get("sector")}
    if entry.get("notes"):
        out["notes"] = entry["notes"]
    if with_score and entry.get("score"):
        out["score"] = entry["score"]["total"]
        out["tier"] = entry["score"]["tier"]
        out["score_detail"] = {"base": entry["score"]["base"],
                               "adjustments": entry["score"]["adjustments"],
                               "missing_pillars": entry["score"]["missing_pillars"]}
    return out


def _md_portfolio(result):
    if not result["selected"]:
        lines = ["**无合格标的**（不得降低门槛凑数）"]
        for w in result["warnings"]:
            lines.append(f"- ⚠ {w}")
        if result["rejected"]:
            lines += ["", "| 代码 | 名称 | 环节 | 原因 |", "|---|---|---|---|"]
            for rej in result["rejected"]:
                lines.append(f"| {rej['code']} | {rej['name']} | 门槛淘汰 | {'；'.join(rej['reasons'])} |")
        return "\n".join(lines)
    lines = ["| 代码 | 名称 | 市场 | 维度 | 建议权重 | 评分 | 分层 | 细分赛道 |",
             "|---|---|---|---|---|---|---|---|"]
    for row in result["selected"]:
        lines.append(f"| {row['code']} | {row['name']} | {row['market']} | {row['dimension']} "
                     f"| {row['weight_pct']}% | {row['score']} | {row['tier']} | {row.get('sector') or '-'} |")
    c = result["checks"]
    dims = " / ".join(f"{k} {v}%" for k, v in c["dimension_pct"].items())
    lines += ["", f"**组合校验**：标的 {c['count']} 只｜权重合计 {c['weight_sum']}%"
                  f"｜单票最大 {c['max_single_pct']}%（上限 {c['single_cap_pct']:.0f}%）"
                  f"｜{dims}（单维上限 {c['dim_cap_pct']:.0f}%）"
                  f"｜港股合计 {c['hk_pct']}%（上限 {c['hk_cap_pct']:.0f}%）"]
    if c["sector_pct"]:
        sec = " / ".join(f"{k} {v}%" for k, v in c["sector_pct"].items())
        lines.append(f"**细分赛道**（上限 {c['sector_cap_pct']:.0f}%）：{sec}")
    for w in result["warnings"]:
        lines.append(f"- ⚠ {w}")
    notes = [(row["code"], row["name"], n) for row in result["selected"] for n in row.get("notes", [])]
    for code, name, note in notes:
        lines.append(f"- ⚠ {code} {name}：{note}")
    if result["rejected"] or result["dropped_by_quota"]:
        lines += ["", "| 代码 | 名称 | 环节 | 原因 |", "|---|---|---|---|"]
        for rej in result["rejected"]:
            lines.append(f"| {rej['code']} | {rej['name']} | 门槛淘汰 | {'；'.join(rej['reasons'])} |")
        for drop in result["dropped_by_quota"]:
            stage = "数量限制" if drop["reason"].startswith("超出目标数量") else "配额限制"
            lines.append(f"| {drop['code']} | {drop['name']} | {stage} | {drop['reason']} |")
    return "\n".join(lines)


def run(args):
    data = load_json(args.input)
    cands = data.get("candidates") or []
    if not isinstance(cands, list) or not cands:
        print(json.dumps({"error": "candidates 为空或格式错误"}, ensure_ascii=False))
        return 2
    for idx, c in enumerate(cands):
        if not isinstance(c, dict) or not c.get("code"):
            raise SystemExit(f"candidates[{idx}] 缺少 code 或不是对象")
    top_in = args.top if args.top is not None else data.get("top", 10)
    if not isinstance(top_in, int) or top_in <= 0:
        raise SystemExit(f"--top 必须是正整数，收到 {top_in!r}")

    risk = args.risk or data.get("risk") or "balanced"
    cfg, user_cfg = load_config(args.config)
    cfg = profile(cfg, user_cfg, risk)
    top = top_in
    as_of = data.get("as_of") or {}

    passed, rejected = [], []
    for c in cands:
        ok, reasons, notes = gate_candidate(c, cfg)
        entry = {"candidate": c, "code": c.get("code"), "name": c.get("name"),
                 "market": c.get("market"), "dimension": c.get("dimension"),
                 "reasons": reasons, "notes": notes}
        if ok:
            if args.command in ("score", "portfolio"):
                entry["score"] = score_candidate(c, cfg)
                entry["tier"] = entry["score"]["tier"]
            passed.append(entry)
        else:
            rejected.append({"code": c.get("code"), "name": c.get("name"),
                             "market": c.get("market"), "stage": "门槛淘汰",
                             "reasons": reasons})

    counts = {"input": len(cands), "passed_gate": len(passed), "rejected_gate": len(rejected)}
    echo = {"as_of": as_of, "risk": risk, "limits": limits(cfg), "counts": counts}

    if args.command == "gate":
        result = dict(echo, passed=[_slim(e, False) for e in passed], rejected=rejected)
    elif args.command == "score":
        ranked = sorted(passed, key=lambda e: -e["score"]["total"])
        counts["below_60"] = sum(1 for e in ranked if e["score"]["tier"] == "淘汰")
        result = dict(echo, ranked=[_slim(e, True) for e in ranked], rejected=rejected)
    else:
        pool = build_portfolio(passed, cfg, top)
        counts["selected"] = len(pool["selected"])
        result = dict(echo, top=top, selected=pool["selected"], checks=pool["checks"],
                      warnings=pool["warnings"], dropped_by_quota=pool["dropped"],
                      rejected=rejected)

    if args.format == "md" and args.command == "portfolio":
        print(_md_portfolio(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["gate", "score", "portfolio"])
    parser.add_argument("--input", required=True)
    parser.add_argument("--config")
    parser.add_argument("--top", type=int)
    parser.add_argument("--risk")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args()
    sys.exit(run(args))


if __name__ == "__main__":
    main()
