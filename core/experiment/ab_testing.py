"""
ATIS A/B测试框架

支持策略的并行对比测试，科学评估策略效果
"""

import random
import time
import json
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum


class TestStatus(str, Enum):
    """测试状态"""
    PENDING = "pending"      # 待开始
    RUNNING = "running"      # 进行中
    PAUSED = "paused"        # 暂停
    COMPLETED = "completed"  # 完成
    CANCELLED = "cancelled"  # 取消


@dataclass
class ABTestResult:
    """A/B测试结果"""
    variant: str           # A或B
    total_runs: int = 0
    success_count: int = 0
    failure_count: int = 0
    avg_duration: float = 0.0
    avg_retries: float = 0.0
    error_distribution: Dict[str, int] = field(default_factory=dict)
    
    @property
    def success_rate(self) -> float:
        return self.success_count / self.total_runs if self.total_runs > 0 else 0
    
    def to_dict(self) -> Dict:
        return {
            'variant': self.variant,
            'total_runs': self.total_runs,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'success_rate': self.success_rate,
            'avg_duration': self.avg_duration,
            'avg_retries': self.avg_retries,
            'error_distribution': self.error_distribution
        }


@dataclass
class ABTest:
    """A/B测试定义"""
    id: str
    name: str
    description: str
    policy_a: Dict           # 策略A
    policy_b: Dict           # 策略B
    traffic_split: float     # B策略流量占比 (0.0-1.0)
    min_samples: int         # 最小样本数
    max_samples: int         # 最大样本数
    created_at: str
    status: TestStatus = TestStatus.PENDING
    results_a: ABTestResult = field(default_factory=lambda: ABTestResult("A"))
    results_b: ABTestResult = field(default_factory=lambda: ABTestResult("B"))
    completed_at: Optional[str] = None
    winner: Optional[str] = None  # A, B, 或 tie
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'policy_a_id': self.policy_a.get('id'),
            'policy_b_id': self.policy_b.get('id'),
            'traffic_split': self.traffic_split,
            'min_samples': self.min_samples,
            'max_samples': self.max_samples,
            'created_at': self.created_at,
            'status': self.status.value,
            'results_a': self.results_a.to_dict(),
            'results_b': self.results_b.to_dict(),
            'completed_at': self.completed_at,
            'winner': self.winner
        }


class ABTestFramework:
    """
    A/B测试框架
    
    管理A/B测试的创建、执行和结果分析
    """
    
    def __init__(self):
        self._tests: Dict[str, ABTest] = {}
        self._current_test: Optional[ABTest] = None
    
    def create_test(
        self,
        name: str,
        description: str,
        policy_a: Dict,
        policy_b: Dict,
        traffic_split: float = 0.5,
        min_samples: int = 10,
        max_samples: int = 100
    ) -> ABTest:
        """
        创建A/B测试
        
        Args:
            name: 测试名称
            description: 测试描述
            policy_a: 策略A（基准）
            policy_b: 策略B（对照）
            traffic_split: B策略流量占比（0.0-1.0）
            min_samples: 最小样本数
            max_samples: 最大样本数
        """
        test_id = f"ab_{int(time.time())}_{random.randint(1000, 9999)}"
        
        test = ABTest(
            id=test_id,
            name=name,
            description=description,
            policy_a=policy_a,
            policy_b=policy_b,
            traffic_split=traffic_split,
            min_samples=min_samples,
            max_samples=max_samples,
            created_at=datetime.now().isoformat()
        )
        
        self._tests[test_id] = test
        return test
    
    def start_test(self, test_id: str) -> bool:
        """开始测试"""
        if test_id not in self._tests:
            return False
        
        test = self._tests[test_id]
        test.status = TestStatus.RUNNING
        self._current_test = test
        
        print(f"🧪 A/B测试开始: {test.name}")
        print(f"   策略A: {test.policy_a.get('id')}")
        print(f"   策略B: {test.policy_b.get('id')}")
        print(f"   B策略流量: {test.traffic_split*100:.0f}%")
        print(f"   目标样本: {test.min_samples}-{test.max_samples}")
        
        return True
    
    def select_variant(self, test_id: Optional[str] = None) -> Optional[str]:
        """
        选择测试变体
        
        Returns:
            'A', 'B', 或 None（测试未激活）
        """
        test = self._current_test
        if test_id:
            test = self._tests.get(test_id)
        
        if not test or test.status != TestStatus.RUNNING:
            return None
        
        # 检查是否已达到最大样本数
        total_samples = test.results_a.total_runs + test.results_b.total_runs
        if total_samples >= test.max_samples:
            self._complete_test(test)
            return None
        
        # 按流量分配选择
        if random.random() < test.traffic_split:
            return 'B'
        return 'A'
    
    def record_result(
        self,
        variant: str,
        success: bool,
        duration_ms: float,
        retries: int = 0,
        error_type: Optional[str] = None
    ):
        """记录测试结果"""
        if not self._current_test or self._current_test.status != TestStatus.RUNNING:
            return
        
        test = self._current_test
        result = test.results_a if variant == 'A' else test.results_b
        
        # 更新统计
        result.total_runs += 1
        if success:
            result.success_count += 1
        else:
            result.failure_count += 1
            # 记录错误分布
            if error_type:
                result.error_distribution[error_type] = \
                    result.error_distribution.get(error_type, 0) + 1
        
        # 更新平均值（增量计算）
        n = result.total_runs
        result.avg_duration = (result.avg_duration * (n - 1) + duration_ms) / n
        result.avg_retries = (result.avg_retries * (n - 1) + retries) / n
        
        # 检查是否完成
        self._check_completion()
    
    def _check_completion(self):
        """检查测试是否完成"""
        if not self._current_test:
            return
        
        test = self._current_test
        total = test.results_a.total_runs + test.results_b.total_runs
        
        # 检查最小样本数
        if total >= test.min_samples:
            # 进行统计显著性检验（简化版）
            if self._is_statistically_significant(test):
                self._complete_test(test)
    
    def _is_statistically_significant(self, test: ABTest) -> bool:
        """检查是否统计显著（简化版，使用成功率差异）"""
        rate_a = test.results_a.success_rate
        rate_b = test.results_b.success_rate
        
        # 如果成功率差异 > 20%，认为显著
        if abs(rate_a - rate_b) > 0.2:
            return True
        
        # 如果达到最大样本数
        total = test.results_a.total_runs + test.results_b.total_runs
        if total >= test.max_samples:
            return True
        
        return False
    
    def _complete_test(self, test: ABTest):
        """完成测试"""
        test.status = TestStatus.COMPLETED
        test.completed_at = datetime.now().isoformat()
        
        # 确定获胜者
        rate_a = test.results_a.success_rate
        rate_b = test.results_b.success_rate
        
        if abs(rate_a - rate_b) < 0.05:  # 差异小于5%，平局
            test.winner = "tie"
        elif rate_b > rate_a:
            test.winner = "B"
        else:
            test.winner = "A"
        
        print(f"\n✅ A/B测试完成: {test.name}")
        print(f"   总样本: {test.results_a.total_runs + test.results_b.total_runs}")
        print(f"   策略A成功率: {rate_a:.1%}")
        print(f"   策略B成功率: {rate_b:.1%}")
        print(f"   获胜者: {test.winner}")
    
    def get_test_report(self, test_id: str) -> Optional[Dict]:
        """获取测试报告"""
        if test_id not in self._tests:
            return None
        
        test = self._tests[test_id]
        return test.to_dict()
    
    def pause_test(self, test_id: str) -> bool:
        """暂停测试"""
        if test_id not in self._tests:
            return False
        
        self._tests[test_id].status = TestStatus.PAUSED
        if self._current_test and self._current_test.id == test_id:
            self._current_test = None
        
        return True
    
    def resume_test(self, test_id: str) -> bool:
        """恢复测试"""
        if test_id not in self._tests:
            return False
        
        test = self._tests[test_id]
        test.status = TestStatus.RUNNING
        self._current_test = test
        
        return True
    
    def cancel_test(self, test_id: str) -> bool:
        """取消测试"""
        if test_id not in self._tests:
            return False
        
        self._tests[test_id].status = TestStatus.CANCELLED
        if self._current_test and self._current_test.id == test_id:
            self._current_test = None
        
        return True
    
    def list_tests(self) -> List[Dict]:
        """列出所有测试"""
        return [test.to_dict() for test in self._tests.values()]
    
    def get_current_test(self) -> Optional[ABTest]:
        """获取当前运行的测试"""
        return self._current_test


# 便捷函数
def quick_ab_test(
    policy_a: Dict,
    policy_b: Dict,
    name: str = "Quick AB Test",
    samples: int = 20
) -> ABTest:
    """快速创建A/B测试"""
    framework = ABTestFramework()
    
    test = framework.create_test(
        name=name,
        description=f"快速对比 {policy_a.get('id')} vs {policy_b.get('id')}",
        policy_a=policy_a,
        policy_b=policy_b,
        traffic_split=0.5,
        min_samples=samples,
        max_samples=samples * 2
    )
    
    return test


# 导出
__all__ = [
    'ABTestFramework',
    'ABTest',
    'ABTestResult',
    'TestStatus',
    'quick_ab_test',
]
