# ATIS Phase 2 完整文档

## 概述

Phase 2 完成 ATIS 的策略配置化，包含数据基础设施、元策略配置化、可视化监控和完整测试。

**开发周期**: Week 5-10 (6周)  
**代码增量**: 3500+ 行  
**模块数量**: 8个核心模块  

---

## 模块清单

### 1. 经验库 (core/experience/library.py)

**功能**: 持久化存储执行历史

```python
from core.experience.library import ExperienceLibrary

lib = ExperienceLibrary()

# 添加经验
exp = ExecutionExperience.from_execution_result(
    url="https://example.com",
    policy_id="fang_zufang",
    executor_name="playwright",
    success=True,
    duration_ms=2000,
    error_type="TIMEOUT"
)
lib.add_experience(exp)

# 查询统计
stats = lib.get_statistics("fang_zufang")
print(f"成功率: {stats['success_rate']:.1%}")
```

**API**:
- `add_experience(exp)` - 添加执行经验
- `get_recent_experiences(limit=100)` - 获取最近记录
- `get_statistics(policy_id)` - 获取策略统计
- `query_experiences(**filters)` - 条件查询

---

### 2. A/B测试框架 (core/experiment/ab_testing.py)

**功能**: 科学对比不同策略效果

```python
from core.experiment.ab_testing import ABTestFramework

framework = ABTestFramework()

# 创建测试
test = framework.create_test(
    name="超时对比",
    policy_a={"timeout": 5},
    policy_b={"timeout": 10},
    traffic_split=0.5,
    min_samples=100
)

# 启动测试
framework.start_test(test.id)

# 使用变体
variant = framework.select_variant()  # 返回 'A' 或 'B'

# 记录结果
framework.record_result(variant, success=True, duration_ms=2000)

# 生成报告
report = framework.get_test_report(test.id)
```

**API**:
- `create_test(...)` - 创建A/B测试
- `start_test(test_id)` - 启动测试
- `select_variant()` - 选择变体
- `record_result(...)` - 记录执行结果
- `get_test_report(test_id)` - 生成对比报告

---

### 3. YAML元策略 (core/meta/yaml_meta_policy.py)

**功能**: 可配置的元策略规则

```python
from core.meta.yaml_meta_policy import MetaPolicyLoader
from core.base import ErrorType

loader = MetaPolicyLoader()

# 获取规则
rule = loader.get_rule(ErrorType.TIMEOUT)

# 查看规则详情
print(f"规则: {rule.name}")
print(f"优先级: {rule.priority}")
for adj in rule.adjustments:
    print(f"  - {adj.type}: {adj.description}")
```

**配置变更类型**:
- `multiply`: 乘法 (timeout * 0.7)
- `add`: 加法 (delay + 1.0)
- `set`: 设置 (enabled = true)
- `map`: 映射 (策略转换表)
- `rotate`: 轮换 (备选选择器)

**默认规则文件**: `meta_policies/default_rules.yaml`

---

### 4. 策略版本管理 (core/policy/versioning.py)

**功能**: 策略版本控制、回滚、对比

```python
from core.policy.versioning import PolicyVersionManager

manager = PolicyVersionManager()

# 提交版本
v1 = manager.commit(
    policy_data=policy,
    message="初始版本",
    author="developer",
    tags=["stable"]
)

# 查看历史
history = manager.get_history("fang_zufang")

# 回滚到指定版本
manager.rollback("fang_zufang", v1.version_id)

# 对比版本
diff = manager.compare_versions(v1_id, v2_id)
```

**存储结构**:
```
.atis_versions/
├── aa/aa1234567890abcd.json
├── bb/bb1234567890abcd.json
└── version_index.json
```

---

### 5. Web监控面板 (web/dashboard.py)

**功能**: 实时监控和管理界面

```bash
# 启动面板
python web/dashboard.py

# 访问地址
http://localhost:8080
```

**功能标签页**:
1. 📊 执行历史 - 最近20条记录
2. 📋 策略管理 - 已加载策略列表
3. 🧪 A/B测试 - 测试列表和对比
4. 🏷️ 版本控制 - 策略版本历史
5. ⚙️ 元策略 - YAML规则配置

**API端点**:
- `GET /api/stats` - 统计数据
- `GET /api/executions` - 执行历史
- `GET /api/policies` - 策略列表
- `GET /api/abtests` - A/B测试
- `GET /api/versions` - 版本历史
- `GET /api/meta-rules` - 元策略规则
- `POST /api/reload-policies` - 重载策略
- `POST /api/reload-meta` - 重载元策略

---

### 6. 配置管理 (core/config.py)

**功能**: 统一配置管理

```python
from core.config import get_config

config = get_config()

# 获取配置
max_executions = config.get('experience.max_executions', 10000)
disk_limit_mb = config.get('experience.disk_limit_mb', 100)
```

**配置项**:
- 经验库清理 (记录数/磁盘空间)
- A/B测试参数
- 版本管理参数
- 资源限制

---

### 7. 集成测试 (tests/integration/test_phase2.py)

**功能**: 验证模块间交互

```bash
# 运行集成测试
python -m pytest tests/integration/test_phase2.py -v
```

**测试覆盖**:
- ✅ 经验库 CRUD
- ✅ A/B测试全流程
- ✅ YAML元策略加载
- ✅ 策略版本管理
- ✅ 模块间集成
- ✅ 端到端流程

---

### 8. 性能测试 (tests/performance/test_phase2_perf.py)

**功能**: 基准性能测试

```bash
# 运行性能测试
python tests/performance/test_phase2_perf.py
```

**测试项**:
- 经验库 - 添加/查询/统计
- A/B测试 - 选择变体/记录结果
- 元策略 - 规则加载
- 版本管理 - 提交/查询

**性能指标** (参考):
| 操作 | 平均耗时 | 说明 |
|------|----------|------|
| 添加经验 | < 5ms | SQLite写入 |
| 查询最近20条 | < 2ms | 索引查询 |
| 选择变体 | < 1ms | 随机分配 |
| 获取规则 | < 1ms | 内存缓存 |
| 提交版本 | < 10ms | 文件写入 |

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行演示

```bash
python examples/phase2_demo.py
```

### 3. 启动监控面板

```bash
python web/dashboard.py
```

### 4. 运行测试

```bash
# 所有测试
python tests/run_all_tests.py

# 仅集成测试
pytest tests/integration/ -v

# 仅性能测试
python tests/performance/test_phase2_perf.py
```

---

## 架构关系

```
┌─────────────────────────────────────────────────────────────┐
│                     Web监控面板                              │
│                    (Flask + 前端)                            │
└───────────────────────┬─────────────────────────────────────┘
                        │
    ┌───────────────────┼───────────────────┐
    ▼                   ▼                   ▼
┌──────────┐    ┌──────────────┐    ┌─────────────┐
│  经验库   │◄──►│   A/B测试    │◄──►│  版本管理   │
│ (SQLite) │    │  (内存状态)   │    │  (文件系统) │
└──────────┘    └──────────────┘    └─────────────┘
    ▲                   ▲                   ▲
    │                   │                   │
    └───────────────────┴───────────────────┘
                        │
                        ▼
              ┌──────────────────┐
              │   YAML元策略      │
              │ (配置文件 + 热加载)│
              └──────────────────┘
```

---

## Phase 2 成就

| 指标 | 数据 |
|------|------|
| 开发周期 | 6周 (Week 5-10) |
| 代码增量 | 3500+ 行 |
| 核心模块 | 8个 |
| API端点 | 8个 |
| 测试用例 | 30+ |
| 功能标签页 | 5个 |

---

## 下一步

Phase 3: 智能化 (Month 3-6)
- 策略推荐引擎
- 跨网站策略迁移
- 机器学习优化
- 全自动策略迭代

---

*ATIS Phase 2 完成于 2026-03-22*
