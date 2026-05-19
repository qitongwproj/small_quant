# TQQQ / SPX 波段轮动策略说明书

## VIX + 趋势 + 宏观基本面驱动的进攻/防守策略

> 版本：v1.0  
> 策略类型：日线 / 周线级别波段轮动  
> 核心资产：TQQQ、SPX/标普500敞口、现金/短债  
> 目标：行情好时用 TQQQ 进攻，行情变差时切回 SPX 防守，极端环境下进入现金/短债防守。  
> 说明：本文不是投资建议，只是策略研究框架。

---

## 1. 策略核心思想

本策略不是预测明天涨跌，而是判断市场处于哪一种风险状态：

1. **强进攻状态**：趋势向上、VIX 较低、宏观环境不差，使用 TQQQ 提高进攻性；
2. **普通进攻状态**：市场仍处于牛市结构，但风险略有上升，使用小到中等比例 TQQQ；
3. **中性状态**：趋势尚未破坏，但波动率或宏观开始走弱，降低 TQQQ，SPX 为主；
4. **防守状态**：趋势破坏或 VIX 上升，清掉 TQQQ，转向 SPX / 现金；
5. **强防守状态**：大盘长期趋势破坏、VIX 高企、信用/宏观恶化，主要持有现金或短债。

TQQQ 是 3 倍做多 Nasdaq-100 的日内目标杠杆 ETF，ProShares 明确说明它追求的是 Nasdaq-100 单日表现的 3 倍；持有超过一天后，收益可能显著高于或低于单日目标的简单倍数，差异可能很大。

因此，本策略不把 TQQQ 当作长期买入持有资产，而只把它作为“风险窗口打开时的进攻工具”。

---

## 2. 交易资产定义

| 角色 | 回测资产 | 实盘可选资产 | 说明 |
|---|---|---|---|
| 进攻资产 | TQQQ | TQQQ | 3 倍做多 Nasdaq-100，波动大，必须有止损和退出规则 |
| 趋势观察资产 | QQQ | QQQ / Nasdaq-100 指数 | 用于判断科技成长股趋势 |
| 防守权益资产 | SPY | SPY / VOO / IVV / ES 期货 / SPX 期权 | SPX 本身是指数，不能直接买，回测建议用 SPY |
| 现金/短债资产 | BIL / SGOV / 现金 | BIL / SGOV / 货币基金 / 现金 | 用于强防守阶段 |
| 风险指标 | VIX | VIX | 用于判断市场恐慌和波动率环境 |

---

## 3. 数据源设计

### 3.1 免费数据源

| 数据 | 推荐来源 | 频率 | 用途 |
|---|---|---:|---|
| TQQQ 调整后收盘价 | Yahoo Finance / Stooq / Nasdaq | 日线 | 回测收益、止损、持仓表现 |
| QQQ 调整后收盘价 | Yahoo Finance / Stooq | 日线 | Nasdaq-100 趋势判断 |
| SPY 调整后收盘价 | Yahoo Finance / Stooq | 日线 | 标普防守资产收益 |
| SPX / S&P 500 | Yahoo Finance / Stooq / FRED | 日线 | 大盘长期趋势判断 |
| VIX | FRED `VIXCLS` / Cboe | 日线 | 波动率和风险环境判断 |
| 10Y 美债收益率 | FRED `DGS10` / H.15 | 日线 | 利率压力判断 |
| 信用利差 | FRED `BAMLH0A0HYM2` | 日线/周线 | 信用风险判断 |
| 金融压力指数 | FRED `STLFSI4` | 周线 | 系统性风险判断 |
| CPI / PCE / 失业率 / PMI | FRED / BLS / BEA / ISM | 月度 | 宏观评分 |

---

## 4. 策略运行频率

本策略不做高频交易。

### 4.1 日度检查

每天收盘后检查：

- SPY / SPX 是否在 200 日均线上方；
- QQQ 是否在 100 日均线上方；
- VIX 是否低于 20；
- VIX 是否低于自己的 20 日均线；
- TQQQ 是否触发止损或移动止盈；
- 当前组合是否需要切换状态。

### 4.2 周度调仓

建议每周五收盘后或每周一开盘时执行仓位调整。

这样可以减少过度交易，避免每天被噪音信号反复打断。

### 4.3 月度宏观更新

宏观评分每月更新一次，遇到以下事件时额外更新：

- CPI；
- PCE；
- 非农就业；
- 失业率；
- PMI；
- FOMC 会议；
- 重大金融风险事件。

---

# Part A：完整策略规则

---

## 5. 核心指标定义

### 5.1 趋势指标

```text
SPY_MA200 = SPY 200 日均线
SPY_MA50  = SPY 50 日均线
QQQ_MA100 = QQQ 100 日均线
QQQ_MA200 = QQQ 200 日均线
```

趋势判断：

```text
大盘长期趋势向上：
SPY > SPY_MA200

大盘中期趋势向上：
SPY > SPY_MA50 且 SPY_MA50 > SPY_MA200

纳指趋势向上：
QQQ > QQQ_MA100

纳指长期趋势健康：
QQQ > QQQ_MA200
```

---

### 5.2 VIX 指标

```text
VIX_LEVEL = 当前 VIX
VIX_MA20 = VIX 20 日均线
VIX_MA60 = VIX 60 日均线
```

VIX 状态：

| VIX 水平 | 风险状态 | 策略含义 |
|---:|---|---|
| VIX < 18 | 低波动 | 可进攻 |
| 18 ≤ VIX < 20 | 正常波动 | 可小心进攻 |
| 20 ≤ VIX < 25 | 风险上升 | 降低 TQQQ |
| 25 ≤ VIX < 30 | 高风险 | 清掉 TQQQ |
| VIX ≥ 30 | 极端风险 | 强防守 |

额外规则：

```text
如果 VIX > VIX_MA20：
    不允许新增 TQQQ 仓位

如果 VIX > 25：
    TQQQ 降至 0

如果 VIX > 30：
    进入强防守
```

---

### 5.3 利率压力指标

```text
DGS10 = 10 年期美债收益率
DGS10_MA20 = 10 年期美债收益率 20 日均线
DGS10_20D_CHANGE = 10 年期美债收益率过去 20 个交易日变化
```

利率压力判断：

```text
如果 DGS10_20D_CHANGE > 0.30：
    利率快速上行，成长股估值压力上升，TQQQ 仓位降低一档

如果 DGS10 > DGS10_MA20 且 DGS10_20D_CHANGE > 0.20：
    不允许强进攻状态
```

说明：这里的 `0.30` 指 30 个基点，即 0.30 个百分点。

---

### 5.4 信用压力指标

```text
HY_SPREAD = 高收益信用利差
HY_SPREAD_MA20 = 信用利差 20 日均线
HY_SPREAD_20D_CHANGE = 信用利差过去 20 个交易日变化
```

信用压力判断：

```text
如果 HY_SPREAD > HY_SPREAD_MA20 且 HY_SPREAD_20D_CHANGE > 0.30：
    信用风险上升，TQQQ 仓位降低一档

如果 HY_SPREAD_20D_CHANGE > 0.50：
    禁止持有 TQQQ
```

---

### 5.5 金融压力指标

```text
STLFSI4 = St. Louis Fed Financial Stress Index
```

金融压力判断：

```text
如果 STLFSI4 > 0：
    金融压力高于长期平均水平，禁止强进攻

如果 STLFSI4 > 0.5：
    进入防守状态

如果 STLFSI4 > 1.0：
    进入强防守状态
```

---

## 6. 宏观评分 Macro Score

宏观评分不需要每天变化，建议每月或每周更新一次。

### 6.1 宏观评分项目

| 模块 | 指标 | 好 | 中性 | 差 |
|---|---|---:|---:|---:|
| 通胀 | CPI / Core CPI / PCE | +1 | 0 | -1 |
| 利率 | 10Y 美债收益率趋势 | +1 | 0 | -1 |
| 就业 | 失业率、非农、初请失业金 | +1 | 0 | -1 |
| 景气 | PMI / ISM | +1 | 0 | -1 |
| Fed 政策 | FOMC、点阵图、利率路径 | +1 | 0 | -1 |
| 信用环境 | 信用利差、金融压力 | +1 | 0 | -1 |
| 盈利预期 | 标普/纳指盈利预期 | +1 | 0 | -1 |

总分范围：

```text
Macro Score = -7 到 +7
```

### 6.2 宏观评分解释

| Macro Score | 宏观状态 | 策略含义 |
|---:|---|---|
| +4 到 +7 | 明显友好 | 允许强进攻 |
| +2 到 +3 | 偏友好 | 允许普通进攻 |
| 0 到 +1 | 中性 | TQQQ 小仓位或不持有 |
| -1 到 -2 | 偏差 | 不持有 TQQQ |
| ≤ -3 | 明显恶化 | 降低 SPY，增加现金/短债 |

---

## 7. 市场状态机

策略分为 5 个状态。

### 7.1 强进攻状态

进入条件：

```text
SPY > SPY_MA200
SPY_MA50 > SPY_MA200
QQQ > QQQ_MA100
VIX < 18
VIX < VIX_MA20
Macro Score >= +3
信用利差没有快速扩大
金融压力指数没有明显上升
```

目标仓位：

```text
TQQQ：40%
SPY：50%
现金/短债：10%
```

激进版本：

```text
TQQQ：50%
SPY：40%
现金/短债：10%
```

保守版本：

```text
TQQQ：25%
SPY：60%
现金/短债：15%
```

### 7.2 普通进攻状态

进入条件：

```text
SPY > SPY_MA200
QQQ > QQQ_MA100
VIX < 20
VIX <= VIX_MA20
Macro Score >= +1
```

目标仓位：

```text
TQQQ：25%
SPY：60%
现金/短债：15%
```

### 7.3 中性状态

进入条件，满足任意一种：

```text
SPY > SPY_MA200
但 QQQ 接近或跌破 QQQ_MA100
```

或：

```text
20 <= VIX < 25
```

或：

```text
Macro Score = 0
```

或：

```text
10Y 美债收益率快速上行
但 SPY 仍在 200 日均线上方
```

目标仓位：

```text
TQQQ：0% 到 10%
SPY：70%
现金/短债：20% 到 30%
```

默认版本：

```text
TQQQ：0%
SPY：70%
现金/短债：30%
```

### 7.4 防守状态

进入条件，满足任意一种：

```text
SPY < SPY_MA200
```

或：

```text
VIX >= 25
```

或：

```text
Macro Score < 0
```

或：

```text
信用利差快速扩大
```

或：

```text
金融压力指数 > 0.5
```

目标仓位：

```text
TQQQ：0%
SPY：40% 到 60%
现金/短债：40% 到 60%
```

默认版本：

```text
TQQQ：0%
SPY：50%
现金/短债：50%
```

### 7.5 强防守状态

进入条件，满足任意一种：

```text
SPY < SPY_MA200 且 VIX >= 30
```

或：

```text
SPY_MA50 < SPY_MA200 且 VIX >= 25
```

或：

```text
Macro Score <= -3
```

或：

```text
金融压力指数 > 1.0
```

或：

```text
信用利差 20 日内快速扩大超过 50bp
```

目标仓位：

```text
TQQQ：0%
SPY：0% 到 30%
现金/短债：70% 到 100%
```

默认版本：

```text
TQQQ：0%
SPY：20%
现金/短债：80%
```

---

## 8. 状态优先级

状态判断必须有优先级，不能同时满足多个状态时随意选择。

优先级如下：

```text
强防守 > 防守 > 中性 > 普通进攻 > 强进攻
```

也就是说：

- 只要触发强防守，直接进入强防守；
- 只要触发防守，不允许普通进攻；
- 只有在没有防守信号时，才考虑进攻。

---

## 9. TQQQ 开仓规则

### 9.1 首次开仓条件

只有在以下条件同时满足时，才允许买入 TQQQ：

```text
SPY > SPY_MA200
QQQ > QQQ_MA100
VIX < 20
VIX <= VIX_MA20
Macro Score >= +1
当前没有信用风险快速恶化
当前没有金融压力快速上升
```

### 9.2 分批买入规则

不要一次性买满 TQQQ。

```text
第一次信号出现：
买入目标 TQQQ 仓位的 1/3

信号连续有效 3 个交易日：
买入第二个 1/3

QQQ 创 20 日新高，且 VIX 继续低于 20：
买入最后 1/3
```

示例：

如果目标 TQQQ 仓位是 30%：

```text
第 1 笔：10%
第 2 笔：10%
第 3 笔：10%
```

---

## 10. TQQQ 减仓与清仓规则

### 10.1 硬止损

```text
如果 TQQQ 持仓从平均成本下跌 10%：
    清掉 TQQQ 的 50%

如果 TQQQ 持仓从平均成本下跌 15%：
    清掉全部 TQQQ
```

### 10.2 趋势止损

```text
如果 QQQ 跌破 QQQ_MA100：
    TQQQ 降至 0

如果 SPY 跌破 SPY_MA200：
    TQQQ 降至 0
```

### 10.3 VIX 止损

```text
如果 VIX > 25：
    TQQQ 降至 0

如果 VIX > 30：
    进入强防守
```

### 10.4 宏观止损

```text
如果 Macro Score < 0：
    TQQQ 降至 0

如果 Macro Score <= -3：
    进入强防守
```

### 10.5 移动止盈

```text
如果 TQQQ 从本轮高点回撤 12%：
    TQQQ 减半

如果 TQQQ 从本轮高点回撤 18%：
    TQQQ 清仓
```

### 10.6 固定止盈

```text
如果 TQQQ 持仓盈利达到 30%：
    卖出一半

如果 TQQQ 持仓盈利达到 50%：
    至少保留一部分利润，TQQQ 降至不超过组合的 20%
```

---

## 11. SPY / SPX 防守规则

SPY 不是绝对防守资产，它只是比 TQQQ 更低波动。

### 11.1 普通防守

```text
如果市场进入防守状态：
    TQQQ = 0%
    SPY = 50%
    现金/短债 = 50%
```

### 11.2 强防守

```text
如果市场进入强防守状态：
    TQQQ = 0%
    SPY = 20%
    现金/短债 = 80%
```

### 11.3 恢复权益仓位

从强防守恢复到防守或中性，需要满足：

```text
SPY 重新站上 SPY_MA200
VIX 回落到 25 以下
信用利差不再扩大
Macro Score > -2
```

从防守恢复到进攻，需要满足：

```text
SPY > SPY_MA200
QQQ > QQQ_MA100
VIX < 20
Macro Score >= +1
```

---

## 12. 再平衡规则

### 12.1 周度再平衡

每周固定一次，例如周五收盘后计算信号，下一个交易日开盘执行。

```text
每周五收盘后：
    计算所有指标
    判断市场状态
    得出目标仓位

下一个交易日开盘：
    执行调仓
```

### 12.2 状态突变例外

如果出现极端风险信号，不等周度再平衡：

```text
VIX > 30
或 SPY 跌破 SPY_MA200
或 TQQQ 触发硬止损
```

则下一个交易日直接执行防守动作。

---

## 13. 仓位版本

### 13.1 保守版

| 状态 | TQQQ | SPY | 现金/短债 |
|---|---:|---:|---:|
| 强进攻 | 25% | 60% | 15% |
| 普通进攻 | 15% | 65% | 20% |
| 中性 | 0% | 70% | 30% |
| 防守 | 0% | 50% | 50% |
| 强防守 | 0% | 20% | 80% |

### 13.2 平衡版

| 状态 | TQQQ | SPY | 现金/短债 |
|---|---:|---:|---:|
| 强进攻 | 40% | 50% | 10% |
| 普通进攻 | 25% | 60% | 15% |
| 中性 | 0% | 70% | 30% |
| 防守 | 0% | 50% | 50% |
| 强防守 | 0% | 20% | 80% |

### 13.3 激进版

| 状态 | TQQQ | SPY | 现金/短债 |
|---|---:|---:|---:|
| 强进攻 | 50% | 40% | 10% |
| 普通进攻 | 35% | 55% | 10% |
| 中性 | 10% | 70% | 20% |
| 防守 | 0% | 60% | 40% |
| 强防守 | 0% | 30% | 70% |

建议第一版回测使用 **平衡版**。

---

# Part B：无未来函数回测实施方法

---

## 14. 无未来函数的核心原则

无未来函数回测的原则是：

```text
在交易日 t 做出的任何决策，只能使用 t 当时已经知道的信息。
```

实操中，最容易犯错的地方有：

1. 用了当天收盘价计算信号，又假设当天收盘价成交；
2. 用了尚未发布的宏观数据；
3. 用了后续修订过的宏观数据；
4. 用了未来的成分股或幸存者数据；
5. 移动平均线没有 shift；
6. 调仓价格和信号价格混用；
7. 忽略 TQQQ 成立时间；
8. 忽略交易成本和滑点。

---

## 15. 回测时间范围

### 15.1 真实 TQQQ 回测

TQQQ 的成立时间为 2010-02-09，因此真实 TQQQ 回测建议：

```text
开始日期：2010-02-09 之后
结束日期：当前可获得的最近交易日
```

优点：

```text
使用真实 TQQQ 数据
结果更接近实盘
```

缺点：

```text
无法覆盖 2000 科网泡沫
无法覆盖 2008 金融危机中的真实 TQQQ 表现
```

### 15.2 模拟 TQQQ 扩展回测

为了观察 2000 和 2008 这种大熊市，可以用 QQQ 日收益模拟 TQQQ：

```text
模拟 TQQQ 日收益 = QQQ 日收益 × 3 - 日化费用 - 日化融资成本 - 跟踪误差假设
```

但这只能作为压力测试，不能替代真实 TQQQ 回测。

---

## 16. 数据字段设计

最终回测表建议长这样：

```text
date
tqqq_adj_close
qqq_adj_close
spy_adj_close
cash_adj_close
vix_close
dgs10
hy_spread
stlfsi4
cpi
pce
unrate
pmi
macro_score
signal_state
target_weight_tqqq
target_weight_spy
target_weight_cash
actual_weight_tqqq
actual_weight_spy
actual_weight_cash
portfolio_value
```

---

## 17. 价格数据处理

### 17.1 使用 Adjusted Close

价格回测应该使用：

```text
Adjusted Close
```

原因：

```text
Adjusted Close 通常已经调整了拆股和分红
更适合计算长期收益
```

### 17.2 收益率计算

```text
TQQQ_RETURN[t] = TQQQ_ADJ_CLOSE[t] / TQQQ_ADJ_CLOSE[t-1] - 1
SPY_RETURN[t]  = SPY_ADJ_CLOSE[t] / SPY_ADJ_CLOSE[t-1] - 1
CASH_RETURN[t] = BIL_ADJ_CLOSE[t] / BIL_ADJ_CLOSE[t-1] - 1
```

---

## 18. 信号与交易执行错位

这是无未来函数回测最关键的地方。

### 18.1 错误写法

```text
用 t 日收盘价计算信号
然后假设 t 日收盘成交
```

这是未来函数，因为你在 t 日收盘前不知道完整的 t 日收盘价。

### 18.2 正确写法

```text
用 t 日收盘后可见的数据计算信号
在 t+1 日开盘或收盘执行交易
```

简化日线回测可以这样：

```text
signal[t] = 根据 t 日收盘后数据计算
position[t+1] = signal[t]
portfolio_return[t+1] = position[t+1] × asset_return[t+1]
```

Python 里对应：

```python
target_weight = signal_weight.shift(1)
portfolio_return = (
    target_weight["TQQQ"] * returns["TQQQ"] +
    target_weight["SPY"]  * returns["SPY"] +
    target_weight["CASH"] * returns["CASH"]
)
```

重点：

```text
所有信号都要 shift(1)
```

---

## 19. 均线指标的无未来函数写法

### 19.1 技术指标计算

```python
spy_ma200 = spy_adj_close.rolling(200).mean()
qqq_ma100 = qqq_adj_close.rolling(100).mean()
vix_ma20 = vix_close.rolling(20).mean()
```

这些指标在 t 日收盘后才知道。

### 19.2 生成信号

```python
risk_on = (
    (spy_adj_close > spy_ma200) &
    (qqq_adj_close > qqq_ma100) &
    (vix_close < 20) &
    (vix_close <= vix_ma20) &
    (macro_score >= 1)
)
```

### 19.3 执行仓位必须滞后一天

```python
position = target_weight.shift(1)
```

---

## 20. 宏观数据的无未来函数处理

宏观数据是最容易引入未来函数的部分。

### 20.1 简化版处理

第一版可以不用 ALFRED，而是统一滞后处理。

例如：

```text
CPI 数据：发布后 1 个交易日才能使用
PCE 数据：发布后 1 个交易日才能使用
失业率数据：发布后 1 个交易日才能使用
PMI 数据：发布后 1 个交易日才能使用
GDP 数据：发布后 1 个交易日才能使用
```

如果不知道具体发布时间，保守处理：

```text
所有月度宏观数据统一滞后 1 个月使用
所有季度宏观数据统一滞后 2 个月使用
```

这样会比较保守，但可以明显降低未来函数风险。

### 20.2 严谨版处理

严谨版使用 ALFRED / FRED vintage data。

原则：

```text
在交易日 t，只能读取 vintage_date <= t 的数据。
```

比如回测 2020-04-15：

```text
只能使用截至 2020-04-15 当时已经发布、当时版本的数据
不能使用后来修订后的 CPI、GDP、PCE、就业数据
```

---

## 21. 宏观评分的无未来函数写法

### 21.1 错误写法

```text
用 2020 年 4 月 CPI 数值指导 2020 年 4 月交易
```

这个通常是错的，因为 4 月 CPI 可能要到 5 月才发布。

### 21.2 正确写法

```text
2020 年 4 月交易时，只能使用当时已经公布的数据。
```

简化写法：

```python
macro_score_available = macro_score.shift(21)
```

也就是宏观评分统一滞后约 1 个交易月。

严谨写法：

```python
macro_score_available[t] = get_macro_score_vintage(as_of_date=t)
```

其中 `get_macro_score_vintage()` 只能读取 `t` 日期之前已经发布的数据。

---

## 22. 回测执行价格

### 22.1 推荐简化方案

第一版回测可以假设：

```text
t 日收盘后生成信号
t+1 日收盘价成交
```

对应：

```python
position = signal.shift(1)
portfolio_return = position * close_to_close_return
```

这个方法简单、稳健，适合第一版验证。

### 22.2 更接近实盘方案

更接近真实执行：

```text
t 日收盘后生成信号
t+1 日开盘价成交
```

需要使用 Open 价格。

回测字段需要：

```text
Open
Close
Adjusted Close
```

如果做长期日线回测，第一版可以先用收盘到收盘收益，后续再升级到 open-to-close / close-to-open 拆分。

---

## 23. 交易成本与滑点

第一版必须加入交易成本，否则 TQQQ 轮动策略容易被高估。

建议假设：

```text
单边交易成本：0.03% 到 0.05%
单边滑点：0.02% 到 0.05%
总单边成本：0.05% 到 0.10%
```

保守回测：

```text
每次买入或卖出，扣除成交金额的 0.10%
```

换仓成本计算：

```python
turnover = abs(target_weight - previous_weight).sum()
cost = turnover * cost_rate
portfolio_return_after_cost = portfolio_return_before_cost - cost
```

注意：

```text
如果从 TQQQ 40% / SPY 50% / Cash 10%
切到 TQQQ 0% / SPY 50% / Cash 50%

组合换手不是 100%，而是 TQQQ 卖出 40%，现金增加 40%
```

---

## 24. 回测主流程

```text
1. 下载价格数据
   - TQQQ
   - QQQ
   - SPY
   - BIL / SGOV

2. 下载风险和宏观数据
   - VIXCLS
   - DGS10
   - BAMLH0A0HYM2
   - STLFSI4
   - CPI
   - PCE
   - UNRATE
   - PMI

3. 对齐交易日
   - 以 SPY 交易日为主索引
   - 缺失的宏观数据向前填充
   - 宏观数据必须经过可得性滞后处理

4. 计算技术指标
   - SPY_MA50
   - SPY_MA200
   - QQQ_MA100
   - QQQ_MA200
   - VIX_MA20
   - VIX_MA60

5. 计算宏观评分
   - 使用滞后后的可得数据
   - 或使用 ALFRED vintage data

6. 判断市场状态
   - 强防守
   - 防守
   - 中性
   - 普通进攻
   - 强进攻

7. 得出目标仓位
   - TQQQ weight
   - SPY weight
   - Cash weight

8. 所有目标仓位 shift(1)
   - 防止未来函数

9. 计算组合收益
   - 使用 t+1 资产收益
   - 扣除交易成本

10. 输出绩效指标
   - CAGR
   - 年化波动率
   - 最大回撤
   - Sharpe Ratio
   - Calmar Ratio
   - 胜率
   - 年度收益
   - 月度收益
   - 换手率
```

---

## 25. 市场状态判断伪代码

```python
def classify_market(row):
    # 强防守优先
    if (
        (row["SPY"] < row["SPY_MA200"] and row["VIX"] >= 30)
        or (row["SPY_MA50"] < row["SPY_MA200"] and row["VIX"] >= 25)
        or (row["MACRO_SCORE"] <= -3)
        or (row["STLFSI4"] > 1.0)
        or (row["HY_SPREAD_20D_CHANGE"] > 0.50)
    ):
        return "strong_defense"

    # 防守
    if (
        (row["SPY"] < row["SPY_MA200"])
        or (row["VIX"] >= 25)
        or (row["MACRO_SCORE"] < 0)
        or (row["STLFSI4"] > 0.5)
        or (row["HY_SPREAD_20D_CHANGE"] > 0.30)
    ):
        return "defense"

    # 中性
    if (
        (row["VIX"] >= 20)
        or (row["QQQ"] < row["QQQ_MA100"])
        or (row["MACRO_SCORE"] == 0)
        or (row["DGS10_20D_CHANGE"] > 0.30)
    ):
        return "neutral"

    # 强进攻
    if (
        (row["SPY"] > row["SPY_MA200"])
        and (row["SPY_MA50"] > row["SPY_MA200"])
        and (row["QQQ"] > row["QQQ_MA100"])
        and (row["VIX"] < 18)
        and (row["VIX"] <= row["VIX_MA20"])
        and (row["MACRO_SCORE"] >= 3)
        and (row["STLFSI4"] <= 0)
    ):
        return "strong_attack"

    # 普通进攻
    if (
        (row["SPY"] > row["SPY_MA200"])
        and (row["QQQ"] > row["QQQ_MA100"])
        and (row["VIX"] < 20)
        and (row["VIX"] <= row["VIX_MA20"])
        and (row["MACRO_SCORE"] >= 1)
    ):
        return "attack"

    return "neutral"
```

---

## 26. 仓位映射伪代码

以平衡版为例：

```python
WEIGHTS = {
    "strong_attack": {
        "TQQQ": 0.40,
        "SPY": 0.50,
        "CASH": 0.10,
    },
    "attack": {
        "TQQQ": 0.25,
        "SPY": 0.60,
        "CASH": 0.15,
    },
    "neutral": {
        "TQQQ": 0.00,
        "SPY": 0.70,
        "CASH": 0.30,
    },
    "defense": {
        "TQQQ": 0.00,
        "SPY": 0.50,
        "CASH": 0.50,
    },
    "strong_defense": {
        "TQQQ": 0.00,
        "SPY": 0.20,
        "CASH": 0.80,
    },
}
```

---

## 27. 无未来函数仓位生成

```python
df["state"] = df.apply(classify_market, axis=1)

df["target_tqqq"] = df["state"].map(lambda s: WEIGHTS[s]["TQQQ"])
df["target_spy"] = df["state"].map(lambda s: WEIGHTS[s]["SPY"])
df["target_cash"] = df["state"].map(lambda s: WEIGHTS[s]["CASH"])

# 关键：滞后一天执行
df["weight_tqqq"] = df["target_tqqq"].shift(1)
df["weight_spy"] = df["target_spy"].shift(1)
df["weight_cash"] = df["target_cash"].shift(1)
```

---

## 28. 组合收益计算

```python
df["ret_tqqq"] = df["TQQQ"].pct_change()
df["ret_spy"] = df["SPY"].pct_change()
df["ret_cash"] = df["CASH"].pct_change()

df["portfolio_ret_before_cost"] = (
    df["weight_tqqq"] * df["ret_tqqq"] +
    df["weight_spy"] * df["ret_spy"] +
    df["weight_cash"] * df["ret_cash"]
)
```

---

## 29. 交易成本计算

```python
cost_rate = 0.001  # 0.10% 单边成本

df["turnover"] = (
    abs(df["weight_tqqq"] - df["weight_tqqq"].shift(1)) +
    abs(df["weight_spy"] - df["weight_spy"].shift(1)) +
    abs(df["weight_cash"] - df["weight_cash"].shift(1))
)

df["trading_cost"] = df["turnover"] * cost_rate

df["portfolio_ret"] = (
    df["portfolio_ret_before_cost"] - df["trading_cost"]
)
```

---

## 30. 净值曲线

```python
df["portfolio_value"] = (1 + df["portfolio_ret"]).cumprod()
```

---

## 31. 绩效指标

### 31.1 年化收益率 CAGR

```python
years = (df.index[-1] - df.index[0]).days / 365.25
cagr = df["portfolio_value"].iloc[-1] ** (1 / years) - 1
```

### 31.2 年化波动率

```python
annual_vol = df["portfolio_ret"].std() * (252 ** 0.5)
```

### 31.3 最大回撤

```python
df["cummax"] = df["portfolio_value"].cummax()
df["drawdown"] = df["portfolio_value"] / df["cummax"] - 1
max_drawdown = df["drawdown"].min()
```

### 31.4 Sharpe Ratio

```python
sharpe = cagr / annual_vol
```

### 31.5 Calmar Ratio

```python
calmar = cagr / abs(max_drawdown)
```

---

## 32. 必须对比的基准

回测不能只看策略自身，要对比以下基准：

| 基准 | 意义 |
|---|---|
| 买入并持有 TQQQ | 判断策略是否降低 TQQQ 巨大回撤 |
| 买入并持有 QQQ | 判断是否跑赢普通纳指敞口 |
| 买入并持有 SPY | 判断是否跑赢标普500 |
| 60% SPY + 40% BIL | 判断风险调整后是否值得 |
| TQQQ / Cash 简单趋势策略 | 判断 VIX 和宏观是否真的有增益 |

---

## 33. 分阶段回测计划

### 阶段 1：纯技术 + VIX

先只用：

```text
SPY > SPY_MA200
QQQ > QQQ_MA100
VIX < 20
VIX <= VIX_MA20
```

目标：

```text
验证 VIX + 趋势是否能降低 TQQQ 回撤。
```

### 阶段 2：加入利率和信用

新增：

```text
DGS10_20D_CHANGE
HY_SPREAD_20D_CHANGE
STLFSI4
```

目标：

```text
验证信用和利率过滤是否能提前规避风险。
```

### 阶段 3：加入宏观评分

新增：

```text
CPI
PCE
UNRATE
PMI
FOMC 状态
盈利预期
```

目标：

```text
验证宏观评分是否真的提升收益/回撤比。
```

注意：

```text
宏观评分最容易过拟合。
如果加入宏观评分后收益提高但稳定性下降，就不要过度依赖宏观模块。
```

---

## 34. 防止过拟合的规则

### 34.1 参数不要调太细

不要为了历史表现，把规则调成这样：

```text
VIX < 19.37
SPY > 187 日均线
QQQ > 93 日均线
```

推荐使用粗参数：

```text
VIX：18 / 20 / 25 / 30
均线：50 / 100 / 200
宏观评分：-3 / 0 / +1 / +3
```

### 34.2 做样本外验证

例如：

```text
训练期：2010-2018
验证期：2019-2022
样本外：2023-至今
```

或者：

```text
训练期：2010-2015
验证期：2016-2020
样本外：2021-至今
```

### 34.3 做压力测试

必须单独看：

```text
2011 欧债危机
2015-2016 加息预期和人民币贬值冲击
2018 Q4 美股暴跌
2020 疫情崩盘
2022 加息熊市
2023-2025 AI 牛市阶段
```

---

## 35. 第一版最小可行回测规则

为了先跑出结果，第一版可以简化成：

```text
如果：
    SPY > 200 日均线
    QQQ > 100 日均线
    VIX < 20
    VIX < VIX 20 日均线
则：
    TQQQ 30%
    SPY 60%
    CASH 10%

否则如果：
    SPY > 200 日均线
    但 VIX 在 20 到 25 之间
则：
    TQQQ 0%
    SPY 70%
    CASH 30%

否则如果：
    SPY < 200 日均线
    或 VIX > 25
则：
    TQQQ 0%
    SPY 50%
    CASH 50%

否则如果：
    SPY < 200 日均线
    且 VIX > 30
则：
    TQQQ 0%
    SPY 20%
    CASH 80%
```

这一版先不要加入复杂宏观评分。

原因：

```text
先验证策略骨架是否有效；
如果技术面 + VIX 都不能改善回撤，宏观模块很可能只是过拟合；
如果技术面 + VIX 已经有效，再逐步加入宏观过滤。
```

---

## 36. 推荐最终落地版本

最终实盘跟踪建议使用：

```text
日线信号
周度调仓
月度宏观评分
极端风险日触发强制防守
```

组合状态：

```text
强进攻：TQQQ 40% / SPY 50% / Cash 10%
普通进攻：TQQQ 25% / SPY 60% / Cash 15%
中性：TQQQ 0% / SPY 70% / Cash 30%
防守：TQQQ 0% / SPY 50% / Cash 50%
强防守：TQQQ 0% / SPY 20% / Cash 80%
```

必须执行：

```text
所有信号 shift(1)
所有宏观数据按发布日期滞后
交易成本至少 0.05% 到 0.10%
TQQQ 必须有硬止损
强防守优先级最高
```

---

# 结论

这个策略可以定义为：

```text
VIX + 趋势 + 宏观基本面驱动的 TQQQ / SPY / Cash 战术轮动策略。
```

它的核心不是预测市场，而是控制什么时候允许自己承担 TQQQ 的高波动风险。

最重要的三条纪律：

```text
1. TQQQ 只在趋势、VIX、宏观同时支持时使用；
2. 一旦 VIX、趋势、信用或宏观恶化，立即降低 TQQQ；
3. 回测必须保证信号滞后一日执行，宏观数据按发布日期或 vintage data 处理，避免未来函数。
```

---

## 参考来源

- ProShares TQQQ 官方页面：https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq
- FRED VIXCLS：https://fred.stlouisfed.org/series/VIXCLS
- FRED DGS10：https://fred.stlouisfed.org/series/DGS10
- Federal Reserve H.15：https://www.federalreserve.gov/releases/h15/
- FRED API 文档：https://fred.stlouisfed.org/docs/api/fred/series_observations.html
