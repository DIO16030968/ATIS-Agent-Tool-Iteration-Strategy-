"""
Scrapling执行器适配器

将Scrapling框架适配到ATIS执行层接口
"""

import time
from typing import Any, Dict, Optional
from scrapling import Fetcher, StealthyFetcher

from core.base import (
    BaseExecutor, ExecutionResult, ExecutionContext,
    Policy, ErrorType
)


class ScraplingExecutor(BaseExecutor):
    """
    Scrapling执行器
    
    适用于静态/动态页面的快速数据采集
    """
    
    def __init__(self, use_stealth: bool = False):
        super().__init__(name="scrapling")
        self.use_stealth = use_stealth
        self._fetcher: Optional[Fetcher] = None
        self._stealth_fetcher: Optional[StealthyFetcher] = None
    
    def _get_fetcher(self) -> Fetcher:
        """获取或创建Fetcher实例"""
        if self._fetcher is None:
            self._fetcher = Fetcher()
        return self._fetcher
    
    def _get_stealth_fetcher(self) -> StealthyFetcher:
        """获取或创建StealthyFetcher实例"""
        if self._stealth_fetcher is None:
            self._stealth_fetcher = StealthyFetcher()
        return self._stealth_fetcher
    
    def execute(self, task: Dict[str, Any], policy: Policy) -> ExecutionResult:
        """
        使用Scrapling执行任务
        
        Args:
            task: {
                "url": "https://...",
                "selectors": {
                    "title": ".title",
                    "price": ".price"
                }
            }
            policy: 策略配置
        """
        url = task.get("url")
        selectors = task.get("selectors", {})
        
        # 从策略获取配置
        config = policy.config
        timeout = config.get("timeout", 30)
        
        try:
            # 获取页面
            if self.use_stealth:
                fetcher = self._get_stealth_fetcher()
                response = fetcher.get(url, timeout=timeout)
            else:
                fetcher = self._get_fetcher()
                response = fetcher.get(url, timeout=timeout)
            
            # 提取数据
            data = {}
            for field, selector in selectors.items():
                try:
                    element = response.css(selector)
                    if element:
                        data[field] = element.text
                    else:
                        data[field] = None
                except Exception as e:
                    data[field] = f"ERROR: {str(e)}"
            
            # 更新统计
            self._update_stats(success=True)
            
            return ExecutionResult(
                success=True,
                data=data,
                duration_ms=0,  # 由外层计算
            )
            
        except Exception as e:
            self._update_stats(success=False)
            raise e
    
    def classify_error(self, error: Exception, context: ExecutionContext) -> ErrorType:
        """
        将Scrapling异常分类为错误类型
        """
        error_str = str(error).lower()
        error_type = type(error).__name__
        
        # 超时错误
        if "timeout" in error_str or "time" in error_type.lower():
            return ErrorType.TIMEOUT
        
        # 元素未找到
        if "selector" in error_str or "element" in error_str:
            return ErrorType.NO_SUCH_ELEMENT
        
        # 网络错误
        if any(x in error_str for x in ["connection", "network", "dns", "refused"]):
            return ErrorType.NETWORK_ERROR
        
        # 验证码/反爬
        if any(x in error_str for x in ["captcha", "403", "blocked", "ban"]):
            return ErrorType.CAPTCHA_DETECTED
        
        # 数据结构异常
        if any(x in error_str for x in ["structure", "parse", "invalid"]):
            return ErrorType.UNEXPECTED_STRUCTURE
        
        return ErrorType.UNKNOWN


class ScraplingStealthExecutor(ScraplingExecutor):
    """
    Scrapling隐身模式执行器
    
    更强的反爬绕过能力
    """
    
    def __init__(self):
        super().__init__(use_stealth=True)
        self.name = "scrapling_stealth"


# 注册执行器
from core.base import ExecutorRegistry

ExecutorRegistry.register("scrapling", ScraplingExecutor())
ExecutorRegistry.register("scrapling_stealth", ScraplingStealthExecutor())
