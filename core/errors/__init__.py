"""
ATIS错误处理框架

统一的错误分类、处理、记录机制
支持配置管理和自动清理
"""

import os
import time
import traceback
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
import json
import hashlib
from pathlib import Path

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
        """转换为字典（精简存储，防止过大）"""
        return {
            "error_id": self.error_id,
            "error_type": self.error_type.value,
            "error_message": self.error_message[:500] if self.error_message else None,  # 限制500字符
            "stack_trace": self.stack_trace[:2000] if self.stack_trace else None,  # 限制2000字符
            "context": {
                "url": self.context.url[:200] if self.context.url else None,  # 限制200字符
                "policy_id": self.context.policy_id,
            },
            "timestamp": self.timestamp.isoformat(),
            "resolved": self.resolved,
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
        # 生成唯一ID（基于错误内容和URL）
        error_content = f"{error_type.value}:{str(error)[:100]}:{context.url[:100]}"
        error_id = hashlib.md5(error_content.encode()).hexdigest()[:12]
        
        return cls(
            error_id=error_id,
            error_type=error_type,
            error_message=str(error)[:1000],  # 限制长度
            stack_trace=traceback.format_exc()[:5000],  # 限制长度
            context=context,
            screenshot_path=screenshot_path,
        )


class ErrorHandler:
    """
    错误处理器
    
    负责错误的分类、记录、处理
    支持日志轮转和自动清理
    """
    
    def __init__(
        self,
        log_dir: str = "/tmp/atis_logs",
        max_file_size: int = 50 * 1024 * 1024,  # 50MB
        max_days: int = 7,
        enabled: bool = True
    ):
        self.log_dir = Path(log_dir)
        self.max_file_size = max_file_size
        self.max_days = max_days
        self.enabled = enabled
        
        # 创建日志目录
        if self.enabled:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            # 启动时清理旧日志
            self._cleanup_old_logs()
        
        self._handlers: Dict[ErrorType, List[Callable]] = {
            error_type: [] for error_type in ErrorType
        }
        self._setup_default_handlers()
    
    def _setup_default_handlers(self):
        """设置默认错误处理器"""
        self.register_handler(ErrorType.TIMEOUT, self._handle_timeout)
        self.register_handler(ErrorType.NO_SUCH_ELEMENT, self._handle_no_element)
        self.register_handler(ErrorType.CAPTCHA_DETECTED, self._handle_captcha)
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
        """处理错误"""
        # 创建错误记录
        record = ErrorRecord.from_exception(
            error, error_type, context, screenshot_path
        )
        
        # 记录到日志
        if self.enabled:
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
        }
    
    def _log_error(self, record: ErrorRecord):
        """记录错误到日志文件（带大小检查）"""
        try:
            # 按天生成日志文件名
            date_str = datetime.now().strftime("%Y%m%d")
            log_file = self.log_dir / f"errors_{date_str}.jsonl"
            
            # 检查文件大小，如果超过限制则重命名
            if log_file.exists() and log_file.stat().st_size > self.max_file_size:
                backup_name = f"errors_{date_str}_{int(time.time())}.jsonl"
                log_file.rename(self.log_dir / backup_name)
                print(f"📝 日志文件超过{self.max_file_size/1024/1024:.0f}MB，已轮转")
            
            # 写入错误记录
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")
                
        except Exception as e:
            # 记录失败不抛出异常，避免影响主流程
            print(f"⚠️  记录错误日志失败: {e}")
    
    def _cleanup_old_logs(self):
        """清理旧日志文件"""
        if not self.log_dir.exists():
            return
        
        now = time.time()
        max_age = self.max_days * 24 * 3600
        
        cleaned = 0
        for log_file in self.log_dir.glob("*.jsonl"):
            try:
                file_age = now - log_file.stat().st_mtime
                if file_age > max_age:
                    log_file.unlink()
                    cleaned += 1
            except:
                pass
        
        if cleaned > 0:
            print(f"🧹 清理{self.max_days}天前日志: {cleaned}个文件")
    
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
        
        if not self.enabled or not self.log_dir.exists():
            return stats
        
        try:
            for log_file in self.log_dir.glob("*.jsonl"):
                with open(log_file, "r", encoding="utf-8") as f:
                    for line in f:
                        try:
                            record = json.loads(line.strip())
                            error_type = record.get("error_type", "unknown")
                            if error_type in stats:
                                stats[error_type] += 1
                        except:
                            continue
        except:
            pass
        
        return stats
    
    def get_disk_usage(self) -> Dict[str, int]:
        """获取日志磁盘使用情况"""
        total = 0
        file_count = 0
        
        if self.log_dir.exists():
            for f in self.log_dir.glob("*.jsonl"):
                try:
                    total += f.stat().st_size
                    file_count += 1
                except:
                    pass
        
        return {
            "total_bytes": total,
            "total_mb": round(total / 1024 / 1024, 2),
            "file_count": file_count,
            "log_dir": str(self.log_dir)
        }


class RetryManager:
    """重试管理器"""
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self._retry_policies: Dict[ErrorType, Dict] = {}
        self._setup_default_policies()
    
    def _setup_default_policies(self):
        """设置默认重试策略"""
        self._retry_policies = {
            ErrorType.TIMEOUT: {
                "max_retries": 2,
                "backoff_factor": 2,
                "delay": [2, 4],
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
                "max_retries": 0,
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
