"""
ATIS Phase 2 性能测试

测试各模块的性能指标
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import time
import statistics
import tempfile
from typing import List, Dict

from core.experience.library import ExperienceLibrary, ExecutionExperience
from core.experiment.ab_testing import ABTestFramework
from core.meta.yaml_meta_policy import MetaPolicyLoader
from core.policy.versioning import PolicyVersionManager
from core.base import ErrorType


class PerformanceBenchmark:
    """性能基准测试"""
    
    def __init__(self):
        self.results: Dict[str, Dict] = {}
    
    def benchmark(self, name: str, iterations: int = 100):
        """装饰器：基准测试"""
        def decorator(func):
            def wrapper(*args, **kwargs):
                times: List[float] = []
                
                for _ in range(iterations):
                    start = time.perf_counter()
                    result = func(*args, **kwargs)
                    end = time.perf_counter()
                    times.append((end - start) * 1000)  # 转换为毫秒
                
                self.results[name] = {
                    'iterations': iterations,
                    'total_ms': sum(times),
                    'avg_ms': statistics.mean(times),
                    'min_ms': min(times),
                    'max_ms': max(times),
                    'median_ms': statistics.median(times)
                }
                
                return result
            return wrapper
        return decorator
    
    def print_results(self):
        """打印测试结果"""
        print("\n" + "="*70)
        print("📊 ATIS Phase 2 性能测试结果")
        print("="*70)
        print(f"{'测试项目':<30} {'迭代':>8} {'平均(ms)':>10} {'最小':>8} {'最大':>8}")
        print("-"*70)
        
        for name, result in self.results.items():
            print(f"{name:<30} {result['iterations']:>8} "
                  f"{result['avg_ms']:>10.2f} {result['min_ms']:>8.2f} {result['max_ms']:>8.2f}")
        
        print("="*70)


class TestExperienceLibraryPerformance:
    """经验库性能测试"""
    
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        self.lib = ExperienceLibrary(
            db_path=f"{self.temp_dir}/perf_test.db"
        )
        self.benchmark = PerformanceBenchmark()
    
    def setup_data(self, count: int = 1000):
        """准备测试数据"""
        print(f"准备 {count} 条测试数据...")
        for i in range(count):
            exp = ExecutionExperience.from_execution_result(
                url=f"https://example.com/page_{i}",
                policy_id="perf_test",
                executor_name="playwright",
                success=i % 2 == 0,
                duration_ms=1000 + i % 1000
            )
            self.lib.add_experience(exp)
        print(f"✅ 数据准备完成")
    
    def test_add_experience_performance(self):
        """测试添加经验性能"""
        @self.benchmark.benchmark("经验库-添加经验", iterations=100)
        def add_exp():
            exp = ExecutionExperience.from_execution_result(
                url="https://example.com/perf",
                policy_id="perf_test",
                executor_name="playwright",
                success=True,
                duration_ms=1500
            )
            self.lib.add_experience(exp)
        
        add_exp()
    
    def test_get_recent_performance(self):
        """测试获取最近经验性能"""
        self.setup_data(1000)
        
        @self.benchmark.benchmark("经验库-获取最近20条", iterations=100)
        def get_recent():
            return self.lib.get_recent_experiences(limit=20)
        
        get_recent()
    
    def test_get_statistics_performance(self):
        """测试获取统计性能"""
        self.setup_data(1000)
        
        @self.benchmark.benchmark("经验库-获取统计", iterations=100)
        def get_stats():
            return self.lib.get_statistics("perf_test")
        
        get_stats()
    
    def test_query_by_error_type_performance(self):
        """测试按错误类型查询性能"""
        self.setup_data(1000)
        
        @self.benchmark.benchmark("经验库-按错误类型查询", iterations=50)
        def query_error():
            return self.lib.query_experiences(error_type="TIMEOUT")
        
        query_error()
    
    def run_all(self):
        """运行所有性能测试"""
        print("\n🧪 经验库性能测试")
        print("-" * 50)
        
        self.test_add_experience_performance()
        self.test_get_recent_performance()
        self.test_get_statistics_performance()
        self.test_query_by_error_type_performance()
        
        self.benchmark.print_results()


class TestABTestingPerformance:
    """A/B测试性能测试"""
    
    def __init__(self):
        self.framework = ABTestFramework()
        self.benchmark = PerformanceBenchmark()
        self.test_id = None
    
    def setup(self):
        """准备测试"""
        policy_a = {"id": "a", "name": "策略A"}
        policy_b = {"id": "b", "name": "策略B"}
        
        test = self.framework.create_test(
            name="性能测试",
            policy_a=policy_a,
            policy_b=policy_b
        )
        self.framework.start_test(test.id)
        self.test_id = test.id
    
    def test_select_variant_performance(self):
        """测试选择变体性能"""
        self.setup()
        
        @self.benchmark.benchmark("A/B测试-选择变体", iterations=1000)
        def select():
            return self.framework.select_variant()
        
        select()
    
    def test_record_result_performance(self):
        """测试记录结果性能"""
        self.setup()
        
        @self.benchmark.benchmark("A/B测试-记录结果", iterations=500)
        def record():
            self.framework.record_result('A', True, 1000)
        
        record()
    
    def test_get_report_performance(self):
        """测试生成报告性能"""
        self.setup()
        
        # 先记录一些数据
        for _ in range(100):
            self.framework.record_result('A', True, 1000)
        
        @self.benchmark.benchmark("A/B测试-生成报告", iterations=50)
        def get_report():
            return self.framework.get_test_report(self.test_id)
        
        get_report()
    
    def run_all(self):
        """运行所有性能测试"""
        print("\n🧪 A/B测试性能测试")
        print("-" * 50)
        
        self.test_select_variant_performance()
        self.test_record_result_performance()
        self.test_get_report_performance()
        
        self.benchmark.print_results()


class TestYAMLMetaPolicyPerformance:
    """YAML元策略性能测试"""
    
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        self.loader = MetaPolicyLoader(
            meta_policy_dir=self.temp_dir,
            enable_hot_reload=False
        )
        self.benchmark = PerformanceBenchmark()
    
    def test_get_rule_performance(self):
        """测试获取规则性能"""
        @self.benchmark.benchmark("元策略-获取规则", iterations=1000)
        def get_rule():
            return self.loader.get_rule(ErrorType.TIMEOUT)
        
        get_rule()
    
    def test_get_all_rules_performance(self):
        """测试获取所有规则性能"""
        @self.benchmark.benchmark("元策略-获取所有规则", iterations=100)
        def get_all():
            return self.loader.get_all_rules()
        
        get_all()
    
    def run_all(self):
        """运行所有性能测试"""
        print("\n🧪 YAML元策略性能测试")
        print("-" * 50)
        
        self.test_get_rule_performance()
        self.test_get_all_rules_performance()
        
        self.benchmark.print_results()


class TestPolicyVersioningPerformance:
    """策略版本管理性能测试"""
    
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        self.manager = PolicyVersionManager(
            versions_dir=self.temp_dir
        )
        self.benchmark = PerformanceBenchmark()
        
        # 准备版本
        self.policy = {"id": "perf_test", "version": "1.0.0"}
        for i in range(10):
            self.policy['version'] = f"1.{i}.0"
            self.manager.commit(self.policy, f"版本 {i}")
    
    def test_commit_performance(self):
        """测试提交版本性能"""
        policy = {"id": "new_perf", "version": "1.0.0"}
        
        @self.benchmark.benchmark("版本管理-提交版本", iterations=50)
        def commit():
            self.manager.commit(policy, "性能测试")
        
        commit()
    
    def test_get_history_performance(self):
        """测试获取历史性能"""
        @self.benchmark.benchmark("版本管理-获取历史", iterations=100)
        def get_history():
            return self.manager.get_history("perf_test")
        
        get_history()
    
    def test_get_version_performance(self):
        """测试获取特定版本性能"""
        versions = self.manager.get_history("perf_test")
        version_id = versions[0]['version_id']
        
        @self.benchmark.benchmark("版本管理-获取特定版本", iterations=200)
        def get_version():
            return self.manager.get_version(version_id)
        
        get_version()
    
    def run_all(self):
        """运行所有性能测试"""
        print("\n🧪 策略版本管理性能测试")
        print("-" * 50)
        
        self.test_commit_performance()
        self.test_get_history_performance()
        self.test_get_version_performance()
        
        self.benchmark.print_results()


def run_all_performance_tests():
    """运行所有性能测试"""
    print("\n" + "="*70)
    print("🚀 ATIS Phase 2 性能测试")
    print("="*70)
    
    # 经验库
    exp_perf = TestExperienceLibraryPerformance()
    exp_perf.run_all()
    
    # A/B测试
    ab_perf = TestABTestingPerformance()
    ab_perf.run_all()
    
    # YAML元策略
    meta_perf = TestYAMLMetaPolicyPerformance()
    meta_perf.run_all()
    
    # 版本管理
    version_perf = TestPolicyVersioningPerformance()
    version_perf.run_all()
    
    print("\n" + "="*70)
    print("✅ 所有性能测试完成！")
    print("="*70)


if __name__ == '__main__':
    run_all_performance_tests()
