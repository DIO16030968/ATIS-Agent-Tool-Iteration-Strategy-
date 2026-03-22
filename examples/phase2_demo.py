"""
ATIS Phase 2 功能演示

演示经验库、A/B测试、元策略YAML、策略版本管理
"""

import sys
sys.path.insert(0, '~/.openclaw/atis-project')

from core.experience.library import ExperienceLibrary, ExecutionExperience
from core.experiment.ab_testing import ABTestFramework
from core.meta.yaml_meta_policy import MetaPolicyLoader
from core.policy.versioning import PolicyVersionManager
from core.base import ErrorType


def demo_experience_library():
    """演示经验库"""
    print("\n" + "="*60)
    print("🧠 经验库演示")
    print("="*60)
    
    lib = ExperienceLibrary()
    
    # 添加一些示例经验
    for i in range(5):
        exp = ExecutionExperience.from_execution_result(
            url=f"https://example.com/page_{i}",
            policy_id="fang_zufang",
            executor_name="playwright",
            success=i % 2 == 0,  # 交替成功失败
            duration_ms=3000 + i * 500,
            error_type="TIMEOUT" if i % 2 == 1 else None,
            error_message="页面加载超时" if i % 2 == 1 else None
        )
        lib.add_experience(exp)
    
    # 查询统计
    stats = lib.get_statistics("fang_zufang")
    print(f"\n📊 经验统计:")
    print(f"   总数: {stats['total']}")
    print(f"   成功: {stats['success_count']}")
    print(f"   失败: {stats['failure_count']}")
    print(f"   成功率: {stats['success_rate']:.1%}")
    print(f"   平均耗时: {stats['avg_duration_ms']:.0f}ms")
    
    # 磁盘使用
    usage = lib.get_disk_usage()
    print(f"\n💾 磁盘使用: {usage['db_size_mb']}MB ({usage['record_count']}条记录)")


def demo_ab_testing():
    """演示A/B测试"""
    print("\n" + "="*60)
    print("🧪 A/B测试演示")
    print("="*60)
    
    framework = ABTestFramework()
    
    # 定义两个策略
    policy_a = {
        "id": "fang_zufang_v1",
        "name": "基础策略",
        "loading": {"timeout": 5, "wait_strategy": "networkidle"}
    }
    
    policy_b = {
        "id": "fang_zufang_v2",
        "name": "优化策略",
        "loading": {"timeout": 10, "wait_strategy": "domcontentloaded"}
    }
    
    # 创建测试
    test = framework.create_test(
        name="超时策略对比",
        description="对比5秒和10秒超时设置的效果",
        policy_a=policy_a,
        policy_b=policy_b,
        traffic_split=0.5,
        min_samples=10,
        max_samples=20
    )
    
    print(f"\n📝 创建测试: {test.name}")
    print(f"   ID: {test.id}")
    print(f"   B策略流量: {test.traffic_split*100:.0f}%")
    
    # 开始测试
    framework.start_test(test.id)
    
    # 模拟执行
    print(f"\n🔄 模拟执行:")
    for i in range(12):
        variant = framework.select_variant()
        # 模拟结果：策略A成功率70%，策略B成功率90%
        import random
        success = random.random() < (0.7 if variant == 'A' else 0.9)
        framework.record_result(
            variant=variant,
            success=success,
            duration_ms=random.randint(2000, 5000)
        )
        status = "✅" if success else "❌"
        print(f"   执行{i+1}: 变体{variant} {status}")
    
    # 获取报告
    report = framework.get_test_report(test.id)
    print(f"\n📈 测试结果:")
    print(f"   策略A成功率: {report['results_a']['success_rate']:.1%}")
    print(f"   策略B成功率: {report['results_b']['success_rate']:.1%}")
    print(f"   获胜者: {report.get('winner', '未完成')}")


def demo_yaml_meta_policy():
    """演示YAML元策略"""
    print("\n" + "="*60)
    print("📋 YAML元策略演示")
    print("="*60)
    
    loader = MetaPolicyLoader(
        meta_policy_dir="~/.openclaw/atis-project/meta_policies"
    )
    
    # 查看加载的规则
    summary = loader.get_rules_summary()
    print(f"\n📊 元策略规则:")
    print(f"   总规则数: {summary['total_rules']}")
    print(f"   已启用: {summary['enabled_rules']}")
    print(f"   错误类型: {', '.join(summary['error_types'])}")
    
    # 获取特定规则
    rule = loader.get_rule(ErrorType.TIMEOUT)
    if rule:
        print(f"\n🔍 TIMEOUT规则详情:")
        print(f"   名称: {rule.name}")
        print(f"   优先级: {rule.priority}")
        print(f"   最大应用次数: {rule.max_applications}")
        print(f"   调整策略:")
        for adj in rule.adjustments:
            print(f"     - {adj.type}: {adj.description}")


def demo_policy_versioning():
    """演示策略版本管理"""
    print("\n" + "="*60)
    print("🏷️ 策略版本管理演示")
    print("="*60)
    
    manager = PolicyVersionManager(
        versions_dir="~/.openclaw/atis-project/.atis_versions"
    )
    
    # 创建策略
    policy_v1 = {
        "id": "fang_zufang",
        "version": "1.0.0",
        "name": "房天下租房策略",
        "selectors": {
            "title": ".house-title",
            "price": ".house-price"
        }
    }
    
    # 提交v1
    v1 = manager.commit(
        policy_data=policy_v1,
        message="初始版本",
        author="developer",
        tags=["stable", "v1"]
    )
    print(f"\n✅ 提交v1: {v1.version_id[:8]}")
    
    # 修改策略
    policy_v2 = policy_v1.copy()
    policy_v2["version"] = "1.1.0"
    policy_v2["selectors"]["area"] = ".house-area"  # 新增选择器
    
    v2 = manager.commit(
        policy_data=policy_v2,
        message="添加面积选择器",
        author="developer"
    )
    print(f"✅ 提交v2: {v2.version_id[:8]}")
    
    # 查看历史
    history = manager.get_history("fang_zufang")
    print(f"\n📜 版本历史:")
    for h in history:
        tags = f" [{', '.join(h['tags'])}]" if h['tags'] else ""
        print(f"   {h['version_id']} - {h['message']}{tags}")
    
    # 对比版本
    if len(history) >= 2:
        comparison = manager.compare_versions(
            history[1]['version_id'],
            history[0]['version_id']
        )
        print(f"\n🔍 版本对比 ({comparison['version_a']} vs {comparison['version_b']}):")
        for diff in comparison['differences']:
            print(f"   - {diff}")
    
    # 统计
    stats = manager.get_stats()
    print(f"\n💾 版本库统计:")
    print(f"   策略数: {stats['total_policies']}")
    print(f"   版本数: {stats['total_versions']}")
    print(f"   磁盘使用: {stats['disk_size_mb']}MB")


def main():
    """主函数"""
    print("\n" + "="*60)
    print("🚀 ATIS Phase 2 功能演示")
    print("="*60)
    
    try:
        demo_experience_library()
    except Exception as e:
        print(f"⚠️  经验库演示出错: {e}")
    
    try:
        demo_ab_testing()
    except Exception as e:
        print(f"⚠️  A/B测试演示出错: {e}")
    
    try:
        demo_yaml_meta_policy()
    except Exception as e:
        print(f"⚠️  YAML元策略演示出错: {e}")
    
    try:
        demo_policy_versioning()
    except Exception as e:
        print(f"⚠️  版本管理演示出错: {e}")
    
    print("\n" + "="*60)
    print("✅ 演示完成！")
    print("="*60)


if __name__ == "__main__":
    main()
