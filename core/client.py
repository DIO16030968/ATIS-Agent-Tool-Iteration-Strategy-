"""
ATIS统一接口

提供简单的方式来执行采集任务，无需关心底层执行器细节
"""

from typing import Any, Dict, List, Optional, Union
import time

from core.base import (
    BaseExecutor, ExecutionResult, ExecutionContext,
    Policy, ErrorType, ExecutorRegistry, execute_with_policy
)
from core.executors import (
    ScraplingExecutor, ScraplingStealthExecutor,
    PlaywrightExecutor, PlaywrightVisibleExecutor
)
from core.executors.playwright_enhanced import EnhancedPlaywrightExecutor


class ATISClient:
    """
    ATIS客户端 - 统一接口
    
    示例:
        client = ATISClient()
        
        # 简单采集
        result = client.crawl(
            url="https://example.com",
            selectors={"title": "h1"},
            executor="scrapling"
        )
        
        # 复杂浏览器自动化
        result = client.crawl(
            url="https://example.com",
            actions=[
                {"type": "fill", "selector": "#search", "value": "query"},
                {"type": "click", "selector": "#submit"},
                {"type": "wait", "selector": ".results"},
                {"type": "extract", "selector": ".result-item", "field": "items"}
            ],
            executor="playwright_enhanced",
            proxy="http://proxy.example.com:8080"
        )
    """
    
    def __init__(self):
        self._executors = ExecutorRegistry()
    
    def crawl(
        self,
        url: str,
        selectors: Optional[Dict[str, str]] = None,
        actions: Optional[List[Dict]] = None,
        executor: str = "scrapling",
        policy: Optional[Union[str, Policy]] = None,
        proxy: Optional[str] = None,
        timeout: int = 30,
        retries: int = 3,
        save_screenshot: bool = False,
        **kwargs
    ) -> ExecutionResult:
        """
        执行采集任务
        
        Args:
            url: 目标URL
            selectors: 简单选择器模式（仅Scrapling）
            actions: 复杂动作序列（仅Playwright）
            executor: 执行器名称
            policy: 策略配置（字符串ID或Policy对象）
            proxy: 代理地址
            timeout: 超时时间（秒）
            retries: 重试次数
            save_screenshot: 是否保存截图
            **kwargs: 其他参数
            
        Returns:
            ExecutionResult: 执行结果
        """
        # 构建任务定义
        task = {
            "url": url,
            "selectors": selectors or {},
            "actions": actions or [],
            "save_screenshot": save_screenshot,
            **kwargs
        }
        
        # 获取或创建策略
        if policy is None:
            policy = self._create_default_policy(executor, timeout, proxy)
        elif isinstance(policy, str):
            # TODO: 从策略库加载
            policy = self._create_default_policy(executor, timeout, proxy)
        
        # 执行
        result = execute_with_policy(
            executor_name=executor,
            task=task,
            policy=policy,
            max_retries=retries
        )
        
        return result
    
    def crawl_batch(
        self,
        urls: List[str],
        selectors: Optional[Dict[str, str]] = None,
        executor: str = "scrapling",
        max_workers: int = 5,
        **kwargs
    ) -> List[ExecutionResult]:
        """
        批量采集
        
        Args:
            urls: URL列表
            selectors: 选择器
            executor: 执行器
            max_workers: 并发数
            **kwargs: 其他参数
            
        Returns:
            List[ExecutionResult]: 结果列表
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(self.crawl, url, selectors, executor=executor, **kwargs): url
                for url in urls
            }
            
            for future in as_completed(futures):
                url = futures[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    results.append(ExecutionResult(
                        success=False,
                        error_type=ErrorType.UNKNOWN,
                        error_message=str(e)
                    ))
        
        return results
    
    def list_executors(self) -> List[str]:
        """列出可用的执行器"""
        return self._executors.list_executors()
    
    def _create_default_policy(
        self,
        executor: str,
        timeout: int,
        proxy: Optional[str]
    ) -> Policy:
        """创建默认策略"""
        config = {
            "timeout": timeout * 1000,  # 转换为毫秒
        }
        
        if proxy:
            config["proxy"] = proxy
        
        # 根据执行器类型设置默认策略
        if executor.startswith("scrapling"):
            config["stealth"] = True
        elif executor.startswith("playwright"):
            config["wait_strategy"] = "networkidle"
            config["headless"] = True
        
        return Policy(
            id=f"default_{executor}",
            target="auto",
            config=config
        )


# 便捷函数
def quick_crawl(
    url: str,
    selectors: Dict[str, str],
    **kwargs
) -> ExecutionResult:
    """
    快速采集函数
    
    最简单的方式执行一次采集
    
    Args:
        url: 目标URL
        selectors: 选择器字典 {"字段名": "CSS选择器"}
        **kwargs: 其他参数传递给ATISClient.crawl()
        
    Returns:
        ExecutionResult: 执行结果
        
    Example:
        result = quick_crawl(
            "https://example.com",
            {"title": "h1", "price": ".price"}
        )
        if result.success:
            print(result.data["title"])
    """
    client = ATISClient()
    return client.crawl(url=url, selectors=selectors, **kwargs)


def smart_crawl(
    url: str,
    **kwargs
) -> ExecutionResult:
    """
    智能采集函数
    
    自动选择最佳执行器和策略
    
    Args:
        url: 目标URL
        **kwargs: 其他参数
        
    Returns:
        ExecutionResult: 执行结果
    """
    # TODO: 实现智能选择逻辑
    # 1. 分析URL类型
    # 2. 查询经验库
    # 3. 选择最佳执行器和策略
    
    # 目前默认使用增强版Playwright
    client = ATISClient()
    return client.crawl(
        url=url,
        executor="playwright_enhanced",
        **kwargs
    )


# 导出
__all__ = [
    "ATISClient",
    "quick_crawl",
    "smart_crawl",
]
