"""
ATIS错误处理框架

统一的错误分类、处理、记录机制
"""

import traceback
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
import json
import hashlib

from core.base import ErrorType, ExecutionContext, ExecutionResult


@dataclass
class ErrorRecord:
    """错误记录"""
    error_id: str
    error_type: ErrorType
    error_message: str
    stack_trace: str
    context: ExecutionContext
    timestamp: datetime = field(default_factory=datetime.now)
    screenshot_path: Optional[str] = None
    resolved: bool = False
    resolution: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "error_id": self.error_id,
            "error_type": self.error_type.value,
            "error_message": self.error_message,
            "stack_trace": self.stack_trace,
            "context": {
                "url": self.context.url,
                "policy_id": self.context.policy_id,
                "timestamp": self.context.timestamp.isoformat(),
            },
            "timestamp": self.timestamp.isoformat(),
            "screenshot_path": self.screenshot_path,
            "resolved": self.resolved,
            "resolution": self.resolution,
        }
    
    @classmethod
    def from_exception(
        cls,
        error: Exception,
        error_type: ErrorType,
        context: ExecutionContext,
        screenshot_path: Optional[str] = None
    ) -> "ErrorRecord":
        """从异常创建错误记录"""
        # 生成唯一ID
        error_content = f"{error_type.value}:{str(error)}:{context.url}"
        error_id = hashlib.md5(error_content.encode()).hexdigest()[:12]
        
        return cls(
            error_id=error_id,
            error_type=error_type,
            error_message=str(error),
            stack_trace=traceback.format_exc(),
            context=context,
            screenshot_path=screenshot_path
        )


class ErrorHandler:
    """
    错误处理器
    
    负责错误的分类、记录、处理
    """
    
    def __init__(self, error_log_path: str = "/tmp/atis_errors.jsonl"):
        self.error_log_path = error_log_path
        self._handlers: Dict[ErrorType, List[Callable]] = {
            error_type: [] for error_type in ErrorType
        }
        self._setup_default_handlers()
    
    def _setup_default_handlers(self):
        """设置默认错误处理器"""
        # Timeout错误处理
        self.register_handler(ErrorType.TIMEOUT, self._handle_timeout)
        
        # NoSuchElement错误处理
        self.register_handler(ErrorType.NO_SUCH_ELEMENT, self._handle_no_element)
        
        # Captcha错误处理
        self.register_handler(ErrorType.CAPTCHA_DETECTED, self._handle_captcha)
        
        # Network错误处理
        self.register_handler(ErrorType.NETWORK_ERROR, self._handle_network)
    
    def register_handler(self, error_type: ErrorType, handler: Callable):
        """注册错误处理器"""
        self._handlers[error_type].append(handler)
    
    def handle(
        self,
        error: Exception,
        error_type: ErrorType,
        context: ExecutionContext,
        screenshot_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        处理错误
        
        Returns:
            处理结果，包含建议的修复措施
        """
        # 创建错误记录
        record = ErrorRecord.from_exception(
            error, error_type, context, screenshot_path
        )
        
        # 记录到日志
        self._log_error(record)
        
        # 调用对应处理器
        handlers = self._handlers.get(error_type, [])
        suggestions = []
        
        for handler in handlers:
            try:
                suggestion = handler(error, context)
                if suggestion:
                    suggestions.append(suggestion)
            except Exception as e:
                print(f"Handler failed: {e}")
        
        return {
            "error_id": record.error_id,
            "error_type": error_type.value,
            "suggestions": suggestions,
            "record": record
        }
    
    def _log_error(self, record: ErrorRecord):
        """记录错误到日志文件"""
        with open(self.error_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")
    
    def _handle_timeout(self, error: Exception, context: ExecutionContext) -> Dict:
        """处理超时错误"""
        return {
            "type": "adjust_timeout",
            "description": "减少等待时间或更换等待策略",
            "actions": [
                {"type": "reduce_wait_timeout", "factor": 0.5},
                {"type": "switch_wait_strategy", "from": "networkidle", "to": "domcontentloaded"}
            ],
            "priority": 1
        }
    
    def _handle_no_element(self, error: Exception, context: ExecutionContext) -> Dict:
        """处理元素未找到错误"""
        return {
            "type": "adjust_selector",
            "description": "尝试备用选择器或等待元素加载",
            "actions": [
                {"type": "try_backup_selectors"},
                {"type": "wait_and_retry", "delay": 2}
            ],
            "priority": 1
        }
    
    def _handle_captcha(self, error: Exception, context: ExecutionContext) -> Dict:
        """处理验证码错误"""
        return {
            "type": "anti_detection",
            "description": "启用反反爬措施",
            "actions": [
                {"type": "enable_proxy"},
                {"type": "increase_delay", "seconds": 5},
                {"type": "escalate_to_human", "reason": "captcha detected"}
            ],
            "priority": 1,
            "requires_human": True
        }
    
    def _handle_network(self, error: Exception, context: ExecutionContext) -> Dict:
        """处理网络错误"""
        return {
            "type": "network_retry",
            "description": "网络错误，建议重试或更换代理",
            "actions": [
                {"type": "retry_with_backoff", "max_retries": 3},
                {"type": "switch_proxy"}
            ],
            "priority": 2
        }
    
    def get_error_stats(self, hours: int = 24) -> Dict[str, int]:
        """获取错误统计"""
        stats = {error_type.value: 0 for error_type in ErrorType}
        
        try:
            with open(self.error_log_path, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        record = json.loads(line.strip())
                        error_type = record.get("error_type", "unknown")
                        if error_type in stats:
                            stats[error_type] += 1
                    except:
                        continue
        except FileNotFoundError:
            pass
        
        return stats


class RetryManager:
    """
    重试管理器
    
    管理失败后的重试逻辑
    """
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self._retry_policies: Dict[ErrorType, Dict] = {}
        self._setup_default_policies()
    
    def _setup_default_policies(self):
        """设置默认重试策略"""
        self._retry_policies = {
            ErrorType.TIMEOUT: {
                "max_retries": 2,
                "backoff_factor": 2,  # 指数退避
                "delay": [2, 4],  # 第1次2秒，第2次4秒
                "adjust_strategy": True
            },
            ErrorType.NO_SUCH_ELEMENT: {
                "max_retries": 3,
                "backoff_factor": 1.5,
                "delay": [1, 2, 3],
                "try_backup_selectors": True
            },
            ErrorType.NETWORK_ERROR: {
                "max_retries": 3,
                "backoff_factor": 2,
                "delay": [2, 4, 8],
                "switch_proxy": True
            },
            ErrorType.CAPTCHA_DETECTED: {
                "max_retries": 0,  # 不重试，直接上报
                "escalate_immediately": True
            },
            ErrorType.PROXY_BLOCKED: {
                "max_retries": 2,
                "delay": [5, 10],
                "switch_proxy": True
            },
            ErrorType.DATA_EMPTY: {
                "max_retries": 2,
                "delay": [2, 3],
                "adjust_selectors": True
            },
            ErrorType.UNEXPECTED_STRUCTURE: {
                "max_retries": 1,
                "delay": [2],
                "fallback_to_simpler_strategy": True
            }
        }
    
    def get_retry_policy(self, error_type: ErrorType) -> Dict:
        """获取错误类型的重试策略"""
        return self._retry_policies.get(error_type, {
            "max_retries": self.max_retries,
            "backoff_factor": 2,
            "delay": [2, 4, 8]
        })
    
    def should_retry(self, error_type: ErrorType, attempt: int) -> bool:
        """判断是否应该重试"""
        policy = self.get_retry_policy(error_type)
        max_retries = policy.get("max_retries", self.max_retries)
        return attempt < max_retries
    
    def get_delay(self, error_type: ErrorType, attempt: int) -> float:
        """获取重试延迟"""
        policy = self.get_retry_policy(error_type)
        delays = policy.get("delay", [2, 4, 8])
        
        if attempt < len(delays):
            return delays[attempt]
        
        # 超出预定义延迟，使用指数退避
        backoff_factor = policy.get("backoff_factor", 2)
        return delays[-1] * (backoff_factor ** (attempt - len(delays) + 1))
    
    def get_adjustments(self, error_type: ErrorType) -> List[Dict]:
        """获取重试时的调整建议"""
        policy = self.get_retry_policy(error_type)
        adjustments = []
        
        if policy.get("adjust_strategy"):
            adjustments.append({"type": "reduce_wait_strategy"})
        
        if policy.get("try_backup_selectors"):
            adjustments.append({"type": "use_backup_selectors"})
        
        if policy.get("switch_proxy"):
            adjustments.append({"type": "switch_proxy"})
        
        return adjustments


# 导出
__all__ = [
    "ErrorRecord",
    "ErrorHandler",
    "RetryManager",
]
