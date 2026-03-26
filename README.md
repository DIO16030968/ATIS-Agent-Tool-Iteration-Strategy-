# ATIS (Agent Tool Iteration Strategy)

AI Agent工具迭代策略框架 - 让Agent在失败中学习，自动优化工具策略。

openclaw agent工具自动迭代

## 架构

```
Layer 3: 元策略层 (Meta-Policy) - 失败识别与策略调整
Layer 2: 策略层 (Policy) - YAML配置驱动
Layer 1: 执行层 (Execution) - Scrapling/Playwright适配器
```

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 运行测试
pytest tests/

# 使用示例
python examples/basic_usage.py
python examples/meta_policy_usage.py
```

## 项目状态

### Phase 1: 核心架构 ✅ 已完成

- [x] **Week 1: 执行层建设**
  - [x] Scrapling/Playwright适配器 (5个执行器)
  - [x] 增强版Playwright (代理/Cookie/截图)
  - [x] 统一客户端接口 (ATISClient)
  - [x] 错误处理框架 (6种错误类型/7种重试策略)
  
- [x] **Week 2: 策略层建设**
  - [x] 策略Schema定义 (Pydantic)
  - [x] 策略加载器 (YAML/热加载)
  - [x] 策略验证器 (3级验证)
  - [x] 策略模板库 (3个网站)
  - [x] 基础策略文件 (房天下/58/小红书)

- [x] **Week 3: 元策略层建设**
  - [x] 硬编码元策略规则 (7种错误类型)
  - [x] 策略自动调整器 (自动重试+调整)
  - [x] 集成执行器 (三层整合)
  - [x] 执行统计和错误汇总

- [x] **Week 4: 整合测试与优化**
  - [x] 房天下真实采集测试
  - [x] 配置管理和清理机制
  - [x] 日志限制和内存控制
  - [x] Phase 1 交付报告

### Phase 2: 策略配置化 ✅ 完成

- [x] **Week 5: 数据基础设施**
  - [x] 经验库 (SQLite存储执行历史)
  - [x] A/B测试框架 (策略对比)
  
- [x] **Week 6: 元策略配置化 + 版本管理**
  - [x] 元策略YAML化 (7种错误类型)
  - [x] 热加载支持 (60秒缓存)
  - [x] 策略版本管理 (提交/回滚/对比/标签)
  
- [x] **Week 7-8: 可视化监控面板**
  - [x] Web仪表板 (Flask)
  - [x] 实时统计API
  - [x] 5个管理标签页 (执行/策略/A-B/版本/元策略)

- [x] **Week 9-10: Phase 2 整合测试**
  - [x] 集成测试 (模块间交互)
  - [x] 性能测试 (基准指标)
  - [x] 测试套件 (一键运行)

### Phase 3: 智能化 ⏳ 待开始

- [ ] **Month 3: 智能推荐**
  - [ ] 策略推荐引擎
  - [ ] 跨网站策略迁移
  
- [ ] **Month 4-6: 全自动闭环**
  - [ ] 机器学习优化
  - [ ] 全自动策略迭代
  - [ ] 房天下完整测试
  - [ ] 58同城完整测试
  - [ ] 自动调整验证

---

## 🆕 最新更新 (2026-03-24)

### 真人行为模式标准化 (v3.0)

**核心变更**: 所有采集统一采用真人模拟点击模式

#### 标准流程
```
首页 → 频道 → 搜索 → 列表 → 详情(按需)
```

#### 真人行为要素
- **鼠标随机移动**: 1-5次，轨迹不固定
- **页面随机滚动**: 1-5次，上下混合
- **点击空白处**: 随机位置
- **阅读时间**: 5-20秒随机
- **打字输入**: 逐字输入，0.1-0.5秒/字符

#### 住宅IP代理支持
```
美国服务器(ATIS) ←──frp隧道──→ 中国住宅IP → 目标网站
出口IP: 202.155.142.249 (中国)
```

#### 统一入口
```bash
# 房天下 - 列表
python scripts/atis_crawl.py fang -k "万锦和平里"

# 房天下 - 列表+详情
python scripts/atis_crawl.py fang -k "万锦和平里" -d 3

# 58同城 - 列表（默认安全）
python scripts/atis_crawl.py 58 -k "万锦和平里"

# 58同城 - 列表+详情（谨慎）
python scripts/atis_crawl.py 58 -k "万锦和平里" -d 1
```

#### 关键脚本
| 脚本 | 用途 | 位置 |
|------|------|------|
| `atis_crawl.py` | 统一入口 | `scripts/` |
| `human_behavior.py` | 真人行为模块 | `scripts/` |
| `crawler_fang_zufang_v3.py` | 房天下真人版 | `scripts/` |
| `crawler_58_zufang_v3.py` | 58同城真人版 | `scripts/` |

---
- [x] **Phase 2: 配置化** (Week 5-10) - ✅ 完成
  - Week 5: 数据基础设施 (经验库 + A/B测试)
  - Week 6: 元策略配置化 + 版本管理
  - Week 7-8: 可视化监控面板
  - Week 9-10: 整合测试
- [ ] **Phase 3: 智能化** (Month 3-6) - ⏳ 待开始

## 架构总览

```
┌─────────────────────────────────────────────────────┐
│  Layer 3: 元策略层 (Meta-Policy)                     │
│  ├─ HardcodedMetaPolicy: 硬编码规则库               │
│  ├─ PolicyAutoAdjuster: 策略自动调整               │
│  └─ ATISExecutor: 集成执行器                        │
├─────────────────────────────────────────────────────┤
│  Layer 2: 策略层 (Policy)                            │
│  ├─ PolicyLoader: 策略加载器                        │
│  ├─ PolicyValidator: 策略验证器                     │
│  ├─ Policy Templates: 策略模板库                    │
│  └─ YAML Policies: 策略配置文件                     │
├─────────────────────────────────────────────────────┤
│  Layer 1: 执行层 (Execution)                         │
│  ├─ ScraplingExecutor: 静态/动态采集                │
│  ├─ PlaywrightExecutor: 浏览器自动化                │
│  ├─ EnhancedPlaywright: 增强版执行器                │
│  └─ ErrorHandler: 错误处理框架                      │
└─────────────────────────────────────────────────────┘
```

## 可用执行器

| 执行器 | 用途 | 特点 |
|--------|------|------|
| `scrapling` | 静态页面 | 快速、轻量 |
| `scrapling_stealth` | 反爬页面 | 隐身模式 |
| `playwright` | 动态页面 | 浏览器自动化 |
| `playwright_visible` | 调试 | 可见浏览器 |
| `playwright_enhanced` | 复杂场景 | 代理/Cookie/截图 |

## 使用示例

### 方式1: 简单快速采集
```python
from core import quick_crawl

result = quick_crawl(
    url="https://example.com",
    selectors={"title": "h1", "price": ".price"}
)
```

### 方式2: 使用策略配置
```python
from core import atis_crawl, load_policy

# 使用预定义策略
result = atis_crawl(
    url="https://sy.zu.fang.com/...",
    policy_id="fang_zufang_detail_v1",
    auto_adjust=True  # 启用自动调整
)
```

### 方式3: 自动调整演示
```python
from core import ATISExecutor, ExecutionConfig

config = ExecutionConfig(
    auto_adjust=True,
    max_retries=3,
    max_adjustments=2
)

executor = ATISExecutor(config)

# 执行时会自动处理超时、验证码等错误
result = executor.execute(
    task={"url": "https://example.com", "selectors": {...}},
    policy_id="fang_zufang_detail_v1"
)

# 查看执行统计
print(executor.get_stats())
# {'total': 10, 'success': 8, 'failed': 2, 'adjusted': 3}
```

## 策略配置示例

```yaml
# policies/fang_zufang_detail_v1.yaml
version: "1.0"
id: fang_zufang_detail_v1
target: fang_zufang
page_type: detail

loading:
  wait_strategy: domcontentloaded
  timeout: 30000

timing:
  stay_time: [1, 3]
  between_pages: [2, 4]

extraction:
  selectors:
    title:
      selector: ".title"
      attribute: text
      fallback: ["h1"]
    price:
      selector: ".price"
      attribute: text

retry:
  max_attempts: 3
  backoff_factor: 2
```

## 文档

- `examples/basic_usage.py` - 基础使用示例
- `examples/meta_policy_usage.py` - 元策略使用示例
- `policies/*.yaml` - 策略配置示例

---
Created: 2026-03-22
Updated: 2026-03-22 (Phase 1 Week 1-3 完成 - 三层架构完整实现)
