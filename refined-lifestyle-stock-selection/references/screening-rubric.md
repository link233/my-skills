# 筛选门槛、评分卡与 screen.py 契约

> S4 / S6 / S7 的数值标准都在这里。改数字请改本文件与 `--config`，不要在正文里散写。

## 1. 硬性门槛（G1~G12）

全部为**通过/淘汰**判定，任一不过即进入落选说明表。默认值可被 `--config` 覆盖，但覆盖必须在输出中声明。

| 编号 | 门槛 | 默认标准（均衡） | 数据来源 | 备注 |
|---|---|---|---|---|
| G1 | 市场 | `A股` 或 `港股` | 用户输入 / `equity.py search` | 美股、ADR 直接淘汰 |
| G2 | 代码规范 | A股 6 位数字；港股 5 位补零 | `equity.py quote` | 代码取不到行情即淘汰 |
| G3 | 上市地状态 | 非 ST/*ST、非停牌、非退市整理、上市满 12 个月、审计意见为标准无保留 | 行情 + 年报 + `web-search` | 立案调查中同样淘汰 |
| G4 | 规模 | A股总市值 ≥ 50 亿元；港股 ≥ 30 亿港元 | `equity.py quote` | 北交所默认不入（G11） |
| G5 | 流动性 | 近 20 日日均成交额：A股 ≥ 5000 万元；港股 ≥ 2000 万港元 | `equity.py history --days 30` | 用 20 日均值，不用单日 |
| G6 | 毛利率（定价权） | 品牌型 ≥ 40%；渠道/零售型 ≥ 25%；服务型 ≥ 35% | A股 `research.py fundamentals`；港股年报 | 按 `business` 字段选门槛 |
| G7 | 资本回报 | ROE 近 3 年均值 ≥ 12% | 同上 | 成熟龙头豁免：股息率 ≥3% 且 OCF/NI ≥1 → 放宽至 ≥9% |
| G8 | 成长 | 营收 3 年 CAGR ≥ 10% 且净利 3 年 CAGR ≥ 10% | 同上 | 成熟龙头豁免：营收 CAGR ≥ 0%、净利 CAGR ≥ -5%、股息率 ≥3%、OCF/NI ≥1 |
| G9 | 盈利质量 | 近 3 年经营性现金流净额 / 净利润 ≥ 0.8 | `research.py fundamentals` | 低于 0.5 视为收现质量差，直接淘汰 |
| G10 | 杠杆 | 资产负债率 ≤ 60%；`flags.contract_liability_heavy: true`（负债以合同负债/预收为主）时放宽至 70%，须在输出注明 | `research.py fundamentals` | 高杠杆消费公司抗风险弱 |
| G11 | 交易所限制 | 北交所（`8xxxxx`）默认淘汰 | 代码判定 | `--config` 中 `allow_bse: true` 可放开 |
| G12 | 估值纪律 | PEG ≤ 1.2（进取 ≤1.5、保守 ≤1.0）；PEG 不可得时走“成熟通道”：PE(TTM) ≤ 25 且股息率 ≥3% 且 OCF/NI ≥1 | PE 来自行情；增速来自财报或一致预期 | 净利增速为负 → 不算 PEG，必须走成熟通道，否则淘汰 |

**缺失即淘汰**：任一门槛所需字段为 `null`/缺失 → 该标的判 `数据缺失` 淘汰，并在落选说明中写明缺哪个字段。港股财务允许保留为 `N/A`（见 SKILL 第 7 节降级），此时须在风险列标注“财务未经数据源验证”，且港股合计权重上限降至 30%。

## 2. 指标口径与数据来源

| 指标 | 计算口径 | A股来源 | 港股来源 |
|---|---|---|---|
| 毛利率 | 最近完整会计年度 (营收 − 营业成本) / 营收 | `research.py fundamentals SHxxxxxx` | 年报利润表（`web-search`） |
| ROE 近3年均值 | 3 个完整年度归母净利 / 平均归母权益，取算术平均 | 同上 | 年报主要财务指标 |
| 营收 / 净利 3年CAGR | (本期 / 3年前)^(1/3) − 1；净利为负时不计算 CAGR | 同上 | 同上 |
| OCF/NI | 近 3 年经营现金流净额合计 / 近 3 年归母净利合计 | 现金流量表 | 同上 |
| PE(TTM) | 行情接口给出的滚动市盈率，注明交易日 | `equity.py quote` | `equity.py quote` |
| PEG 优先口径 | PE(TTM) / 未来 12 个月一致预期净利增速(%) | `web-search`（券商一致预期，注明来源与日期） | 同左 |
| PEG 退化口径 | PE(TTM) / 近 3 年净利 CAGR(%) → **标注为“历史口径 PEG”** | 计算得出 | 计算得出 |
| 股息率 | 近 12 个月每股现金分红合计 / 现价；用 `dividend` 交叉验证 | `research.py dividend` + `quote` | 年报分红公告 + `quote` |
| 海外收入占比 | 境外收入 / 总营收（最近年报分部数据） | 年报分部附注（`web-search`） | 同左 |
| 总市值、日均成交额 | 行情接口字段；成交额取近 20 日均值 | `equity.py quote` / `history` | 同左 |
| 近5年价格分位 | 现价在 `history --days 1250` 收盘价序列中的百分位 | `equity.py history` + `ta-engine` 或手算 | 同左 |
| 复购代理指标 | 会员数/会员销售占比、合同负债、同店增速、存货与应收周转天数（择一或多，必须注明用的哪个） | 年报经营数据（`web-search`） | 同左 |

**币种纪律**：A股全部用人民币，港股全部用港元；两者不得直接相加或比较绝对值。跨市场比较只用比率型指标（毛利率、ROE、增速、PEG）。G4/G5 的门槛按各自币种执行。

**“价格分位”不得写成“估值分位”**：本流程没有历史 EPS 序列，算不出 PE 分位。输出中固定表述为“近 5 年价格分位”。

## 3. 评分卡（四支柱）与调整项

通过 G1~G12 后打分，四项均为 0~100，加权求总分：

| 支柱 | 权重 | 打分要点 | 90+ | 70~89 | 50~69 | <50 |
|---|---|---|---|---|---|---|
| 主题纯度 `theme_purity` | 30% | C端直接感知度、C端收入占比、是否终端品牌/平台 | 主营即品牌，C端占比>90% | C端占比 60%~90% | 消费业务占比 30%~60% | 蹭概念、To B 为主 |
| 壁垒 `moat` | 25% | 品牌定价权、IP/配方/专利、稀缺渠道、规模效应、转换成本 | 强定价权+提价不掉量 | 明确优势但可被追赶 | 优势模糊、依赖单一渠道/爆品 | 无差异化 |
| 成长质量 `growth_quality` | 25% | 增速可持续性、复购/频次、海外扩张、同店与新开门店质量、现金流匹配度 | 高频复购+海外已验证 | 增速稳但依赖单市场 | 增速靠促销/并表 | 增收不增利 |
| 估值纪律 `valuation_discipline` | 20% | PEG、价格分位、股息与回购、市场预期拥挤度 | PEG≤0.8 且分位≤40% | PEG 0.8~1.2 | PEG 1.2~1.5 | PEG>1.5 或纯故事驱动 |

**自动调整项**（由脚本执行，可累加，总分截断在 0~100）：

| 条件 | 调整 |
|---|---|
| 海外收入占比 ≥ 20% | +3 |
| 股息率 ≥ 3% 且近 3 年连续分红 | +2 |
| PEG ≤ 0.8 | +3 |
| OCF/NI ≥ 1.2 | +2 |
| 资产负债率 ≥ 50% | −3 |
| 净利 3年CAGR < 0 | −8 |
| 日均成交额不足门槛的 2 倍（贴近流动性下限） | −2 |
| 港股且财务为 `N/A`（未经数据源验证） | −5 |

**分层**：总分 ≥ 80 优选；70~79 标配；60~69 观察（可入组合但权重减半）；< 60 淘汰。

## 4. 风险偏好映射

| 风险偏好 | PEG 上限 | 单票权重上限 | 港股合计上限 | 成长门槛（营收/净利CAGR） | 成熟通道股息率门槛 | 组合数量建议 |
|---|---|---|---|---|---|---|
| 保守 | ≤ 1.0 | ≤ 10% | ≤ 30% | ≥ 8% | ≥ 4% | 10~15（更分散） |
| 均衡（默认） | ≤ 1.2 | ≤ 15% | ≤ 40% | ≥ 10% | ≥ 3% | 10 |
| 进取 | ≤ 1.5 | ≤ 20% | ≤ 40% | ≥ 15% | ≥ 2.5% | 6~8（更集中） |

维度配额（所有风险偏好通用）：人 / 货 / 场**任一维度权重 ≤ 40%**；单一细分赛道（如“美妆”“潮玩”）合计 ≤ 30%。



## 5. `scripts/screen.py` 契约

纯 stdlib，无三方依赖，不做任何网络请求——**它不取数，只做判定**，所有数字必须由 agent 先从数据源取好再喂进去。

```bash
python3 scripts/screen.py gate      --input candidates.json [--config rubric.json]
python3 scripts/screen.py score     --input candidates.json [--config rubric.json]
python3 scripts/screen.py portfolio --input candidates.json [--top 10] [--risk balanced] \
                                    [--config rubric.json] [--format json|md]
```

- `gate`：跑 G1~G12，输出 `passed` 与 `rejected`（含每条淘汰原因、以及港股未验证类 `notes`）。
- `score`：对通过门槛的标的计算四支柱加权分 + 调整项，给出分层（优选/标配/观察/淘汰）并排序，附 `score_detail`（base、每项调整、缺失支柱）。
- `portfolio`：在 `score` 之上选股配权，输出权重、`checks`、`warnings`、`dropped_by_quota`、`rejected`。`--format md` 直接输出可粘贴进表 1 的 Markdown（含组合校验行与落选表）。
- CLI 参数优先于 JSON 内的 `top` / `risk`；`--top` 必须为正整数，否则报错退出。
- **阈值优先级**：`--config` 用户覆盖 > 风险偏好档（`--risk`）> `DEFAULT_CONFIG`。覆盖阈值必须在输出的方法说明里写明。
- 输入不合法（非 JSON、`candidates` 为空、元素缺 `code`）→ 直接报错退出，不猜测、不静默跳过。

`--config` 示例（放宽北交所与成交额、收紧赛道集中度）：

```json
{
  "allow_bse": true,
  "adv20_floor": {"A股": 20.0, "港股": 20.0},
  "sector_cap_pct": 25.0,
  "peg_cap": 1.0
}
```

### 输入 `candidates.json`

```json
{
  "as_of": {"quote": "2026-10-28", "financials": "2024年报"},
  "risk": "balanced",
  "top": 10,
  "candidates": [
    {
      "code": "603605",
      "name": "示例公司",
      "market": "A股",
      "dimension": "货",
      "business": "品牌",
      "sector": "化妆品",
      "flags": {
        "st": false, "suspended": false, "listed_years": 8.0,
        "audit_standard": true, "under_investigation": false
      },
      "metrics": {
        "gross_margin": 69.0, "roe_3y_avg": 21.0,
        "rev_cagr_3y": 26.0, "ni_cagr_3y": 28.0,
        "ocf_to_ni_3y": 1.05, "debt_to_asset": 30.0,
        "peg": 0.8, "peg_basis": "历史口径", "pe_ttm": 22.1,
        "dividend_yield": 1.4, "dividend_3y_continuous": true,
        "overseas_rev_pct": 5.0, "mkt_cap": 40000, "adv20": 300,
        "price_pctile_5y": 31.0, "hk_financials_unverified": false
      },
      "scores": {
        "theme_purity": 90, "moat": 80,
        "growth_quality": 75, "valuation_discipline": 70
      },
      "source": "cn-markets research.py fundamentals SH603605 + equity.py quote；行情截至2026-10-28"
    }
  ]
}
```

字段单位与取值：

| 字段 | 单位 / 取值 | 缺失后果 |
|---|---|---|
| `market` | `A股` / `港股` | G1 淘汰 |
| `dimension` | `人` / `货` / `场` | 组合配额无法计算，`portfolio` 淘汰 |
| `business` | `品牌` / `渠道` / `服务` | 缺省按 `品牌`（门槛最严） |
| `mkt_cap`、`adv20` | 百万（A股=人民币百万元，港股=百万港元） | G4/G5 淘汰 |
| 比率类（毛利率、ROE、CAGR、股息率、负债率、分位、海外占比） | 百分数数值，如 `69.0` 表示 69% | 对应门槛淘汰 |
| `ocf_to_ni_3y` | 倍数 | G9 淘汰 |
| `peg` | 倍数；不可得填 `null` 并走成熟通道 | G12 按成熟通道判定 |
| `peg_basis` | `一致预期` / `历史口径` / `null` | 缺失则输出口径标注为“未说明”，需修正 |
| `hk_financials_unverified` | `true` 表示港股财务未取得数据源验证 | 评分 −5，港股合计上限降至 30%，G6~G10 暂跳过并在 `notes` 中提示复核（由 `allow_unverified_hk` 控制，默认开） |
| `flags.st` / `suspended` / `under_investigation` / `audit_standard` | 布尔；`audit_standard: false` 表示非标审计意见 | 命中即 G3 淘汰 |
| `flags.listed_years` | 上市年数 | 缺失或 <1 → G3 淘汰 |
| `flags.contract_liability_heavy` | 负债以合同负债/预收为主 | 放宽 G10 至 70% |
| `source` | 该标的的取数命令与截至日，**必填** | 缺失不影响判定，但输出表 2 必须能逐项对应，缺来源的数据一律按 `N/A` 处理 |
| `scores.*` | 0~100 整数，由 agent 依据第 3 节打分 | 缺失按 0 计并在 `score_detail.missing_pillars` 中列出 |

### 输出（`portfolio --format json`，键名为实际字段）

```json
{
  "as_of": {"quote": "2026-10-28", "financials": "2024年报"},
  "risk": "balanced",
  "limits": {"peg_cap": 1.2, "single_cap_pct": 15.0, "min_growth": 10.0,
             "mature_div_floor": 3.0, "hk_cap_pct": 40.0, "dim_cap_pct": 40.0,
             "sector_cap_pct": 30.0, "roe_floor": 12.0, "ocf_ni_floor": 0.8,
             "debt_cap": 60.0, "pe_mature_cap": 25.0, "allow_bse": false},
  "counts": {"input": 11, "passed_gate": 5, "rejected_gate": 6, "selected": 5},
  "top": 10,
  "selected": [{"code": "603605", "name": "...", "market": "A股", "dimension": "货",
                "sector": "化妆品", "tier": "优选", "score": 82.5, "weight_pct": 11.5,
                "notes": [], "source": "cn-markets research.py fundamentals SH603605；行情截至2026-10-28"}],
  "checks": {"weight_sum": 100.0, "max_single_pct": 11.5, "single_cap_pct": 15.0,
             "dimension_pct": {"人": 30.0, "货": 38.0, "场": 32.0}, "dim_cap_pct": 40.0,
             "sector_pct": {"化妆品": 22.0}, "sector_cap_pct": 30.0,
             "hk_pct": 36.0, "hk_cap_pct": 40.0, "count": 10},
  "warnings": [],
  "dropped_by_quota": [{"code": "09002", "name": "...", "reason": "港股配额已满（上限 4 只 / 40%）"}],
  "rejected": [{"code": "002475", "name": "...", "market": "A股", "stage": "门槛淘汰",
                "reasons": ["G6 品牌型毛利率 18.0% < 40%", "G8 数据缺失:rev_cagr_3y"]}]
}
```

`limits` 是本次实际生效的阈值回显，**必须原样带进输出的“方法说明”**，否则复跑无法对齐。

### 配权算法（脚本已实现，勿手工重算）

1. 按分数排序选股，先按维度/赛道/港股**数量配额**挑，数量不足时**回填**高分标的（宁多给标的，不靠权重集中）。
2. `观察` 层半权，其余等权，归一化到 100%。
3. 水填法依次施加**单票上限**与**维度 / 细分赛道 / 港股合计**上限，砍出的权重按比例回补给未触顶标的。
4. 若上限之间冲突导致总量不足 100%，脚本**不会**再归一化抹平违规，而是保留缺口并输出 warning（如“5 只标的最多容纳 75.0%，未分配 25.0pp”）——此时正确动作是补标的或与用户确认放宽上限，**不是**改数。

## 6. 常见错误（禁止）

1. **凭记忆写财务数字**——尤其是港股（`cn-markets` 无港股财务），必须 `web-search` 到年报/公告并写来源。
2. **把价格分位写成估值分位**，或用“历史低位”这类无数据支撑的表述。
3. **净利负增长还算 PEG**，或用负 PEG 冒充“便宜”。
4. **凑数量**：不足目标数量时降低门槛或塞入 To B/代工标的。正确做法是少给 + 说明缺口。
5. **权重不自洽**：10 只票却写“单票不超过 20%”（等权就是 10%，该约束毫无约束力），或权重合计不等于 100%。
6. **A/H 各占一个席位**造成同一公司双倍暴露。
7. **风险列写空话**（“暂无明显风险”“注意市场波动”）。风险必须具体到该公司：单一爆品依赖、渠道库存、政策、汇率、竞争降价、大股东减持、商誉、限售解禁（可查 `research.py unlock`）。
8. **跳过 `screen.py` 手工心算得分与权重**，导致复跑结果不一致。
9. **输出目标价、买卖点或收益承诺**，或省略免责声明。
10. **A股与港股数字混币种比较**（如把人民币市值与港元市值直接排序）。

