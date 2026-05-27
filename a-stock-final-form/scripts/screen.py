#!/usr/bin/env python3
"""
A股最终投资形态筛选器 v3 (并发版)
使用多线程并发获取东方财富财务数据，大幅提升速度

四要素:
1. 资产垫足够大 → PB < 0.8
2. 商业模式干净 → 行业简单、竞争不激烈
3. 现金流回收 → 股息率 > 4%, PE < 12
4. 资产逐步兑现 → 央国企、事件驱动

筛选标准:
- PB < 0.8
- 股息率 > 4% (估算)
- PE < 12
- 总市值 > 50亿
"""

import os
import sys

# 清除代理
for k in list(os.environ.keys()):
    if 'proxy' in k.lower():
        del os.environ[k]

import requests
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime


# ============================================================
# 数据获取
# ============================================================

def get_price_from_sina(codes):
    """从新浪获取实时价格 (批量)"""
    if not codes:
        return {}

    url = f"https://hq.sinajs.cn/list={','.join(codes)}"
    headers = {
        "Referer": "https://finance.sina.com.cn",
        "User-Agent": "Mozilla/5.0"
    }

    prices = {}
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        resp.encoding = 'gbk'
        text = resp.text

        for code in codes:
            pattern = f'hq_str_{code}="([^"]*)"'
            match = re.search(pattern, text)
            if match:
                fields = match.group(1).split(',')
                if len(fields) > 3:
                    try:
                        prices[code] = {
                            'name': fields[0],
                            'price': float(fields[3]),
                            'prev_close': float(fields[2]),
                            'volume': int(fields[8]) if fields[8] else 0,
                        }
                    except:
                        pass
    except Exception as e:
        print(f"  [价格获取失败] {e}")

    return prices


def get_financial_from_em(code):
    """从东方财富获取单个股票财务数据"""
    market = 'SH' if code.startswith('sh') else 'SZ'
    sc = code.replace('sh', '').replace('sz', '')

    url = f"https://emweb.securities.eastmoney.com/PC_HSF10/NewFinanceAnalysis/ZYZBAjaxNew?type=0&code={market}{sc}"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://emweb.securities.eastmoney.com/"
    }

    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data and 'data' in data and data['data']:
                items = data['data']
                if isinstance(items, list) and len(items) > 0:
                    latest = items[0]
                    return {
                        'code': code,
                        'BPS': latest.get('BPS'),
                        'EPS': latest.get('EPSJB'),
                        'ROE': latest.get('ROEJQ'),
                        'REPORT_DATE': latest.get('REPORT_DATE'),
                    }
    except:
        pass
    return {'code': code, 'BPS': None, 'EPS': None, 'ROE': None, 'REPORT_DATE': None}


def get_financial_batch_concurrent(codes, max_workers=10):
    """并发获取财务数据"""
    results = {}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(get_financial_from_em, code): code for code in codes}

        for future in as_completed(futures):
            code = futures[future]
            try:
                result = future.result()
                results[code] = result
            except Exception as e:
                print(f"  [财务数据获取失败] {code}: {e}")
                results[code] = {'code': code, 'BPS': None, 'EPS': None, 'ROE': None}

    return results


# ============================================================
# 核心筛选逻辑
# ============================================================

def filter_and_rank(prices, financials, min_mv=50):
    """
    四要素筛选 + 排序

    四要素:
    1. 资产垫足够大 → PB < 0.8 (硬性)
    2. 股息率 > 4% (硬性)
    3. PE < 12 (硬性)
    4. 央国企 + 商业模式干净 (人工判断项，脚本标注)
    """

    results = []

    for code in prices:
        if code not in financials:
            continue

        fin = financials[code]
        price_info = prices[code]
        price = price_info['price']
        name = price_info['name']

        bps = fin.get('BPS')
        eps = fin.get('EPS')

        if not bps or not eps or bps <= 0 or eps <= 0 or price <= 0:
            continue

        pb = price / bps
        pe = price / eps

        # 股息率估算: 假设分红率40%
        dividend_yield = (eps * 0.4 / price * 100) if price > 0 else 0

        # 涨跌幅
        prev_close = price_info.get('prev_close', price)
        change_pct = ((price - prev_close) / prev_close * 100) if prev_close > 0 else 0

        # 估算市值 (亿元，假设总股本100亿)
        total_mv = price * 100  # 简化估算

        results.append({
            'code': code,
            'name': name,
            'price': price,
            'change_pct': change_pct,
            'pe': pe,
            'pb': pb,
            'dividend_yield': dividend_yield,
            'bps': bps,
            'eps': eps,
            'roe': fin.get('ROE'),
            'report_date': fin.get('REPORT_DATE'),
            'total_mv': total_mv,
        })

    # 四要素硬性筛选
    filtered = [r for r in results if r['pb'] < 0.8 and r['dividend_yield'] > 4 and r['pe'] < 12 and r['total_mv'] > min_mv]

    # 排序: 先按四要素符合度，再按股息率降序
    def score(r):
        # 符合全部硬性条件的给100分基础分
        base = 100
        # PB越低越好 (0.5以下额外加分)
        if r['pb'] < 0.5:
            base += 20
        elif r['pb'] < 0.65:
            base += 10
        # 股息率越高越好
        base += r['dividend_yield']
        # PE越低越好
        if r['pe'] < 8:
            base += 5
        return base

    for r in filtered:
        r['score'] = score(r)

    filtered.sort(key=lambda x: -x['score'])

    return results, filtered


# ============================================================
# 输出格式化
# ============================================================

def print_results(all_results, filtered_results):
    """打印结果表格"""

    if not all_results:
        print("\n未能获取到任何数据，请检查网络连接")
        return

    print(f"\n共获取 {len(all_results)} 只股票数据")
    print(f"四要素筛选通过: {len(filtered_results)} 只\n")

    # 全部数据按PB排序
    all_results.sort(key=lambda x: x['pb'])

    # 打印完整列表
    print("=" * 120)
    print(f"{'代码':<10} {'名称':<8} {'现价':>8} {'涨跌幅':>8} {'PE':>6} {'PB':>5} {'股息率':>7} {'ROE':>6} {'综合分':>6}")
    print("-" * 120)

    for r in all_results:
        score_str = f"{r['score']:.0f}" if 'score' in r else "N/A"
        roe_str = f"{r['roe']:.1f}%" if r.get('roe') else "N/A"
        print(f"{r['code']:<10} {r['name']:<8} {r['price']:>8.2f} {r['change_pct']:>+7.2f}% {r['pe']:>6.1f} {r['pb']:>5.2f} {r['dividend_yield']:>6.1f}% {roe_str:>8} {score_str:>6}")

    print("=" * 120)

    # 打印筛选结果
    if filtered_results:
        print(f"\n{'='*60}")
        print(f"  最终投资形态四要素筛选结果 ({len(filtered_results)} 只)")
        print(f"{'='*60}")
        print(f"{'代码':<10} {'名称':<8} {'现价':>8} {'PE':>6} {'PB':>5} {'股息率':>7} {'综合分':>6}")
        print("-" * 60)

        for r in filtered_results:
            print(f"{r['code']:<10} {r['name']:<8} {r['price']:>8.2f} {r['pe']:>6.1f} {r['pb']:>5.2f} {r['dividend_yield']:>6.1f}% {r['score']:.0f}")

        print("-" * 60)
        print("\n推荐逻辑说明:")
        print("  综合分 = 100(基础) + PB加分 + 股息率 + PE加分")
        print("  PB<0.5 加20分，PB<0.65 加10分")
        print("  PE<8 加5分")
        print("\n注意事项:")
        print("  1. 股息率为估算值(假设分红率40%)，实际可能有偏差")
        print("  2. 银行股需警惕'陷阱型高股息'——利润下滑时股息会被削减")
        print("  3. 四要素框架仅供参考，投资决策需自行判断")
        print("  4. 数据来源: 新浪实时行情 + 东方财富F10财务数据")

    # 保存CSV
    import csv
    csv_path = '/Users/qinghemaiyue/.openclaw/workspace/a_stock_screening_result.csv'
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['code', 'name', 'price', 'change_pct', 'pe', 'pb', 'dividend_yield', 'bps', 'eps', 'roe', 'report_date', 'total_mv', 'score'])
        writer.writeheader()
        for r in all_results:
            if 'score' in r:
                writer.writerow(r)

    print(f"\n结果已保存到: {csv_path}")


# ============================================================
# 主程序
# ============================================================

def main():
    # 默认股票池 (可根据需要扩展)
    default_pool = [
        # 银行
        "sh601166", "sh601398", "sh601288", "sh601328", "sh600000", "sh600015",
        "sh600016", "sh600036", "sh601818", "sh600919",
        # 电力/能源
        "sh600900", "sh600028", "sh601088", "sh600011", "sh600795",
        # 交通/基建
        "sh601006", "sh600377", "sh600350", "sh601186", "sh601800",
        # 建筑
        "sh601668", "sh601390",
        # 煤炭
        "sh600188", "sh600971",
        # 消费品
        "sh600519", "sh600887",
        # 保险
        "sh601318", "sh601628",
    ]

    # 去重
    codes = list(dict.fromkeys(default_pool))

    print(f"[{datetime.now().strftime('%H:%M:%S')}] 开始A股四要素筛选...")
    print(f"目标股票数: {len(codes)}\n")

    # Step 1: 获取实时价格
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Step 1/2: 获取实时行情...")
    prices = get_price_from_sina(codes)
    print(f"  成功获取: {len(prices)} 只")

    if not prices:
        print("获取价格失败，退出")
        return

    # Step 2: 并发获取财务数据
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Step 2/2: 获取财务数据 (并发10线程)...")
    financials = get_financial_batch_concurrent(list(prices.keys()), max_workers=10)
    print(f"  成功获取: {len([v for v in financials.values() if v.get('BPS')])} 只")

    # Step 3: 筛选 + 排序
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 进行四要素筛选...")
    all_results, filtered = filter_and_rank(prices, financials)

    # Step 4: 输出结果
    print_results(all_results, filtered)


if __name__ == "__main__":
    main()
