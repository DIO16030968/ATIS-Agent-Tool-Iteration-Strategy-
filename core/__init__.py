"""
ATIS核心模块

Agent Tool Iteration Strategy 核心组件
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
)

from core.executors.playwright_enhanced import (
    EnhancedPlaywrightExecutor,
    ProxyConfig,
    Cookie,
)

from core.errors import (
    ErrorRecord,
    ErrorHandler,
    RetryManager,
)

__version__ = "0.1.0"

__all__ = [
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
]
