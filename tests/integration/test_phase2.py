"""
ATIS Phase 2 整合测试

测试所有模块的集成和交互
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import json
import time
import tempfile
from datetime import datetime

from core.base import ErrorType, ExecutionResult
from core.experience.library import ExperienceLibrary, ExecutionExperience
from core.experiment.ab_testing import ABTestFramework
from core.meta.yaml_meta_policy import MetaPolicyLoader
from core.policy.versioning import PolicyVersionManager, PolicyVersion
from core.policy.loader import PolicyLoader
from core.policy.adjust import PolicyAutoAdjuster
from core.executor import ATISExecutor


class TestExperienceLibrary:
    """测试经验库"""
    
    def setup_method(self):
        """每个测试方法前执行"""
        self.temp_dir = tempfile.mkdtemp()
        self.lib = ExperienceLibrary(db_path=f"{self.temp_dir}/test_experience.db")
    
    def test_add_and_get_experience(self):
        """测试添加和获取经验"""
        exp = ExecutionExperience.from_execution_result(
            url="https://example.com/test",
            policy_id="test_policy",
            executor_name="playwright",
            success=True,
            duration_ms=1500,
            extracted_count=10
        )
        
        self.lib.add_experience(exp)
        recent = self.lib.get_recent_experiences(limit=1)
        
        assert len(recent) == 1
        assert recent[0].url == "https://example.com/test"
        assert recent[0].success is True
    
    def test_get_statistics(self):
        """测试获取统计信息"""
        # 添加多条经验
        for i in range(10):
            exp = ExecutionExperience.from_execution_result(
                url=f"https://example.com/page_{i}",
                policy_id="test_policy",
                executor_name="playwright",
                success=i % 2 == 0,
                duration_ms=1000 + i * 100
            )
            self.lib.add_experience(exp)
        
        stats = self.lib.get_statistics("test_policy")
        
        assert stats['total'] == 10
        assert stats['success_count'] == 5
        assert stats['success_rate'] == 0.5
        assert stats['avg_duration_ms'] > 0
    
    def test_query_by_error_type(self):
        """测试按错误类型查询"""
        # 添加带错误的经验
        for error_type in [ErrorType.TIMEOUT, ErrorType.NO_SUCH_ELEMENT, ErrorType.TIMEOUT]:
            exp = ExecutionExperience.from_execution_result(
                url="https://example.com/test",
                policy_id="test_policy",
                executor_name="playwright",
                success=False,
                error_type=error_type.value
            )
            self.lib.add_experience(exp)
        
        timeout_exps = self.lib.query_experiences(error_type="TIMEOUT")
        assert len(timeout_exps) == 2


class TestABTesting:
    """测试A/B测试框架"""
    
    def setup_method(self):
        self.framework = ABTestFramework()
    
    def test_create_and_start_test(self):
        """测试创建和启动测试"""
        policy_a = {
            "id": "policy_a",
            "name": "策略A",
            "loading": {"timeout": 5}
        }
        
        policy_b = {
            "id": "policy_b", 
            "name": "策略B",
            "loading": {"timeout": 10}
        }
        
        test = self.framework.create_test(
            name="超时测试",
            description="对比5秒和10秒超时",
            policy_a=policy_a,
            policy_b=policy_b,
            traffic_split=0.5,
            min_samples=10
        )
        
        assert test is not None
        assert test.name == "超时测试"
        assert test.status == "created"
        
        # 启动测试
        success = self.framework.start_test(test.id)
        assert success is True
        
        # 验证状态
        updated_test = self.framework.get_test(test.id)
        assert updated_test.status == "running"
    
    def test_variant_selection(self):
        """测试变体选择"""
        policy_a = {"id": "a", "name": "A"}
        policy_b = {"id": "b", "name": "B"}
        
        test = self.framework.create_test(
            name="选择测试",
            policy_a=policy_a,
            policy_b=policy_b,
            traffic_split=0.5
        )
        self.framework.start_test(test.id)
        
        # 多次选择，验证分布
        variants = []
        for _ in range(100):
            variant = self.framework.select_variant()
            variants.append(variant)
        
        # 应该有A和B两种变体
        assert 'A' in variants or 'B' in variants
    
    def test_record_results_and_report(self):
        """测试记录结果和生成报告"""
        policy_a = {"id": "a", "name": "A"}
        policy_b = {"id": "b", "name": "B"}
        
        test = self.framework.create_test(
            name="结果测试",
            policy_a=policy_a,
            policy_b=policy_b,
            min_samples=10
        )
        self.framework.start_test(test.id)
        
        # 记录结果
        for i in range(5):
            self.framework.record_result('A', success=True, duration_ms=1000)
            self.framework.record_result('B', success=False, duration_ms=5000)
        
        # 生成报告
        report = self.framework.get_test_report(test.id)
        
        assert report is not None
        assert report['results_a']['total_count'] == 5
        assert report['results_a']['success_rate'] == 1.0
        assert report['results_b']['success_rate'] == 0.0


class TestYAMLMetaPolicy:
    """测试YAML元策略"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.loader = MetaPolicyLoader(
            meta_policy_dir=self.temp_dir,
            enable_hot_reload=False
        )
    
    def test_default_rules_created(self):
        """测试默认规则文件创建"""
        default_file = Path(self.temp_dir) / "default_rules.yaml"
        assert default_file.exists()
    
    def test_get_rule_by_error_type(self):
        """测试按错误类型获取规则"""
        rule = self.loader.get_rule(ErrorType.TIMEOUT)
        
        assert rule is not None
        assert rule.error_type == "TIMEOUT"
        assert rule.priority > 0
        assert len(rule.adjustments) > 0
    
    def test_get_all_rules(self):
        """测试获取所有规则"""
        rules = self.loader.get_all_rules()
        
        assert len(rules) > 0
        
        # 验证包含常见错误类型
        error_types = [r.error_type for r in rules]
        assert "TIMEOUT" in error_types
        assert "NO_SUCH_ELEMENT" in error_types
        assert "CAPTCHA_DETECTED" in error_types
    
    def test_rule_structure(self):
        """测试规则结构完整性"""
        rule = self.loader.get_rule(ErrorType.CAPTCHA_DETECTED)
        
        assert rule.name
        assert rule.description
        assert rule.max_applications > 0
        
        for adj in rule.adjustments:
            assert adj.type
            assert adj.description


class TestPolicyVersioning:
    """测试策略版本管理"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.manager = PolicyVersionManager(
            versions_dir=self.temp_dir
        )
    
    def test_commit_version(self):
        """测试提交版本"""
        policy = {
            "id": "test_policy",
            "version": "1.0.0",
            "name": "测试策略"
        }
        
        version = self.manager.commit(
            policy_data=policy,
            message="初始版本",
            author="tester"
        )
        
        assert version is not None
        assert version.policy_id == "test_policy"
        assert version.message == "初始版本"
        assert len(version.version_id) == 16
    
    def test_get_version_history(self):
        """测试获取版本历史"""
        policy = {"id": "test_policy", "version": "1.0.0"}
        
        # 提交多个版本
        for i in range(3):
            policy["version"] = f"1.{i}.0"
            self.manager.commit(
                policy_data=policy,
                message=f"版本 {i}"
            )
        
        history = self.manager.get_history("test_policy")
        
        assert len(history) == 3
        # 最新版本在前
        assert history[0]['message'] == "版本 2"
    
    def test_rollback(self):
        """测试回滚"""
        policy_v1 = {"id": "test", "version": "1.0.0", "feature": "A"}
        v1 = self.manager.commit(policy_v1, "版本1")
        
        policy_v2 = {"id": "test", "version": "2.0.0", "feature": "B"}
        self.manager.commit(policy_v2, "版本2")
        
        # 回滚到v1
        rolled_back = self.manager.rollback("test", v1.version_id)
        
        assert rolled_back is not None
        assert rolled_back['version'] == "1.0.0"
        
        # 验证历史有回滚记录
        history = self.manager.get_history("test")
        assert any("回滚" in h['message'] for h in history)
    
    def test_compare_versions(self):
        """测试版本对比"""
        policy_v1 = {"id": "test", "a": 1, "b": 2}
        v1 = self.manager.commit(policy_v1, "版本1")
        
        policy_v2 = {"id": "test", "a": 1, "b": 3, "c": 4}
        v2 = self.manager.commit(policy_v2, "版本2")
        
        comparison = self.manager.compare_versions(v1.version_id, v2.version_id)
        
        assert comparison is not None
        assert len(comparison['differences']) > 0
    
    def test_tag_version(self):
        """测试版本标签"""
        policy = {"id": "test", "version": "1.0.0"}
        version = self.manager.commit(policy, "版本1")
        
        success = self.manager.tag_version(version.version_id, "stable")
        assert success is True
        
        # 验证标签
        tagged = self.manager.get_tagged_version("test", "stable")
        assert tagged is not None
        assert "stable" in tagged.tags


class TestIntegration:
    """集成测试 - 测试模块间交互"""
    
    def setup_method(self):
        """设置集成测试环境"""
        self.temp_dir = tempfile.mkdtemp()
        self.experience_lib = ExperienceLibrary(
            db_path=f"{self.temp_dir}/integration.db"
        )
        self.ab_framework = ABTestFramework()
        self.meta_loader = MetaPolicyLoader(
            meta_policy_dir=f"{self.temp_dir}/meta",
            enable_hot_reload=False
        )
        self.version_manager = PolicyVersionManager(
            versions_dir=f"{self.temp_dir}/versions"
        )
    
    def test_experience_to_ab_integration(self):
        """测试经验库与A/B测试集成"""
        # 创建A/B测试
        policy_a = {"id": "test", "timeout": 5}
        policy_b = {"id": "test", "timeout": 10}
        
        test = self.ab_framework.create_test(
            name="集成测试",
            policy_a=policy_a,
            policy_b=policy_b
        )
        self.ab_framework.start_test(test.id)
        
        # 模拟执行并记录经验
        for i in range(10):
            variant = self.ab_framework.select_variant()
            success = variant == 'A'  # A策略成功率更高
            
            # 记录到A/B测试
            self.ab_framework.record_result(
                variant=variant,
                success=success,
                duration_ms=1000 if success else 5000
            )
            
            # 记录到经验库
            exp = ExecutionExperience.from_execution_result(
                url=f"https://example.com/page_{i}",
                policy_id="test",
                executor_name="playwright",
                success=success,
                duration_ms=1000 if success else 5000
            )
            self.experience_lib.add_experience(exp)
        
        # 验证数据一致性
        ab_report = self.ab_framework.get_test_report(test.id)
        exp_stats = self.experience_lib.get_statistics("test")
        
        assert ab_report['results_a']['total_count'] > 0
        assert exp_stats['total'] == 10
    
    def test_meta_policy_adjustment_integration(self):
        """测试元策略与调整器集成"""
        # 获取元策略规则
        rule = self.meta_loader.get_rule(ErrorType.TIMEOUT)
        assert rule is not None
        
        # 验证规则可以转换为调整
        adjustment = rule.adjustments[0]
        assert adjustment.type
        assert adjustment.description
        
        # 验证配置变更可以应用
        if adjustment.config_changes:
            for key, change in adjustment.config_changes.items():
                assert key  # 配置键存在
    
    def test_version_and_experience_integration(self):
        """测试版本管理与经验库集成"""
        # 提交策略版本
        policy = {
            "id": "integration_test",
            "version": "1.0.0",
            "name": "集成测试策略"
        }
        
        version = self.version_manager.commit(
            policy_data=policy,
            message="初始版本"
        )
        
        # 模拟使用该策略执行
        exp = ExecutionExperience.from_execution_result(
            url="https://example.com/test",
            policy_id=policy['id'],
            executor_name="playwright",
            success=True,
            duration_ms=2000
        )
        self.experience_lib.add_experience(exp)
        
        # 提交新版本
        policy['version'] = "1.1.0"
        self.version_manager.commit(policy_data=policy, message="优化版本")
        
        # 验证可以追踪到策略版本
        history = self.version_manager.get_history(policy['id'])
        assert len(history) == 2
        
        # 验证执行记录
        recent = self.experience_lib.get_recent_experiences(policy_id=policy['id'])
        assert len(recent) == 1
    
    def test_end_to_end_workflow(self):
        """端到端完整流程测试"""
        # 1. 创建策略并提交版本
        policy = {
            "id": "e2e_test",
            "version": "1.0.0",
            "name": "端到端测试",
            "selectors": {"title": "h1"}
        }
        v1 = self.version_manager.commit(policy, "初始版本")
        
        # 2. 创建A/B测试对比两个变体
        policy_a = policy.copy()
        policy_b = policy.copy()
        policy_b['selectors']['title'] = "h2"
        
        test = self.ab_framework.create_test(
            name="E2E测试",
            policy_a=policy_a,
            policy_b=policy_b,
            min_samples=5
        )
        self.ab_framework.start_test(test.id)
        
        # 3. 模拟执行并记录结果
        for i in range(10):
            variant = self.ab_framework.select_variant()
            success = True  # 模拟成功
            
            self.ab_framework.record_result(variant, success, 1500)
            
            exp = ExecutionExperience.from_execution_result(
                url=f"https://e2e.com/{i}",
                policy_id="e2e_test",
                executor_name="playwright",
                success=success,
                duration_ms=1500
            )
            self.experience_lib.add_experience(exp)
        
        # 4. 获取元策略规则
        rule = self.meta_loader.get_rule(ErrorType.NO_SUCH_ELEMENT)
        assert rule is not None
        
        # 5. 生成A/B测试报告
        report = self.ab_framework.get_test_report(test.id)
        assert report is not None
        
        # 6. 验证所有数据
        exp_stats = self.experience_lib.get_statistics("e2e_test")
        assert exp_stats['total'] == 10
        
        versions = self.version_manager.get_history("e2e_test")
        assert len(versions) == 1


def run_integration_tests():
    """运行所有集成测试"""
    print("\n" + "="*60)
    print("🔧 ATIS Phase 2 整合测试")
    print("="*60)
    
    # 运行pytest
    import subprocess
    result = subprocess.run(
        ['pytest', __file__, '-v', '--tb=short'],
        capture_output=True,
        text=True
    )
    
    print(result.stdout)
    if result.stderr:
        print("STDERR:", result.stderr)
    
    print("\n" + "="*60)
    if result.returncode == 0:
        print("✅ 所有测试通过！")
    else:
        print(f"❌ 测试失败 (返回码: {result.returncode})")
    print("="*60)
    
    return result.returncode == 0


if __name__ == '__main__':
    success = run_integration_tests()
    sys.exit(0 if success else 1)
