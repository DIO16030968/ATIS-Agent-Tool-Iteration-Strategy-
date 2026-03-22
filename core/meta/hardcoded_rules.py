"""
ATIS硬编码元策略规则

Phase 1: 简单规则驱动的策略调整
"""

from typing import Any, Dict, List, Optional
from enum import Enum

from core.base import ErrorType
from schemas.policy import PolicySchema


class AdjustmentType(str, Enum):
    """调整类型"""
    REDUCE_TIMEOUT = "reduce_timeout"
    SWITCH_WAIT_STRATEGY = "switch_wait_strategy"
    TRY_BACKUP_SELECTORS = "try_backup_selectors"
    INCREASE_DELAY = "increase_delay"
    ENABLE_PROXY = "enable_proxy"
    SWITCH_PROXY = "switch_proxy"
    ENABLE_STEALTH = "enable_stealth"
    ADJUST_SELECTOR = "adjust_selector"
    ESCALATE_TO_HUMAN = "escalate_to_human"
    SKIP_TASK = "skip_task"


# 硬编码规则库
HARDCODED_META_RULES = {
    ErrorType.TIMEOUT: {
        "name": "超时错误处理",
        "description": "页面加载超时，尝试减少等待时间或更换等待策略",
        "priority": 100,  # 优先级，数字越大越优先
        "max_applications": 3,  # 最大应用次数
        "adjustments": [
            {
                "type": AdjustmentType.REDUCE_TIMEOUT,
                "description": "减少超时时间",
                "config_changes": {
                    "loading.timeout": lambda current: int(current * 0.7)  # 减少到70%
                }
            },
            {
                "type": AdjustmentType.SWITCH_WAIT_STRATEGY,
                "description": "更换等待策略",
                "config_changes": {
                    "loading.wait_strategy": {
                        "networkidle": "domcontentloaded",
                        "domcontentloaded": "commit",
                        "commit": "load"
                    }
                }
            }
        ]
    },
    
    ErrorType.NO_SUCH_ELEMENT: {
        "name": "元素未找到处理",
        "description": "选择器无法找到元素，尝试备用选择器或等待",
        "priority": 90,
        "max_applications": 3,
        "adjustments": [
            {
                "type": AdjustmentType.TRY_BACKUP_SELECTORS,
                "description": "使用备用选择器",
                "action": "rotate_to_next_fallback"
            },
            {
                "type": AdjustmentType.INCREASE_DELAY,
                "description": "增加等待时间让页面渲染",
                "config_changes": {
                    "timing.after_action": lambda current: current + 1.0
                }
            }
        ]
    },
    
    ErrorType.CAPTCHA_DETECTED: {
        "name": "验证码拦截处理",
        "description": "检测到验证码或反爬拦截，启用反检测措施",
        "priority": 200,  # 最高优先级
        "max_applications": 1,
        "adjustments": [
            {
                "type": AdjustmentType.ENABLE_PROXY,
                "description": "启用代理IP",
                "config_changes": {
                    "proxy.enabled": True
                }
            },
            {
                "type": AdjustmentType.ENABLE_STEALTH,
                "description": "启用隐身模式",
                "config_changes": {
                    "anti_detection.stealth": True,
                    "anti_detection.random_viewport": True
                }
            },
            {
                "type": AdjustmentType.INCREASE_DELAY,
                "description": "大幅增加停留时间",
                "config_changes": {
                    "timing.stay_time": [5, 10],
                    "timing.between_pages": [8, 15]
                }
            },
            {
                "type": AdjustmentType.ESCALATE_TO_HUMAN,
                "description": "上报人工处理",
                "requires_human": True
            }
        ]
    },
    
    ErrorType.NETWORK_ERROR: {
        "name": "网络错误处理",
        "description": "网络连接问题，重试或更换代理",
        "priority": 80,
        "max_applications": 3,
        "adjustments": [
            {
                "type": AdjustmentType.SWITCH_PROXY,
                "description": "更换代理IP",
                "action": "rotate_proxy"
            },
            {
                "type": AdjustmentType.INCREASE_DELAY,
                "description": "等待网络恢复",
                "config_changes": {
                    "timing.between_pages": [10, 20]
                }
            }
        ]
    },
    
    ErrorType.PROXY_BLOCKED: {
        "name": "代理被封处理",
        "description": "当前代理IP被封，需要更换",
        "priority": 150,
        "max_applications": 2,
        "adjustments": [
            {
                "type": AdjustmentType.SWITCH_PROXY,
                "description": "立即更换代理",
                "action": "rotate_proxy_immediately"
            },
            {
                "type": AdjustmentType.INCREASE_DELAY,
                "description": "增加间隔避免连续被封",
                "config_changes": {
                    "timing.between_pages": [15, 30]
                }
            }
        ]
    },
    
    ErrorType.DATA_EMPTY: {
        "name": "数据为空处理",
        "description": "提取的数据为空，可能选择器失效或页面结构变化",
        "priority": 70,
        "max_applications": 2,
        "adjustments": [
            {
                "type": AdjustmentType.INCREASE_DELAY,
                "description": "等待数据加载",
                "config_changes": {
                    "timing.after_action": 3.0
                }
            },
            {
                "type": AdjustmentType.SWITCH_WAIT_STRATEGY,
                "description": "等待更完整的页面加载",
                "config_changes": {
                    "loading.wait_strategy": "networkidle"
                }
            }
        ]
    },
    
    ErrorType.UNEXPECTED_STRUCTURE: {
        "name": "页面结构异常处理",
        "description": "页面结构与预期不符",
        "priority": 60,
        "max_applications": 2,
        "adjustments": [
            {
                "type": AdjustmentType.ADJUST_SELECTOR,
                "description": "尝试更通用的选择器",
                "action": "use_more_generic_selectors"
            },
            {
                "type": AdjustmentType.ESCALATE_TO_HUMAN,
                "description": "页面结构变化可能需要人工更新策略",
                "requires_human": True
            }
        ]
    }
}


class HardcodedMetaPolicy:
    """
    硬编码元策略引擎
    
    根据失败类型应用预定义的规则
    """
    
    def __init__(self):
        self.rules = HARDCODED_META_RULES
        self._application_count: Dict[str, int] = {}  # 记录规则应用次数
    
    def get_rule(self, error_type: ErrorType) -> Optional[Dict]:
        """
        获取错误类型对应的规则
        
        Args:
            error_type: 错误类型
            
        Returns:
            规则字典，如果不存在返回None
        """
        return self.rules.get(error_type)
    
    def get_adjustments(self, error_type: ErrorType, policy: Dict) -> List[Dict]:
        """
        获取调整建议
        
        Args:
            error_type: 错误类型
            policy: 当前策略
            
        Returns:
            调整建议列表
        """
        rule = self.get_rule(error_type)
        if not rule:
            return []
        
        # 检查是否超过最大应用次数
        rule_key = f"{error_type.value}"
        current_count = self._application_count.get(rule_key, 0)
        max_applications = rule.get("max_applications", 1)
        
        if current_count >= max_applications:
            return [{
                "type": AdjustmentType.ESCALATE_TO_HUMAN,
                "description": f"规则已达到最大应用次数({max_applications})，需要人工处理",
                "requires_human": True
            }]
        
        # 增加应用计数
        self._application_count[rule_key] = current_count + 1
        
        # 返回调整建议
        adjustments = rule.get("adjustments", [])
        
        # 计算实际的配置变更
        result = []
        for adj in adjustments:
            adj_result = adj.copy()
            
            # 如果有配置变更，计算新值
            if "config_changes" in adj:
                changes = adj["config_changes"]
                computed_changes = self._compute_config_changes(changes, policy)
                adj_result["computed_changes"] = computed_changes
            
            result.append(adj_result)
        
        return result
    
    def apply_adjustment(self, policy: Dict, adjustment: Dict) -> Dict:
        """
        应用调整到策略
        
        Args:
            policy: 原策略
            adjustment: 调整建议
            
        Returns:
            调整后的策略
        """
        new_policy = policy.copy()
        
        # 获取计算后的配置变更
        changes = adjustment.get("computed_changes", {})
        
        for path, new_value in changes.items():
            self._set_nested_value(new_policy, path, new_value)
        
        return new_policy
    
    def should_escalate_to_human(self, error_type: ErrorType, attempt: int) -> bool:
        """
        判断是否应该上报人工
        
        Args:
            error_type: 错误类型
            attempt: 当前尝试次数
            
        Returns:
            是否应该上报
        """
        rule = self.get_rule(error_type)
        if not rule:
            return attempt >= 3  # 默认3次后上报
        
        max_applications = rule.get("max_applications", 3)
        return attempt >= max_applications
    
    def reset_counter(self, error_type: Optional[ErrorType] = None):
        """
        重置应用计数器
        
        Args:
            error_type: 指定错误类型，None表示重置所有
        """
        if error_type:
            rule_key = f"{error_type.value}"
            if rule_key in self._application_count:
                del self._application_count[rule_key]
        else:
            self._application_count.clear()
    
    def _compute_config_changes(self, changes: Dict, policy: Dict) -> Dict:
        """计算配置变更的实际值"""
        result = {}
        
        for path, change_def in changes.items():
            if callable(change_def):
                # 如果是函数，应用函数计算新值
                current_value = self._get_nested_value(policy, path)
                try:
                    new_value = change_def(current_value)
                    result[path] = new_value
                except:
                    result[path] = current_value
            
            elif isinstance(change_def, dict):
                # 如果是映射表，根据当前值查找新值
                current_value = self._get_nested_value(policy, path)
                if current_value in change_def:
                    result[path] = change_def[current_value]
                else:
                    # 使用默认值（映射表的最后一个值）
                    result[path] = list(change_def.values())[-1]
            
            else:
                # 直接赋值
                result[path] = change_def
        
        return result
    
    def _get_nested_value(self, obj: Dict, path: str) -> Any:
        """获取嵌套字典的值"""
        keys = path.split(".")
        current = obj
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        
        return current
    
    def _set_nested_value(self, obj: Dict, path: str, value: Any):
        """设置嵌套字典的值"""
        keys = path.split(".")
        current = obj
        
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value


# 便捷函数
def get_meta_policy_adjustments(
    error_type: ErrorType,
    policy: Dict,
    meta_policy: Optional[HardcodedMetaPolicy] = None
) -> List[Dict]:
    """
    获取元策略调整建议
    
    Args:
        error_type: 错误类型
        policy: 当前策略
        meta_policy: 元策略实例（可选）
        
    Returns:
        调整建议列表
    """
    if meta_policy is None:
        meta_policy = HardcodedMetaPolicy()
    
    return meta_policy.get_adjustments(error_type, policy)


def apply_meta_policy(
    error_type: ErrorType,
    policy: Dict,
    meta_policy: Optional[HardcodedMetaPolicy] = None
) -> Dict:
    """
    应用元策略调整
    
    Args:
        error_type: 错误类型
        policy: 当前策略
        meta_policy: 元策略实例（可选）
        
    Returns:
        调整后的策略
    """
    if meta_policy is None:
        meta_policy = HardcodedMetaPolicy()
    
    adjustments = meta_policy.get_adjustments(error_type, policy)
    
    if not adjustments:
        return policy
    
    # 应用第一个调整（最高优先级）
    return meta_policy.apply_adjustment(policy, adjustments[0])


# 导出
__all__ = [
    "AdjustmentType",
    "HARDCODED_META_RULES",
    "HardcodedMetaPolicy",
    "get_meta_policy_adjustments",
    "apply_meta_policy",
]
