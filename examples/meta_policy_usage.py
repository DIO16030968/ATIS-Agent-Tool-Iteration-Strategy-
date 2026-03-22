"""
ATIS元策略使用示例

展示如何使用自动策略调整功能
"""

from core.meta import (
    HardcodedMetaPolicy,
    AdjustmentType,
    PolicyAutoAdjuster,
    auto_adjust_policy,
    get_meta_policy_adjustments
)
from core.base import ErrorType
from core.policy import get_fang_zufang_policy


def example_1_basic_meta_policy():
    """示例1: 基础元策略使用"""
    print("="*60)
    print("示例1: 基础元策略使用")
    print("="*60)
    
    # 创建元策略实例
    meta = HardcodedMetaPolicy()
    
    # 获取策略模板
    policy = get_fang_zufang_policy()
    print(f"\n原始策略:")
    print(f"  超时: {policy['loading']['timeout']}ms")
    print(f"  等待策略: {policy['loading']['wait_strategy']}")
    print(f"  停留时间: {policy['timing']['stay_time']}")
    
    # 模拟超时错误
    error_type = ErrorType.TIMEOUT
    adjustments = meta.get_adjustments(error_type, policy)
    
    print(f"\n检测到错误: {error_type.value}")
    print(f"建议调整数量: {len(adjustments)}")
    
    for i, adj in enumerate(adjustments, 1):
        print(f"  {i}. {adj['description']}")
        if 'computed_changes' in adj:
            print(f"     配置变更: {adj['computed_changes']}")
    
    # 应用第一个调整
    if adjustments:
        adjusted = meta.apply_adjustment(policy, adjustments[0])
        print(f"\n调整后策略:")
        print(f"  超时: {adjusted['loading']['timeout']}ms")
        print(f"  等待策略: {adjusted['loading']['wait_strategy']}")
    
    print()


def example_2_auto_adjuster():
    """示例2: 自动调整器"""
    print("="*60)
    print("示例2: 自动调整器")
    print("="*60)
    
    # 创建自动调整器
    adjuster = PolicyAutoAdjuster()
    
    # 获取策略
    policy = get_fang_zufang_policy()
    
    print(f"\n场景: 遇到验证码错误")
    print(f"错误类型: {ErrorType.CAPTCHA_DETECTED.value}")
    
    # 自动调整
    result = adjuster.auto_adjust(
        policy=policy,
        error_type=ErrorType.CAPTCHA_DETECTED,
        error_message="Captcha detected on page"
    )
    
    print(f"\n调整结果:")
    print(f"  成功: {result.success}")
    print(f"  应用调整数: {result.adjustment_count}")
    print(f"  消息: {result.message}")
    
    if result.success:
        print(f"\n策略变化:")
        orig_proxy = result.original_policy.get('proxy', {}).get('enabled')
        adj_proxy = result.adjusted_policy.get('proxy', {}).get('enabled')
        print(f"  代理: {orig_proxy} -> {adj_proxy}")
        
        orig_stealth = result.original_policy.get('anti_detection', {}).get('stealth')
        adj_stealth = result.adjusted_policy.get('anti_detection', {}).get('stealth')
        print(f"  隐身模式: {orig_stealth} -> {adj_stealth}")
    
    print()


def example_3_list_all_rules():
    """示例3: 列出所有元策略规则"""
    print("="*60)
    print("示例3: 所有元策略规则")
    print("="*60)
    
    meta = HardcodedMetaPolicy()
    
    print("\n支持的失败类型和规则:")
    for error_type in ErrorType:
        rule = meta.get_rule(error_type)
        if rule:
            print(f"\n  [{error_type.value}]")
            print(f"    名称: {rule['name']}")
            print(f"    描述: {rule['description']}")
            print(f"    优先级: {rule['priority']}")
            print(f"    最大应用次数: {rule['max_applications']}")
            print(f"    调整数量: {len(rule['adjustments'])}")
            for adj in rule['adjustments']:
                requires_human = " (需人工)" if adj.get('requires_human') else ""
                print(f"      - {adj['description']}{requires_human}")
        else:
            print(f"\n  [{error_type.value}] - 暂无规则")
    
    print()


def example_4_max_attempts():
    """示例4: 最大尝试次数处理"""
    print("="*60)
    print("示例4: 最大尝试次数处理")
    print("="*60)
    
    meta = HardcodedMetaPolicy()
    policy = get_fang_zufang_policy()
    
    print("\n模拟连续超时错误:")
    
    for attempt in range(5):
        print(f"\n  第 {attempt + 1} 次尝试:")
        
        adjustments = meta.get_adjustments(ErrorType.TIMEOUT, policy)
        
        # 检查是否有人工介入建议
        needs_human = any(adj.get('requires_human') for adj in adjustments)
        
        if needs_human:
            print(f"    ⚠️  已达到最大调整次数，建议人工介入")
            break
        else:
            print(f"    ✅ 应用 {len(adjustments)} 个调整")
            if adjustments:
                adj = adjustments[0]
                if 'computed_changes' in adj:
                    changes = adj['computed_changes']
                    for path, value in changes.items():
                        print(f"       {path}: -> {value}")
    
    print()


def example_5_different_errors():
    """示例5: 不同错误的处理"""
    print("="*60)
    print("示例5: 不同错误的处理策略")
    print("="*60)
    
    policy = get_fang_zufang_policy()
    
    test_cases = [
        (ErrorType.TIMEOUT, "页面加载超时"),
        (ErrorType.NO_SUCH_ELEMENT, "元素未找到"),
        (ErrorType.CAPTCHA_DETECTED, "验证码拦截"),
        (ErrorType.NETWORK_ERROR, "网络错误"),
    ]
    
    for error_type, description in test_cases:
        print(f"\n[{error_type.value}] {description}")
        
        adjustments = get_meta_policy_adjustments(error_type, policy)
        
        if adjustments:
            # 显示第一个调整
            adj = adjustments[0]
            print(f"  主要调整: {adj['description']}")
            if 'computed_changes' in adj:
                print(f"  配置变更:")
                for path, value in list(adj['computed_changes'].items())[:2]:
                    print(f"    {path}: -> {value}")
        else:
            print(f"  无可用调整")
    
    print()


if __name__ == "__main__":
    """运行所有示例"""
    print("\n" + "="*60)
    print("ATIS 元策略使用示例")
    print("="*60 + "\n")
    
    # 运行示例
    example_3_list_all_rules()
    example_1_basic_meta_policy()
    example_2_auto_adjuster()
    example_4_max_attempts()
    example_5_different_errors()
    
    print("="*60)
    print("示例完成!")
    print("="*60)
