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
```

## 项目状态

- [x] **Week 1: 执行层建设** - **✅ 已完成**
  - [x] Scrapling/Playwright适配器 (5个执行器)
  - [x] 增强版Playwright (代理/Cookie/截图)
  - [x] 统一客户端接口 (ATISClient)
  - [x] 错误处理框架 (6种错误类型/7种重试策略)
  
- [x] **Week 2: 策略层建设** - **✅ 已完成**
  - [x] 策略Schema定义 (Pydantic)
  - [x] 策略加载器 (YAML/热加载)
  - [x] 策略验证器 (3级验证)
  - [x] 策略模板库 (3个网站)
  - [x] 基础策略文件 (房天下/58/小红书)

- [ ] **Week 3-4: 元策略层** - 🔄 待开始
  - [ ] 硬编码元策略规则
  - [ ] 失败模式识别
  - [ ] 策略自动调整

- [ ] **Phase 2: 配置化** (Week 5-10) - ⏳ 待开始
- [ ] **Phase 3: 智能化** (Month 3-6) - ⏳ 待开始

## 可用执行器

| 执行器 | 用途 | 特点 |
|--------|------|------|
| `scrapling` | 静态页面 | 快速、轻量 |
| `scrapling_stealth` | 反爬页面 | 隐身模式 |
| `playwright` | 动态页面 | 浏览器自动化 |
| `playwright_visible` | 调试 | 可见浏览器 |
| `playwright_enhanced` | 复杂场景 | 代理/Cookie/截图 |

## 使用示例

```python
from core.client import ATISClient, quick_crawl

# 方式1: 简单快速采集
result = quick_crawl(
    url="https://example.com",
    selectors={"title": "h1", "price": ".price"}
)

# 方式2: 客户端方式
client = ATISClient()
result = client.crawl(
    url="https://example.com",
    actions=[
        {"type": "fill", "selector": "#search", "value": "query"},
        {"type": "click", "selector": "#submit"},
        {"type": "extract", "selector": ".result", "field": "data"}
    ],
    executor="playwright_enhanced"
)

# 方式3: 使用策略配置
from core.policy import load_policy

policy = load_policy("fang_zufang_detail_v1")
result = client.crawl(
    url="https://sy.zu.fang.com/...",
    policy=policy,
    executor="playwright"
)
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

- `examples/basic_usage.py` - 使用示例
- `policies/*.yaml` - 策略配置示例
- `docs/architecture.md` - 架构设计 (待补充)
- `docs/usage.md` - 使用指南 (待补充)

---
Created: 2026-03-22
Updated: 2026-03-22 (Week 1-2 完成)
