"""
ATIS集成执行器

整合执行层、策略层、元策略层的完整执行流程
"""

import time
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass

from core.base import (
    BaseExecutor, ExecutionResult, ExecutionContext,
    Policy, ErrorType, ExecutorRegistry, execute_with_policy
)
from core.policy import PolicyLoader, load_policy, validate_policy
from core.meta import PolicyAutoAdjuster
from core.errors import ErrorHandler


@dataclass
class ExecutionConfig:
    """执行配置"""
    executor_name: str = "playwright"
    max_retries: int = 3
    auto_adjust: bool = True
    max_adjustments: int = 2
    save_errors: bool = True
    error_log_path: str = "/tmp/atis_errors.jsonl"


class ATISExecutor:
    """
    ATIS集成执行器
    
    整合三层架构的完整执行器：
    - 执行层：实际执行采集
    - 策略层：加载和应用策略
    - 元策略层：失败时自动调整
    """
    
    def __init__(self, config: Optional[ExecutionConfig] = None):
        self.config = config or ExecutionConfig()
        self.policy_loader = PolicyLoader()
        self.auto_adjuster = PolicyAutoAdjuster()
        self.error_handler = ErrorHandler(self.config.error_log_path)
        self._execution_stats = {
            "total": 0,
            "success": 0,
            "failed": 0,
            "adjusted": 0
        }
    
    def execute(
        self,
        task: Dict[str, Any],
        policy_id: Optional[str] = None,
        policy: Optional[Dict] = None,
        executor_name: Optional[str] = None
    ) -> ExecutionResult:
        """
        执行任务（完整流程）
        
        Args:
            task: 任务定义
            policy_id: 策略ID（从策略库加载）
            policy: 策略字典（直接使用）
            executor_name: 执行器名称（覆盖配置）
            
        Returns:
            ExecutionResult: 执行结果
        """
        # 1. 加载策略
        if policy_id:
            loaded_policy = self.policy_loader.load(policy_id)
            if not loaded_policy:
                return ExecutionResult(
                    success=False,
                    error_type=ErrorType.UNKNOWN,
                    error_message=f"Policy not found: {policy_id}"
                )
            policy = loaded_policy
        
        if not policy:
            return ExecutionResult(
                success=False,
                error_type=ErrorType.UNKNOWN,
                error_message="No policy provided"
            )
        
        # 验证策略
        validation = validate_policy(policy)
        if not validation.valid:
            return ExecutionResult(
                success=False,
                error_type=ErrorType.UNKNOWN,
                error_message=f"Invalid policy: {validation.errors[0]}"
            )
        
        # 2. 确定执行器
        executor = executor_name or self.config.executor_name
        
        # 3. 执行（带重试和自动调整）
        return self._execute_with_adjustment(task, policy, executor)
    
    def _execute_with_adjustment(
        self,
        task: Dict[str, Any],
        policy: Dict[str, Any],
        executor_name: str
    ) -> ExecutionResult:
        """
        执行并支持自动调整
        """
        current_policy = policy
        last_error_type = None
        
        for attempt in range(self.config.max_retries + 1):
            self._execution_stats["total"] += 1
            
            # 创建Policy对象
            policy_obj = Policy(
                id=current_policy.get("id", "unknown"),
                target=current_policy.get("target", "unknown"),
                config=current_policy
            )
            
            # 执行
            result = execute_with_policy(
                executor_name=executor_name,
                task=task,
                policy=policy_obj,
                max_retries=0  # 我们自己控制重试
            )
            
            if result.success:
                self._execution_stats["success"] += 1
                return result
            
            # 执行失败
            self._execution_stats["failed"] += 1
            last_error_type = result.error_type
            
            # 记录错误
            if self.config.save_errors:
                self.error_handler.handle(
                    error=Exception(result.error_message or "Unknown error"),
                    error_type=result.error_type or ErrorType.UNKNOWN,
                    context=result.context or ExecutionContext(
                        url=task.get("url", ""),
                        policy_id=policy_obj.id
                    )
                )
            
            # 检查是否还有重试机会
            if attempt < self.config.max_retries:
                # 尝试自动调整
                if self.config.auto_adjust and result.error_type:
                    adjustment_result = self.auto_adjuster.auto_adjust(
                        policy=current_policy,
                        error_type=result.error_type,
                        error_message=result.error_message or ""
                    )
                    
                    if adjustment_result.success:
                        current_policy = adjustment_result.adjusted_policy
                        self._execution_stats["adjusted"] += 1
                        
                        # 等待一段时间再重试
                        delay = 2 ** attempt
                        time.sleep(delay)
                        continue
            
            # 无法自动调整或达到最大重试次数
            break
        
        # 返回最终失败结果
        return result
    
    def execute_batch(
        self,
        tasks: List[Dict[str, Any]],
        policy_id: Optional[str] = None,
        policy: Optional[Dict] = None,
        max_workers: int = 3
    ) -> List[ExecutionResult]:
        """
        批量执行任务
        
        Args:
            tasks: 任务列表
            policy_id: 策略ID
            policy: 策略字典
            max_workers: 最大并发数
            
        Returns:
            执行结果列表
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(
                    self.execute,
                    task,
                    policy_id,
                    policy
                ): i
                for i, task in enumerate(tasks)
            }
            
            for future in as_completed(futures):
                idx = futures[future]
                try:
                    result = future.result()
                    results.append((idx, result))
                except Exception as e:
                    results.append((idx, ExecutionResult(
                        success=False,
                        error_type=ErrorType.UNKNOWN,
                        error_message=str(e)
                    )))
        
        # 按原始顺序排序
        results.sort(key=lambda x: x[0])
        return [r[1] for r in results]
    
    def get_stats(self) -> Dict[str, int]:
        """获取执行统计"""
        return self._execution_stats.copy()
    
    def reset_stats(self):
        """重置统计"""
        self._execution_stats = {
            "total": 0,
            "success": 0,
            "failed": 0,
            "adjusted": 0
        }
        self.auto_adjuster.clear_history()
    
    def get_error_summary(self) -> Dict[str, int]:
        """获取错误摘要"""
        return self.error_handler.get_error_stats()


# 便捷函数
def atis_crawl(
    url: str,
    policy_id: Optional[str] = None,
    policy: Optional[Dict] = None,
    selectors: Optional[Dict[str, str]] = None,
    auto_adjust: bool = True,
    **kwargs
) -> ExecutionResult:
    """
    便捷的ATIS采集函数
    
    Args:
        url: 目标URL
        policy_id: 策略ID（优先使用）
        policy: 策略字典
        selectors: 简单选择器（覆盖策略中的选择器）
        auto_adjust: 是否启用自动调整
        **kwargs: 其他参数
        
    Returns:
        ExecutionResult: 执行结果
        
    Example:
        # 使用策略ID
        result = atis_crawl(
            url="https://sy.zu.fang.com/...",
            policy_id="fang_zufang_detail_v1"
        )
        
        # 使用内联策略
        result = atis_crawl(
            url="https://example.com",
            selectors={"title": "h1", "price": ".price"},
            auto_adjust=True
        )
    """
    executor = ATISExecutor(ExecutionConfig(auto_adjust=auto_adjust))
    
    task = {"url": url}
    
    if selectors:
        task["selectors"] = selectors
    
    task.update(kwargs)
    
    return executor.execute(task, policy_id=policy_id, policy=policy)


# 导出
__all__ = [
    "ExecutionConfig",
    "ATISExecutor",
    "atis_crawl",
]
