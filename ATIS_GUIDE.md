# ATIS 使用指南

**Agent Tool Iteration Strategy** - Agent工具自动迭代策略框架

---

## 项目概览

ATIS 是一个三层架构的智能爬虫策略迭代系统：

- **Layer 1**: 执行层 - 多执行器适配 (Scrapling/Playwright)
- **Layer 2**: 策略层 - YAML配置驱动 + 数据基础设施
- **Layer 3**: 元策略层 - 失败识别与自动调整

**当前状态**: Phase 1 & 2 完成，准备进入 Phase 3 (智能化)

---

## 快速开始

### 1. 安装依赖

```bash
cd ~/.openclaw/atis-project
pip install -r requirements.txt
```

### 2. 启动监控面板

```bash
# 启动Web监控面板
python web/dashboard.py

# 访问地址
http://localhost:8080
```

### 3. 运行测试

```bash
# 运行所有测试
python tests/run_all_tests.py

# 仅集成测试
pytest tests/integration/ -v

# 仅性能测试
python tests/performance/test_phase2_perf.py
```

### 4. 运行演示

```bash
# Phase 2 功能演示
python examples/phase2_demo.py

# 基础使用示例
python examples/basic_usage.py

# 元策略使用示例
python examples/meta_policy_usage.py
```

---

## 核心功能

### 经验库 (ExperienceLibrary)

存储和管理采集执行的历史记录。

```python
from core.experience.library import ExperienceLibrary, ExecutionExperience

lib = ExperienceLibrary()

# 添加经验
exp = ExecutionExperience.from_execution_result(
    url="https://fang.com/zufang/123.html",
    policy_id="fang_zufang",
    executor_name="playwright_enhanced",
    success=True,
    duration_ms=2500,
    extracted_count=15
)
lib.add_experience(exp)

# 获取统计
stats = lib.get_statistics("fang_zufang")
print(f"成功率: {stats['success_rate']:.1%}")
print(f"平均耗时: {stats['avg_duration_ms']:.0f}ms")
```

---

### A/B测试框架 (ABTestFramework)

科学对比不同策略的效果。

```python
from core.experiment.ab_testing import ABTestFramework

framework = ABTestFramework()

# 创建测试
test = framework.create_test(
    name="超时策略对比",
    description="对比5秒和10秒超时设置的效果",
    policy_a={"loading": {"timeout": 5}},
    policy_b={"loading": {"timeout": 10}},
    traffic_split=0.5,  # 50/50分配
    min_samples=100
)

# 启动测试
framework.start_test(test.id)

# 获取变体
variant = framework.select_variant()  # 返回 'A' 或 'B'

# 执行并记录结果
success = execute_with_policy(variant)
framework.record_result(
    variant=variant,
    success=success,
    duration_ms=2000
)

# 生成报告
report = framework.get_test_report(test.id)
print(f"A策略成功率: {report['results_a']['success_rate']:.1%}")
print(f"B策略成功率: {report['results_b']['success_rate']:.1%}")
print(f"获胜者: {report.get('winner', '未完成')}")
```

---

### YAML元策略 (MetaPolicyLoader)

可配置的元策略规则系统。

```python
from core.meta.yaml_meta_policy import MetaPolicyLoader
from core.base import ErrorType

loader = MetaPolicyLoader()

# 获取错误类型对应的规则
rule = loader.get_rule(ErrorType.TIMEOUT)
print(f"规则名称: {rule.name}")
print(f"优先级: {rule.priority}")
print(f"描述: {rule.description}")

# 查看调整策略
for adj in rule.adjustments:
    print(f"  - {adj.type}: {adj.description}")
    if adj.config_changes:
        print(f"    配置变更: {adj.config_changes}")
```

**默认规则文件**: `meta_policies/default_rules.yaml`

**配置变更类型**:
- `multiply`: 乘法 (如 timeout * 0.7)
- `add`: 加法 (如 delay + 1.0)
- `set`: 设置 (如 enabled = true)
- `map`: 映射 (如 wait_strategy 转换表)
- `rotate`: 轮换 (如切换到备选选择器)

---

### 策略版本管理 (PolicyVersionManager)

策略的版本控制、回滚和对比。

```python
from core.policy.versioning import PolicyVersionManager

manager = PolicyVersionManager()

# 提交新版本
policy_v1 = {
    "id": "fang_zufang",
    "version": "1.0.0",
    "name": "房天下租房策略",
    "selectors": {
        "title": ".house-title",
        "price": ".house-price"
    }
}

v1 = manager.commit(
    policy_data=policy_v1,
    message="初始版本",
    author="developer",
    tags=["stable", "v1.0"]
)

# 查看版本历史
history = manager.get_history("fang_zufang")
for h in history:
    print(f"{h['version_id'][:8]} - {h['message']} ({h['timestamp']})")

# 回滚到指定版本
manager.rollback("fang_zufang", v1.version_id)

# 对比两个版本
comparison = manager.compare_versions(v1_id, v2_id)
print(f"差异: {comparison['differences']}")
```

---

### ATISClient 统一接口

完整的采集流程示例。

```python
from core.client import ATISClient

# 初始化客户端
client = ATISClient()

# 采集数据
result = client.crawl(
    url="https://fang.com/zufang/",
    policy_id="fang_zufang"
)

if result.success:
    print(f"采集成功: {len(result.data)}条数据")
    for item in result.data:
        print(f"  - {item['title']}: {item['price']}")
else:
    print(f"采集失败: {result.error_message}")
    print(f"失败类型: {result.error_type}")
```

---

## Web监控面板

### 功能标签页

1. **📊 执行历史**
   - 最近20条执行记录
   - 显示状态、耗时、错误类型
   - 支持按策略筛选

2. **📋 策略管理**
   - 已加载策略列表
   - 策略详细信息
   - 重新加载策略按钮

3. **🧪 A/B测试**
   - 测试列表
   - 样本数量对比
   - 成功率对比
   - 获胜策略标识

4. **🏷️ 版本控制**
   - 策略版本历史
   - 版本对比
   - 一键回滚
   - 标签管理

5. **⚙️ 元策略**
   - YAML规则配置
   - 规则启用/禁用
   - 优先级调整
   - 重新加载配置

### 实时统计

监控面板顶部显示4个关键指标：
- **总执行次数**: 过去7天的执行总数
- **成功率**: 成功执行的占比
- **平均耗时**: 平均执行时间(ms)
- **活跃策略**: 当前已加载的策略数量

---

## 项目结构

```
~/.openclaw/atis-project/
├── core/                          # 核心代码
│   ├── base.py                    # 基础类型定义
│   ├── client.py                  # ATISClient统一接口
│   ├── executor.py                # ATISExecutor集成执行器
│   ├── executors/                 # 执行器实现
│   │   ├── scrapling_adapter.py
│   │   ├── playwright_adapter.py
│   │   └── enhanced_playwright.py
│   ├── experience/                # 经验库
│   │   └── library.py
│   ├── experiment/                # A/B测试
│   │   └── ab_testing.py
│   ├── meta/                      # 元策略
│   │   ├── hardcoded_rules.py
│   │   └── yaml_meta_policy.py
│   └── policy/                    # 策略管理
│       ├── loader.py
│       ├── schema.py
│       ├── adjust.py
│       └── versioning.py
├── web/                           # 监控面板
│   ├── dashboard.py
│   └── __init__.py
├── tests/                         # 测试套件
│   ├── integration/               # 集成测试
│   ├── performance/               # 性能测试
│   └── run_all_tests.py
├── policies/                      # 策略配置
│   ├── fang_zufang.yaml
│   ├── 58_zufang.yaml
│   └── xiaohongshu_recommend.yaml
├── meta_policies/                 # 元策略配置
│   └── default_rules.yaml
├── examples/                      # 使用示例
│   ├── basic_usage.py
│   ├── meta_policy_usage.py
│   └── phase2_demo.py
├── docs/                          # 文档
│   └── PHASE2_COMPLETE.md
└── deliverables/                  # 交付物
    └── phase1_report.md
```

---

## 性能指标

| 操作 | 平均耗时 | 说明 |
|------|----------|------|
| 添加经验 | < 5ms | SQLite写入 |
| 查询最近20条 | < 2ms | 索引查询 |
| 选择变体 | < 1ms | 随机分配 |
| 获取规则 | < 1ms | 内存缓存 |
| 提交版本 | < 10ms | 文件写入 |
| 生成报告 | < 50ms | 统计计算 |

---

## 已知问题

### 已修复
- ✅ dashboard.py API方法名错误
- ✅ 监控面板启动依赖问题

### 待解决
- ⚠️ 房天下详情页URL相对路径问题
- ⚠️ 百姓网反爬需要增强配置
- ⚠️ GCP防火墙需开放8080端口

---

## 开发计划

### ✅ Phase 1: 核心架构 (4周)
- 5个执行器
- 6种错误类型
- 7种重试策略
- 3层架构

### ✅ Phase 2: 策略配置化 (6周)
- 经验库
- A/B测试框架
- YAML元策略
- 策略版本管理
- Web监控面板

### ⏳ Phase 3: 智能化 (计划3个月)
- 策略推荐引擎
- 跨网站策略迁移
- 机器学习优化
- 全自动策略迭代

---

## 相关链接

- **GitHub**: https://github.com/DIO16030968/ATIS-Agent-Tool-Iteration-Strategy-
- **监控面板**: http://localhost:8080 (本地) / http://35.212.197.141:8080 (外网需开放端口)
- **完整文档**: `docs/PHASE2_COMPLETE.md`
- **项目记忆**: `~/.openclaw-monkey/workspace/memory/ATIS_PROJECT_MEMORY.md`

---

## 联系方式

- **Big Boss**: DIO BRANDO
- **协调员**: Monkey 🐵
- **最后更新**: 2026-03-22

---

*ATIS - 让Agent在失败中学习，自动优化工具策略*
