"""
ATIS - Agent Tool Iteration Strategy

让Agent在失败中学习，自动优化工具策略。
"""

from core.base import (
    BaseExecutor,
    ExecutionResult,
    ExecutionContext,
    Policy,
    ErrorType,
    ExecutorRegistry,
    execute_with_policy,
)

from core.client import ATISClient, quick_crawl, smart_crawl

from core.executors import (
    ScraplingExecutor,
    ScraplingStealthExecutor,
    PlaywrightExecutor,
    PlaywrightVisibleExecutor,
    EnhancedPlaywrightExecutor,
    ProxyConfig,
    Cookie,
)

from core.errors import (
    ErrorRecord,
    ErrorHandler,
    RetryManager,
)

from core.policy import (
    PolicyLoader,
    load_policy,
    load_all_policies,
    PolicyValidator,
    ValidationResult,
    validate_policy,
    is_policy_valid,
    get_fang_zufang_policy,
    get_58_zufang_policy,
    get_xiaohongshu_policy,
    get_policy_template,
    list_policy_templates,
    create_policy_from_template,
)

from core.meta import (
    AdjustmentType,
    HardcodedMetaPolicy,
    get_meta_policy_adjustments,
    apply_meta_policy,
    AdjustmentResult,
    PolicyAutoAdjuster,
    auto_adjust_policy,
)

from core.integrated_executor import (
    ExecutionConfig,
    ATISExecutor,
    atis_crawl,
)

__version__ = "0.1.0"

__all__ = [
    # 版本
    "__version__",
    
    # 基础组件
    "BaseExecutor",
    "ExecutionResult",
    "ExecutionContext",
    "Policy",
    "ErrorType",
    "ExecutorRegistry",
    "execute_with_policy",
    
    # 客户端
    "ATISClient",
    "quick_crawl",
    "smart_crawl",
    
    # 执行器
    "ScraplingExecutor",
    "ScraplingStealthExecutor",
    "PlaywrightExecutor",
    "PlaywrightVisibleExecutor",
    "EnhancedPlaywrightExecutor",
    "ProxyConfig",
    "Cookie",
    
    # 错误处理
    "ErrorRecord",
    "ErrorHandler",
    "RetryManager",
    
    # 策略层
    "PolicyLoader",
    "load_policy",
    "load_all_policies",
    "PolicyValidator",
    "ValidationResult",
    "validate_policy",
    "is_policy_valid",
    "get_fang_zufang_policy",
    "get_58_zufang_policy",
    "get_xiaohongshu_policy",
    "get_policy_template",
    "list_policy_templates",
    "create_policy_from_template",
    
    # 元策略层
    "AdjustmentType",
    "HardcodedMetaPolicy",
    "get_meta_policy_adjustments",
    "apply_meta_policy",
    "AdjustmentResult",
    "PolicyAutoAdjuster",
    "auto_adjust_policy",
    
    # 集成执行器
    "ExecutionConfig",
    "ATISExecutor",
    "atis_crawl",
]
