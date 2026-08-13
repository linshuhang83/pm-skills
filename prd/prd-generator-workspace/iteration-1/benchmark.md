# Skill Benchmark: prd-generator

**Model**: claude-sonnet-5
**Date**: 2026-08-12T08:57:40Z
**Evals**: 1, 2, 3 (3 evals × 1 run each)

## Summary

| Metric | With Skill | Without Skill | Delta |
|--------|------------|---------------|-------|
| Pass Rate | 100% ± 0% | 55% ± 25% | +0.45 |
| Time | 261.9s ± 280.6s | 128.8s ± 50.4s | +133.1s |
| Tokens | 35930 ± 2259 | 33342 ± 2362 | +2588 |

> 统计口径说明：
> - 本基准为 3 个不同 eval 各运行 1 次，± 值是跨 eval 离散度，不表示重复运行稳定性。
> - 时间均值被 eval1 with_skill 单次 585.7s 异常点主导；中位数口径下 with_skill 为 109.3s，反而快于 baseline 的 146.8s。
> - 评分为旧断言口径（字面标记匹配）；2026-08-12 起断言已更新（标记改前缀+实质判定、加回简体中文断言、Must 全部验收标准），本表未按新口径重算。