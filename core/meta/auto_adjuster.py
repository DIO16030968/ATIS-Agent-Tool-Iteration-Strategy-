"""
ATIS策略自动调整器

根据执行结果自动调整策略参数
"""

import time
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass

from core.base import ErrorType, ExecutionResult
from core.policy import PolicyValidator
from core.meta.hardcoded_rules import (
    HardcodedMetaPolicy, AdjustmentType, get_meta_policy_adjustments
)


@dataclass
class AdjustmentResult:
    """调整结果"""
    success: bool
    original_policy: Dict
    adjusted_policy: Dict
    adjustments_applied: List[Dict]
    adjustment_count: int
    message: str
    
    def to_dict(self) -> Dict:
        return {
            "success": self.success,
            "adjustment_count": self.adjustment_count,
            "message": self.message,
            "adjustments": [a.get("description", "") for a in self.adjustments_applied]
        }


class PolicyAutoAdjuster:
    """
    策略自动调整器
    
    根据失败情况自动调整策略参数
    支持历史记录限制，防止内存无限增长
    """
    
    def __init__(self, max_history: int = 100):
        """
        初始化
        
        Args:
            max_history: 内存中最多保留的调整历史条数（默认100）
        """
        self.meta_policy = HardcodedMetaPolicy()
        self.validator = PolicyValidator()
        self._max_history = max_history
        self._adjustment_history: List[Dict] = []
    
    def auto_adjust(
        self,
        policy: Dict,
        error_type: ErrorType,
        error_message: str = "",
        execution_context: Optional[Dict] = None
    ) -> AdjustmentResult:
        """
        自动调整策略
        
        Args:
            policy: 当前策略
            error_type: 错误类型
            error_message: 错误信息
            execution_context: 执行上下文
            
        Returns:
            AdjustmentResult: 调整结果
        """
        # 获取调整建议
        adjustments = self.meta_policy.get_adjustments(error_type, policy)
        
        if not adjustments:
            return AdjustmentResult(
                success=False,
                original_policy=policy,
                adjusted_policy=policy,
                adjustments_applied=[],
                adjustment_count=0,
                message=f"No adjustments available for error type: {error_type.value}"
            )
        
        # 过滤掉需要人工介入的调整
        auto_adjustments = [
            adj for adj in adjustments
            if not adj.get("requires_human", False)
        ]
        
        if not auto_adjustments:
            return AdjustmentResult(
                success=False,
                original_policy=policy,
                adjusted_policy=policy,
                adjustments_applied=adjustments,
                adjustment_count=0,
                message="All adjustments require human intervention"
            )
        
        # 应用调整
        adjusted_policy = policy.copy()
        applied_adjustments = []
        
        for adjustment in auto_adjustments:
            try:
                adjusted_policy = self._apply_single_adjustment(
                    adjusted_policy, adjustment
                )
                applied_adjustments.append(adjustment)
            except Exception as e:
                # 记录调整失败，继续尝试其他调整
                print(f"Failed to apply adjustment {adjustment.get('type')}: {e}")
                continue
        
        # 验证调整后的策略
        validation_result = self.validator.validate(adjusted_policy)
        if not validation_result.valid:
            # 验证失败，回退到原策略
            return AdjustmentResult(
                success=False,
                original_policy=policy,
                adjusted_policy=policy,
                adjustments_applied=applied_adjustments,
                adjustment_count=len(applied_adjustments),
                message=f"Adjusted policy validation failed: {validation_result.errors[0]}"
            )
        
        # 记录调整历史
        self._record_adjustment(
            policy, adjusted_policy, error_type, applied_adjustments
        )
        
        return AdjustmentResult(
            success=True,
            original_policy=policy,
            adjusted_policy=adjusted_policy,
            adjustments_applied=applied_adjustments,
            adjustment_count=len(applied_adjustments),
            message=f"Successfully applied {len(applied_adjustments)} adjustments"
        )
    
    def adjust_with_retry(
        self,
        policy: Dict,
        error_type: ErrorType,
        retry_func: Callable[[Dict], ExecutionResult],
        max_adjustments: int = 3
    ) -> ExecutionResult:
        """
        带自动调整的重试
        
        Args:
            policy: 初始策略
            error_type: 错误类型
            retry_func: 重试函数（接收策略，返回执行结果）
            max_adjustments: 最大调整次数
            
        Returns:
            ExecutionResult: 最终执行结果
        """
        current_policy = policy
        
        for attempt in range(max_adjustments + 1):
            # 尝试执行
            result = retry_func(current_policy)
            
            if result.success:
                return result
            
            # 如果还有调整机会
            if attempt < max_adjustments:
                # 自动调整策略
                adjustment_result = self.auto_adjust(
                    current_policy,
                    error_type,
                    result.error_message or "",
                    result.context.to_dict() if result.context else None
                )
                
                if adjustment_result.success:
                    current_policy = adjustment_result.adjusted_policy
                    # 等待一段时间再重试
                    time.sleep(2 ** attempt)
                else:
                    # 无法自动调整，返回失败结果
                    return result
            else:
                # 达到最大调整次数
                return result
        
        # 不应该到达这里
        return ExecutionResult(
            success=False,
            error_type=ErrorType.UNKNOWN,
            error_message="Max adjustments reached"
        )
    
    def get_adjustment_history(self) -> List[Dict]:
        """获取调整历史"""
        return self._adjustment_history.copy()
    
    def clear_history(self):
        """清空调整历史"""
        self._adjustment_history.clear()
        self.meta_policy.reset_counter()
    
    def _apply_single_adjustment(self, policy: Dict, adjustment: Dict) -> Dict:
        """应用单个调整"""
        adj_type = adjustment.get("type")
        
        if "computed_changes" in adjustment:
            # 使用预计算的变更
            changes = adjustment["computed_changes"]
            new_policy = policy.copy()
            
            for path, value in changes.items():
                self._set_nested_value(new_policy, path, value)
            
            return new_policy
        
        elif "action" in adjustment:
            # 特殊动作处理
            action = adjustment["action"]
            return self._handle_special_action(policy, action, adjustment)
        
        else:
            # 直接返回原策略（无变更）
            return policy
    
    def _handle_special_action(
        self,
        policy: Dict,
        action: str,
        adjustment: Dict
    ) -> Dict:
        """处理特殊动作"""
        new_policy = policy.copy()
        
        if action == "rotate_to_next_fallback":
            # 轮换到下一个备用选择器
            extraction = new_policy.get("extraction", {})
            selectors = extraction.get("selectors", {})
            
            for field, config in selectors.items():
                if isinstance(config, dict):
                    fallback = config.get("fallback", [])
                    if fallback:
                        # 将第一个备用选择器移到主选择器
                        current_selector = config.get("selector", "")
                        new_selector = fallback[0]
                        new_fallback = fallback[1:] + [current_selector]
                        
                        config["selector"] = new_selector
                        config["fallback"] = new_fallback
        
        elif action == "rotate_proxy":
            # 标记需要更换代理
            proxy = new_policy.get("proxy", {})
            proxy["_rotate_requested"] = True
            proxy["_rotation_timestamp"] = time.time()
        
        elif action == "use_more_generic_selectors":
            # 尝试更通用的选择器
            extraction = new_policy.get("extraction", {})
            selectors = extraction.get("selectors", {})
            
            for field, config in selectors.items():
                if isinstance(config, dict):
                    selector = config.get("selector", "")
                    # 简化选择器（去掉部分限制）
                    # 例如：div.container span.price -> span.price
                    simplified = self._simplify_selector(selector)
                    if simplified != selector:
                        config["selector"] = simplified
                        config["_original_selector"] = selector
        
        return new_policy
    
    def _simplify_selector(self, selector: str) -> str:
        """简化CSS选择器"""
        # 这是一个简化的实现，实际可能需要更复杂的逻辑
        parts = selector.split()
        if len(parts) > 1:
            # 返回最后两部分
            return " ".join(parts[-2:])
        return selector
    
    def _set_nested_value(self, obj: Dict, path: str, value: Any):
        """设置嵌套字典的值"""
        keys = path.split(".")
        current = obj
        
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value
    
    def _record_adjustment(
        self,
        original: Dict,
        adjusted: Dict,
        error_type: ErrorType,
        adjustments: List[Dict]
    ):
        """记录调整历史（带限制，防止内存无限增长）"""
        self._adjustment_history.append({
            "timestamp": time.time(),
            "error_type": error_type.value,
            "original_policy_id": original.get("id"),
            "adjusted_policy_id": adjusted.get("id"),
            "adjustment_count": len(adjustments),
            "adjustment_types": [a.get("type") for a in adjustments]
        })
        
        # 限制历史记录数量，防止内存无限增长
        if len(self._adjustment_history) > self._max_history:
            # 保留最近的历史，删除旧的
            self._adjustment_history = self._adjustment_history[-self._max_history:]


# 便捷函数
def auto_adjust_policy(
    policy: Dict,
    error_type: ErrorType,
    error_message: str = ""
) -> AdjustmentResult:
    """
    自动调整策略（便捷函数）
    
    Args:
        policy: 当前策略
        error_type: 错误类型
        error_message: 错误信息
        
    Returns:
        AdjustmentResult: 调整结果
    """
    adjuster = PolicyAutoAdjuster()
    return adjuster.auto_adjust(policy, error_type, error_message)


# 导出
__all__ = [
    "AdjustmentResult",
    "PolicyAutoAdjuster",
    "auto_adjust_policy",
]
