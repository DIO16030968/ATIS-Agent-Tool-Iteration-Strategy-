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

# 启动采集
python -m atis.cli crawl --target fang_zufang --url "https://..."
```

## 项目状态

- [x] Week 1 Day 1-2: 执行层基础 - **已完成**
- [ ] Phase 1: 基础架构 (Week 1-4) - 进行中
- [ ] Phase 2: 配置化 (Week 5-10) - 待开始
- [ ] Phase 3: 智能化 (Month 3-6) - 待开始

## 文档

- [docs/architecture.md](docs/architecture.md) - 架构设计
- [docs/usage.md](docs/usage.md) - 使用指南

---
Created: 2026-03-22
Updated: 2026-03-22
