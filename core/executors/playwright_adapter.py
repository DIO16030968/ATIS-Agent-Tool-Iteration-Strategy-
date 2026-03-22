"""
Playwright执行器适配器

将Playwright浏览器自动化适配到ATIS执行层接口
"""

import time
from typing import Any, Dict, Optional
from playwright.sync_api import sync_playwright, Page, Browser, TimeoutError as PlaywrightTimeoutError

from core.base import (
    BaseExecutor, ExecutionResult, ExecutionContext,
    Policy, ErrorType
)


class PlaywrightExecutor(BaseExecutor):
    """
    Playwright执行器
    
    适用于复杂的浏览器自动化场景
    """
    
    def __init__(self, headless: bool = True, browser_type: str = "chromium"):
        super().__init__(name="playwright")
        self.headless = headless
        self.browser_type = browser_type
        self._playwright = None
        self._browser: Optional[Browser] = None
    
    def _get_browser(self) -> Browser:
        """获取或创建Browser实例"""
        if self._browser is None:
            self._playwright = sync_playwright().start()
            
            if self.browser_type == "chromium":
                browser_class = self._playwright.chromium
            elif self.browser_type == "firefox":
                browser_class = self._playwright.firefox
            elif self.browser_type == "webkit":
                browser_class = self._playwright.webkit
            else:
                browser_class = self._playwright.chromium
            
            self._browser = browser_class.launch(headless=self.headless)
        
        return self._browser
    
    def _close(self):
        """关闭浏览器资源"""
        if self._browser:
            self._browser.close()
            self._browser = None
        if self._playwright:
            self._playwright.stop()
            self._playwright = None
    
    def execute(self, task: Dict[str, Any], policy: Policy) -> ExecutionResult:
        """
        使用Playwright执行任务
        
        Args:
            task: {
                "url": "https://...",
                "actions": [
                    {"type": "goto", "url": "..."},
                    {"type": "wait", "selector": ".title"},
                    {"type": "extract", "selector": ".title", "field": "title"}
                ]
            }
            policy: 策略配置
        """
        url = task.get("url")
        actions = task.get("actions", [])
        
        # 从策略获取配置
        config = policy.config
        timeout = config.get("timeout", 30000)
        wait_strategy = config.get("wait_strategy", "networkidle")
        
        browser = self._get_browser()
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = context.new_page()
        
        try:
            data = {}
            
            # 执行动作序列
            for action in actions:
                action_type = action.get("type")
                
                if action_type == "goto":
                    goto_url = action.get("url", url)
                    page.goto(goto_url, wait_until=wait_strategy, timeout=timeout)
                
                elif action_type == "wait":
                    selector = action.get("selector")
                    if selector:
                        page.wait_for_selector(selector, timeout=timeout)
                
                elif action_type == "click":
                    selector = action.get("selector")
                    if selector:
                        page.click(selector)
                
                elif action_type == "fill":
                    selector = action.get("selector")
                    value = action.get("value", "")
                    if selector:
                        page.fill(selector, value)
                
                elif action_type == "extract":
                    selector = action.get("selector")
                    field = action.get("field", "data")
                    attribute = action.get("attribute", "text")
                    
                    if selector:
                        element = page.locator(selector).first
                        if attribute == "text":
                            data[field] = element.inner_text()
                        elif attribute == "html":
                            data[field] = element.inner_html()
                        else:
                            data[field] = element.get_attribute(attribute)
                
                elif action_type == "sleep":
                    seconds = action.get("seconds", 1)
                    time.sleep(seconds)
            
            # 更新统计
            self._update_stats(success=True)
            
            context.close()
            
            return ExecutionResult(
                success=True,
                data=data,
                duration_ms=0,  # 由外层计算
            )
            
        except Exception as e:
            self._update_stats(success=False)
            context.close()
            raise e
    
    def classify_error(self, error: Exception, context: ExecutionContext) -> ErrorType:
        """
        将Playwright异常分类为错误类型
        """
        error_str = str(error).lower()
        error_type = type(error).__name__
        
        # 超时错误
        if isinstance(error, PlaywrightTimeoutError) or "timeout" in error_str:
            return ErrorType.TIMEOUT
        
        # 元素未找到
        if "selector" in error_str or "element" in error_str or "locator" in error_str:
            return ErrorType.NO_SUCH_ELEMENT
        
        # 网络错误
        if any(x in error_str for x in ["net::", "connection", "network", "dns", "refused"]):
            return ErrorType.NETWORK_ERROR
        
        # 验证码/反爬
        if any(x in error_str for x in ["captcha", "403", "blocked", "ban", "unauthorized"]):
            return ErrorType.CAPTCHA_DETECTED
        
        # 页面结构异常
        if any(x in error_str for x in ["frame", "context", "navigation"]):
            return ErrorType.UNEXPECTED_STRUCTURE
        
        return ErrorType.UNKNOWN


class PlaywrightVisibleExecutor(PlaywrightExecutor):
    """
    Playwright可见模式执行器
    
    用于调试，非headless模式
    """
    
    def __init__(self):
        super().__init__(headless=False)
        self.name = "playwright_visible"


# 注册执行器
from core.base import ExecutorRegistry

ExecutorRegistry.register("playwright", PlaywrightExecutor())
ExecutorRegistry.register("playwright_visible", PlaywrightVisibleExecutor())
