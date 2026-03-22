"""
ATIS策略层模块

策略配置的管理：加载、验证、模板
"""

from core.policy.loader import PolicyLoader, load_policy, load_all_policies
from core.policy.validator import (
    PolicyValidator,
    ValidationResult,
    validate_policy,
    is_policy_valid,
)
from core.policy.templates import (
    get_fang_zufang_policy,
    get_58_zufang_policy,
    get_xiaohongshu_policy,
    get_policy_template,
    list_policy_templates,
    create_policy_from_template,
)

__all__ = [
    # 加载器
    "PolicyLoader",
    "load_policy",
    "load_all_policies",
    
    # 验证器
    "PolicyValidator",
    "ValidationResult",
    "validate_policy",
    "is_policy_valid",
    
    # 模板
    "get_fang_zufang_policy",
    "get_58_zufang_policy",
    "get_xiaohongshu_policy",
    "get_policy_template",
    "list_policy_templates",
    "create_policy_from_template",
]
