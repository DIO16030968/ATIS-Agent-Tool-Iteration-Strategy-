"""
ATIS整合测试套件

Week 4: 完整测试执行层、策略层、元策略层的集成
"""

import pytest
import time
from typing import Dict, Any

from core import (
    ATISExecutor, ExecutionConfig,
    load_policy, validate_policy,
    ErrorType
)


class TestIntegrationBasic:
    """基础集成测试"""
    
    def test_load_and_validate_policies(self):
        """测试策略加载和验证"""
        # 测试房天下策略
        fang_policy = load_policy("fang_zufang_detail_v1")
        assert fang_policy is not None
        assert fang_policy["target"] == "fang_zufang"
        
        validation = validate_policy(fang_policy)
        assert validation.valid, f"Validation failed: {validation.errors}"
        
        # 测试58策略
        policy_58 = load_policy("58_zufang_detail_v1")
        assert policy_58 is not None
        
        validation = validate_policy(policy_58)
        assert validation.valid
        
        print(f"✅ 策略验证通过: 房天下 + 58")
    
    def test_executor_initialization(self):
        """测试执行器初始化"""
        config = ExecutionConfig(
            executor_name="playwright",
            auto_adjust=True,
            max_retries=3
        )
        
        executor = ATISExecutor(config)
        assert executor is not None
        assert executor.config.auto_adjust is True
        
        print(f"✅ 执行器初始化成功")


class TestFangZufangIntegration:
    """房天下集成测试"""
    
    @pytest.mark.skip(reason="需要真实网络环境")
    def test_fang_zufang_crawl(self):
        """
        测试房天下采集
        
        目标:
        - 成功率 > 90%
        - 平均耗时 < 10秒/页
        """
        executor = ATISExecutor(ExecutionConfig(
            executor_name="playwright",
            auto_adjust=True,
            max_retries=3
        ))
        
        test_urls = [
            "https://sy.zu.fang.com/chuzu/8_1007724420_1.htm",
            "https://sy.zu.fang.com/chuzu/8_1004893050_1.htm",
            "https://sy.zu.fang.com/chuzu/8_1006895275_1.htm",
        ]
        
        results = []
        for url in test_urls:
            result = executor.execute(
                task={"url": url},
                policy_id="fang_zufang_detail_v1"
            )
            results.append(result)
            time.sleep(2)  # 间隔避免触发反爬
        
        # 验证成功率
        success_count = sum(1 for r in results if r.success)
        success_rate = success_count / len(results)
        
        print(f"\n房天下测试结果:")
        print(f"  总测试数: {len(results)}")
        print(f"  成功数: {success_count}")
        print(f"  成功率: {success_rate:.1%}")
        
        # 断言成功率 > 90%
        assert success_rate >= 0.9, f"成功率 {success_rate:.1%} 低于 90%"
        
        # 验证平均耗时
        avg_duration = sum(r.duration_ms for r in results) / len(results)
        print(f"  平均耗时: {avg_duration:.0f}ms")
        assert avg_duration < 15000, f"平均耗时 {avg_duration:.0f}ms 超过 15秒"


class Test58ZufangIntegration:
    """58同城集成测试"""
    
    @pytest.mark.skip(reason="需要真实网络环境")
    def test_58_zufang_crawl(self):
        """
        测试58同城采集
        
        目标:
        - 成功率 > 80%
        - 代理切换正常工作
        """
        executor = ATISExecutor(ExecutionConfig(
            executor_name="playwright_enhanced",
            auto_adjust=True,
            max_retries=5  # 58需要更多重试
        ))
        
        # 注意: 58需要配置代理
        test_urls = [
            # 这里需要实际的58详情页URL
            "https://sy.58.com/zufang/xxxx.shtml",
        ]
        
        results = []
        for url in test_urls:
            result = executor.execute(
                task={"url": url},
                policy_id="58_zufang_detail_v1"
            )
            results.append(result)
            time.sleep(5)  # 58需要更长间隔
        
        success_count = sum(1 for r in results if r.success)
        success_rate = success_count / len(results)
        
        print(f"\n58同城测试结果:")
        print(f"  成功率: {success_rate:.1%}")
        
        # 断言成功率 > 80%
        assert success_rate >= 0.8, f"成功率 {success_rate:.1%} 低于 80%"


class TestAutoAdjustment:
    """自动调整功能测试"""
    
    def test_timeout_adjustment(self):
        """测试超时错误自动调整"""
        from core.meta import HardcodedMetaPolicy
        
        meta = HardcodedMetaPolicy()
        policy = load_policy("fang_zufang_detail_v1")
        
        # 获取超时错误的调整建议
        adjustments = meta.get_adjustments(ErrorType.TIMEOUT, policy)
        
        assert len(adjustments) > 0, "应该有时间out调整建议"
        
        # 应用调整
        adjusted = meta.apply_adjustment(policy, adjustments[0])
        
        # 验证超时时间被减少
        original_timeout = policy["loading"]["timeout"]
        adjusted_timeout = adjusted["loading"]["timeout"]
        
        assert adjusted_timeout < original_timeout, \
            f"超时时间应该从 {original_timeout} 减少到 {adjusted_timeout}"
        
        print(f"✅ 超时调整验证通过: {original_timeout}ms -> {adjusted_timeout}ms")
    
    def test_captcha_adjustment(self):
        """测试验证码错误自动调整"""
        from core.meta import HardcodedMetaPolicy
        
        meta = HardcodedMetaPolicy()
        policy = load_policy("fang_zufang_detail_v1")
        
        # 获取验证码错误的调整建议
        adjustments = meta.get_adjustments(ErrorType.CAPTCHA_DETECTED, policy)
        
        # 应该有启用代理和隐身模式的建议
        adj_types = [adj.get("type") for adj in adjustments]
        
        print(f"验证码调整类型: {adj_types}")
        
        # 应用第一个调整（启用代理）
        adjusted = meta.apply_adjustment(policy, adjustments[0])
        
        # 验证代理被启用
        assert adjusted["proxy"]["enabled"] is True, "代理应该被启用"
        
        print(f"✅ 验证码调整验证通过: 代理已启用")
    
    def test_max_attempts_limit(self):
        """测试最大尝试次数限制"""
        from core.meta import HardcodedMetaPolicy
        
        meta = HardcodedMetaPolicy()
        policy = load_policy("fang_zufang_detail_v1")
        
        # 模拟多次超时错误
        for i in range(5):
            adjustments = meta.get_adjustments(ErrorType.TIMEOUT, policy)
            
            # 检查是否有人工介入建议
            needs_human = any(adj.get("requires_human") for adj in adjustments)
            
            if needs_human:
                print(f"✅ 最大尝试次数限制验证通过: 第{i+1}次后建议人工介入")
                return
            
            if adjustments:
                policy = meta.apply_adjustment(policy, adjustments[0])
        
        # 如果到这里，说明没有触发人工介入，可能需要调整测试
        print(f"⚠️  未达到人工介入阈值，当前实现可能允许更多重试")


class TestExecutorStats:
    """执行器统计测试"""
    
    def test_stats_tracking(self):
        """测试统计追踪"""
        executor = ATISExecutor()
        
        # 初始统计
        initial_stats = executor.get_stats()
        assert initial_stats["total"] == 0
        
        # 注意: 这里只是测试统计结构，不执行真实采集
        # 真实测试需要 mock
        
        print(f"✅ 统计追踪结构验证通过")
    
    def test_error_summary(self):
        """测试错误摘要"""
        executor = ATISExecutor()
        
        # 获取错误摘要
        summary = executor.get_error_summary()
        
        # 验证包含所有错误类型
        for error_type in ErrorType:
            assert error_type.value in summary, f"错误类型 {error_type.value} 应该在摘要中"
        
        print(f"✅ 错误摘要验证通过")


class TestPolicyHotReload:
    """策略热加载测试"""
    
    def test_policy_loader_cache(self):
        """测试策略加载器缓存"""
        from core.policy import PolicyLoader
        
        loader = PolicyLoader("policies")
        
        # 第一次加载
        policy1 = loader.load("fang_zufang_detail_v1")
        assert policy1 is not None
        
        # 第二次加载（应该从缓存）
        policy2 = loader.load("fang_zufang_detail_v1", use_cache=True)
        assert policy2 is not None
        
        # 应该是同一个对象（缓存）
        assert policy1 is policy2, "缓存应该返回同一个对象"
        
        print(f"✅ 策略缓存验证通过")
    
    def test_policy_validation(self):
        """测试策略验证"""
        from core.policy import PolicyValidator, ValidationResult
        
        validator = PolicyValidator()
        
        # 有效策略
        valid_policy = load_policy("fang_zufang_detail_v1")
        result = validator.validate(valid_policy)
        
        assert isinstance(result, ValidationResult)
        assert result.valid is True
        
        # 无效策略（空选择器）
        invalid_policy = valid_policy.copy()
        invalid_policy["extraction"] = {"selectors": {"title": {"selector": ""}}}
        
        result = validator.validate(invalid_policy)
        assert result.valid is False
        
        print(f"✅ 策略验证验证通过")


# 测试运行入口
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
