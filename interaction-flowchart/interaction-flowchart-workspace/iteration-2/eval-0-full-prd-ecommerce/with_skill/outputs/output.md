# 电商 App 交互流程图（页面跳转图）

> 依据 PRD 功能需求章节生成。节点代表页面/弹窗，连线标注触发动作。
> 标注说明：`※` 表示该页面或连线为基于常规产品逻辑的推断补充（PRD 未明确），其余均为 PRD 原文定义。

## 1. 页面清单

| 页面名称 | 功能描述 | 是否包含弹窗 |
| --- | --- | --- |
| 首页 | 展示商品列表；支持搜索、分类浏览；下拉刷新；点击商品卡进入商品详情页 | 否 |
| 搜索结果页 ※ | 展示搜索/分类筛选后的商品结果，点击商品卡进入商品详情页（由「搜索、分类浏览」推断补充） | 否 |
| 商品详情页 | 展示商品信息；提供「加入购物车」「立即购买」入口 | 是（加购确认弹窗） |
| 加购确认弹窗 | 点击「加入购物车」后弹出；含「去结算」「继续逛逛」两个操作 | 是（弹窗本体） |
| 购物车页 | 列表展示已加购商品；支持左滑删除；点击「结算」进入确认下单页；购物车为空时显示空状态提示 | 否（含空状态） |
| 购物车空状态 | 购物车为空时展示的提示界面，提供「去逛逛」入口 ※ | 否 |
| 确认下单页 | 展示收货地址、商品明细、金额；点击「提交订单」进入支付流程；提供「返回修改」入口 | 否 |
| 支付收银台 | 提交订单后拉起的支付收银台（全屏拉起） | 否 |
| 支付失败弹窗 | 支付失败时弹出；含「重试」「取消」两个操作 | 是（弹窗本体） |
| 支付成功页 | 展示订单号；提供「查看订单」「继续购物」两个操作 | 否 |
| 订单列表页 | 展示全部订单；点击订单进入订单详情页 | 否 |
| 订单详情页 | 展示订单详情；支持「申请退款」（弹确认弹窗） | 是（退款确认弹窗） |
| 退款确认弹窗 | 点击「申请退款」后弹出；含「确认」「取消」两个操作 | 是（弹窗本体） |
| 登录页 | 登录；登录成功后返回原操作（结算/购买） | 否 |
| 登录态校验（决策节点） | 结算/购买类操作前的登录态判断分支 | 否 |

## 2. 交互流程图（Mermaid）

```mermaid
flowchart TD
    S([开始]) -->|进入 App| A[首页]

    subgraph 浏览模块
        A -->|下拉刷新| A
        A -->|点击搜索框| R[搜索结果页]
        A -->|点击分类入口| R
        A -->|点击商品卡| B[商品详情页]
        R -->|点击商品卡| B
        R -->|点击「返回」| A
        B -->|点击「加入购物车」| T[加购确认弹窗]
        B -->|点击「立即购买」| D{登录态校验}
        B -->|点击「返回」| A
        T -->|点击「去结算」| C[购物车页]
        T -->|点击「继续逛逛」| B
    end

    subgraph 购物与下单模块
        C -->|左滑删除商品| C
        C -->|点击「结算」| D
        C -->|购物车为空| E0[购物车空状态]
        E0 -->|点击「去逛逛」※| A
        O[确认下单页] -->|点击「提交订单」| P[支付收银台]
        O -->|点击「返回修改」※| C
    end

    subgraph 登录模块
        D -->|已登录| O
        D -->|未登录| L[登录页]
        L -->|登录成功，继续原操作| O
        L -.->|取消登录，返回来源页| B
        L -.->|取消登录，返回来源页| C
    end

    subgraph 支付模块
        P -->|支付成功| S2[支付成功页]
        P -->|支付失败| F[支付失败弹窗]
        P -->|用户取消支付| O
        F -->|点击「重试」| P
        F -->|点击「取消」| O
        S2 -->|点击「查看订单」| OL[订单列表页]
        S2 -->|点击「继续购物」| A
    end

    subgraph 订单模块
        OL -->|点击订单| OD[订单详情页]
        OL -->|点击「返回」| A
        OD -->|点击「申请退款」| RF[退款确认弹窗]
        RF -->|点击「确认」| OD
        RF -->|点击「取消」| OD
        OD -.->|退款申请完成，流程结束| E([结束])
    end
```

> Mermaid Live 编辑链接：https://mermaid.live/edit#pako:jVXLTttAFN3zFV7CggrxAZUChlWkoJDdKAv6ZFG1iLbqoq5kWgGGEJIqgRQRHqZJCLQkUMjTUP6leGbsVX-hk7kmGU9tCSsLz8w595577h3nxas3H56Ozy2-UxLqkMKe2WGEr3V8nEqOKKOjjzXndhcvl5XIwoKmRJBb2XbNRnKIQ9--f_JycW5hXiGNjHNskKqJ9wr8pPdEON1up0hqDRstsn3OAkin9HMHr1okW6RXR8Rc0ZQ4ggW1cmS_yFMFMbCxQi8spgtnvjNSMGZrBeeWcNrUlAkEC6deIV-WfVHjIYxAwJ2-4dzm8e7-nZ4Wi5nwY_D6IZPmXJ3RtRPnpsLBCcR2e1tmzamV8HWHnhaSYQHojxROXzK03TnnbPUj3bHwzRbRl8ih6Z5ufAqjBupLSPo2LeYvrRU4bBL1lfqckUjUOqbWmavvsh_ngUXPXz-ThgGi2e1N1nqc3pKmYpJHxa0Ksb5i49DdKYHrTIeEETL3taoSpq_cbnfpSVdTpsYG1bANut5klg1qmhr7z4l-RX90S_QshqBVUEXPGT-VZLJ2t-TUjtgp1zaDSL5uW99IvunmmjhzPkgbC-qRfVsj-c594skQN72--01UPRN_wammxKQjUjy9P4oiePP1NgqCILaRxesHf6-9DuPNA5JL2zdFMSrDP-plzGyTpgE0RoA6yF6ZdLMsvHhrHkgIq9pz0l_1DJQGR1y0psyOI3HDV6SIx6UL56qsKdNIXMvXEBg0XyVGC6QDWrRi2t9LdzXt1L0BCMNAKI4ZxJkdl-bpoEyLKWGeYlEEK2wUHLPqK00mQ-tg8oW7H3A5eUTJ2FhUiAYIll710gd8NH2EsI9OTJU05i-desvVdfLzN4fGpxGsgr-JcclFQIE1aihK9Fr1aenNo5ePK8G1DTY0bCpJY4lWU71_nD02UVPDCF6TI_ce_gM

## 3. 流程图图片

![交互流程图](flowchart.png)

## 4. 核心路径说明

- **购买主路径（Happy Path）**：进入 App → 首页 → 点击商品卡 → 商品详情页 → 点击「立即购买」→（已登录）确认下单页 → 点击「提交订单」→ 支付收银台 → 支付成功 → 支付成功页 → 点击「继续购物」回首页 / 点击「查看订单」进订单列表页。
- **加购结算路径**：首页 → 商品详情页 → 点击「加入购物车」→ 加购确认弹窗 → 点击「去结算」→ 购物车页 → 点击「结算」→（已登录）确认下单页 → 提交订单 → 支付。
- **异常与分支路径**：未登录时任何结算/购买类操作先跳登录页，登录成功后返回原操作；支付失败弹窗可「重试」（回到收银台）或「取消」（回到确认下单页）；用户主动取消支付同样回到确认下单页；购物车为空显示空状态；订单详情页申请退款需弹窗确认。

## 5. 注意事项

- **登录态校验边界**：PRD 规定「未登录状态下点击任何结算/购买类操作，先跳转登录页，登录成功返回原操作」，故「立即购买」「购物车结算」两处均前置登录态校验；取消登录则返回来源页（商品详情页或购物车页）。确认下单页内「提交订单」之前已过校验，不再重复拦截。
- **支付失败弹窗去向**：「重试」重新拉起收银台；「取消」返回确认下单页，订单未生成、可修改后再次提交。
- **推断内容（※）**：搜索结果页及其返回、空购物车「去逛逛」入口、「返回修改」的目标页（按常规取购物车页）均为基于 PRD 未明确部分的常规推断，实现时以产品确认为准。
- **退款流程终点**：退款确认弹窗点击「确认」后，PRD 未定义后续页面，此处按常规推断为订单详情页状态更新为「退款中」并结束该流程，具体结果页（如退款结果页/进度页）需产品补充。
- **图表规模说明**：节点共 16 个，按技能建议本应询问是否按模块拆分；本任务要求交付完整单图，故采用 subgraph 按「浏览 / 购物与下单 / 登录 / 支付 / 订单」五个模块分组保持可读性，如需拆分可随时按模块出子图。
