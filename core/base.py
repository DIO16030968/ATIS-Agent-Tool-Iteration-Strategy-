"""
ATIS - Agent Tool Iteration Strategy
核心执行层基础模块
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
from enum import Enum
import time
from datetime import datetime


class ErrorType(Enum):
    """错误类型枚举"""
    TIMEOUT = "timeout"
    NO_SUCH_ELEMENT = "no_such_element"
    CAPTCHA_DETECTED = "captcha"
    PROXY_BLOCKED = "proxy_blocked"
    DATA_EMPTY = "data_empty"
    UNEXPECTED_STRUCTURE = "unexpected_structure"
    NETWORK_ERROR = "network_error"
    UNKNOWN = "unknown"


@dataclass
class ExecutionContext:
    """执行上下文"""
    url: str
    policy_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    """执行结果"""
    success: bool
    data: Optional[Any] = None
    error_type: Optional[ErrorType] = None
    error_message: Optional[str] = None
    duration_ms: float = 0.0
    context: Optional[ExecutionContext] = None
    retries: int = 0
    
    def to_dict(self) -> Dict:
        return {
            "success": self.success,
            "data": self.data,
            "error_type": self.error_type.value if self.error_type else None,
            "error_message": self.error_message,
            "duration_ms": self.duration_ms,
            "retries": self.retries,
        }


@dataclass
class Policy:
    """策略配置数据类"""
    id: str
    target: str
    version: str = "1.0"
    config: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def from_dict(cls, data: Dict) -> "Policy":
        return cls(
            id=data.get("id", ""),
            target=data.get("target", ""),
            version=data.get("version", "1.0"),
            config=data.get("config", {})
        )


class BaseExecutor(ABC):
    """
    执行器抽象基类
    
    所有具体执行器（Scrapling、Playwright等）必须实现此接口
    """
    
    def __init__(self, name: str):
        self.name = name
        self._stats = {
            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,
        }
    
    @abstractmethod
    def execute(self, task: Dict[str, Any], policy: Policy) -> ExecutionResult:
        """
        执行任务的抽象方法
        
        Args:
            task: 任务定义，包含url、选择器等
            policy: 执行策略配置
            
        Returns:
            ExecutionResult: 执行结果
        """
        pass
    
    @abstractmethod
    def classify_error(self, error: Exception, context: ExecutionContext) -> ErrorType:
        """
        将异常分类为错误类型
        
        Args:
            error: 捕获的异常
            context: 执行上下文
            
        Returns:
            ErrorType: 错误类型
        """
        pass
    
    def get_stats(self) -> Dict[str, int]:
        """获取执行统计"""
        return self._stats.copy()
    
    def _update_stats(self, success: bool):
        """更新统计信息"""
        self._stats["total_executions"] += 1
        if success:
            self._stats["successful_executions"] += 1
        else:
            self._stats["failed_executions"] += 1


class ExecutorRegistry:
    """
    执行器注册表
    
    管理所有可用的执行器实例
    """
    
    _executors: Dict[str, BaseExecutor] = {}
    
    @classmethod
    def register(cls, name: str, executor: BaseExecutor):
        """注册执行器"""
        cls._executors[name] = executor
    
    @classmethod
    def get(cls, name: str) -> Optional[BaseExecutor]:
        """获取执行器"""
        return cls._executors.get(name)
    
    @classmethod
    def list_executors(cls) -> List[str]:
        """列出所有执行器名称"""
        return list(cls._executors.keys())


# 便捷的执行函数
def execute_with_policy(
    executor_name: str,
    task: Dict[str, Any],
    policy: Policy,
    max_retries: int = 3
) -> ExecutionResult:
    """
    使用指定执行器和策略执行任务
    
    Args:
        executor_name: 执行器名称
        task: 任务定义
        policy: 策略配置
        max_retries: 最大重试次数
        
    Returns:
        ExecutionResult: 执行结果
    """
    executor = ExecutorRegistry.get(executor_name)
    if not executor:
        return ExecutionResult(
            success=False,
            error_type=ErrorType.UNKNOWN,
            error_message=f"Executor '{executor_name}' not found"
        )
    
    context = ExecutionContext(
        url=task.get("url", ""),
        policy_id=policy.id
    )
    
    start_time = time.time()
    last_error = None
    
    for attempt in range(max_retries + 1):
        try:
            result = executor.execute(task, policy)
            result.duration_ms = (time.time() - start_time) * 1000
            result.context = context
            result.retries = attempt
            return result
        except Exception as e:
            last_error = e
            if attempt < max_retries:
                time.sleep(2 ** attempt)  # 指数退避
            else:
                error_type = executor.classify_error(e, context)
                return ExecutionResult(
                    success=False,
                    error_type=error_type,
                    error_message=str(e),
                    duration_ms=(time.time() - start_time) * 1000,
                    context=context,
                    retries=attempt
                )
    
    # 不应该到达这里
    return ExecutionResult(
        success=False,
        error_type=ErrorType.UNKNOWN,
        error_message="Unexpected execution path"
    )
