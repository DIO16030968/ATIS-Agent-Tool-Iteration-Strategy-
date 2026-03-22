"""
增强版Playwright执行器

支持代理、Cookie、复杂动作序列
"""

import time
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass
from playwright.sync_api import (
    sync_playwright, Page, Browser, BrowserContext,
    TimeoutError as PlaywrightTimeoutError
)

from core.base import (
    BaseExecutor, ExecutionResult, ExecutionContext,
    Policy, ErrorType
)


@dataclass
class ProxyConfig:
    """代理配置"""
    server: str
    username: Optional[str] = None
    password: Optional[str] = None
    
    def to_playwright_format(self) -> Dict:
        config = {"server": self.server}
        if self.username and self.password:
            config["username"] = self.username
            config["password"] = self.password
        return config


@dataclass
class Cookie:
    """Cookie定义"""
    name: str
    value: str
    domain: Optional[str] = None
    path: str = "/"


class EnhancedPlaywrightExecutor(BaseExecutor):
    """
    增强版Playwright执行器
    
    功能：
    - 代理支持
    - Cookie管理
    - 复杂动作序列
    - 截图保存
    - 性能监控
    """
    
    def __init__(
        self,
        headless: bool = True,
        browser_type: str = "chromium",
        proxy: Optional[ProxyConfig] = None,
        cookies: Optional[List[Cookie]] = None
    ):
        super().__init__(name="playwright_enhanced")
        self.headless = headless
        self.browser_type = browser_type
        self.proxy = proxy
        self.cookies = cookies or []
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
    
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
            
            self._browser = browser_class.launch(
                headless=self.headless,
                proxy=self.proxy.to_playwright_format() if self.proxy else None
            )
        
        return self._browser
    
    def _get_context(self) -> BrowserContext:
        """获取或创建浏览器上下文"""
        if self._context is None:
            browser = self._get_browser()
            
            # 上下文配置
            context_config = {
                "viewport": {"width": 1920, "height": 1080},
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            self._context = browser.new_context(**context_config)
            
            # 添加Cookie
            if self.cookies:
                for cookie in self.cookies:
                    self._context.add_cookies([{
                        "name": cookie.name,
                        "value": cookie.value,
                        "domain": cookie.domain,
                        "path": cookie.path
                    }])
        
        return self._context
    
    def execute(self, task: Dict[str, Any], policy: Policy) -> ExecutionResult:
        """
        执行任务
        
        Args:
            task: {
                "url": "https://...",
                "actions": [...],
                "save_screenshot": True/False,
                "screenshot_path": "/tmp/shot.png"
            }
            policy: 策略配置
        """
        url = task.get("url")
        actions = task.get("actions", [])
        save_screenshot = task.get("save_screenshot", False)
        screenshot_path = task.get("screenshot_path", "/tmp/atis_screenshot.png")
        
        # 从策略获取配置
        config = policy.config
        timeout = config.get("timeout", 30000)
        wait_strategy = config.get("wait_strategy", "networkidle")
        
        # 获取上下文和页面
        context = self._get_context()
        page = context.new_page()
        
        start_time = time.time()
        
        try:
            data = {
                "extracted": {},
                "performance": {},
                "actions_executed": []
            }
            
            # 导航到页面
            page.goto(url, wait_until=wait_strategy, timeout=timeout)
            
            # 执行动作序列
            for idx, action in enumerate(actions):
                action_result = self._execute_action(page, action, timeout)
                data["actions_executed"].append({
                    "index": idx,
                    "type": action.get("type"),
                    "success": action_result.get("success", True),
                    "result": action_result
                })
                
                # 如果是提取动作，保存数据
                if action.get("type") == "extract" and "data" in action_result:
                    field = action.get("field", f"field_{idx}")
                    data["extracted"][field] = action_result["data"]
            
            # 获取性能指标
            data["performance"] = self._get_performance_metrics(page)
            
            # 保存截图
            if save_screenshot:
                page.screenshot(path=screenshot_path, full_page=True)
                data["screenshot"] = screenshot_path
            
            # 更新统计
            self._update_stats(success=True)
            
            page.close()
            
            return ExecutionResult(
                success=True,
                data=data,
                duration_ms=(time.time() - start_time) * 1000,
            )
            
        except Exception as e:
            self._update_stats(success=False)
            
            # 出错时也保存截图
            if save_screenshot:
                try:
                    page.screenshot(path=f"{screenshot_path}.error.png", full_page=True)
                except:
                    pass
            
            page.close()
            raise e
    
    def _execute_action(self, page: Page, action: Dict, timeout: int) -> Dict:
        """执行单个动作"""
        action_type = action.get("type")
        result = {"success": True}
        
        if action_type == "wait":
            selector = action.get("selector")
            if selector:
                page.wait_for_selector(selector, timeout=timeout)
                result["message"] = f"Waited for {selector}"
        
        elif action_type == "click":
            selector = action.get("selector")
            if selector:
                page.click(selector)
                result["message"] = f"Clicked {selector}"
        
        elif action_type == "fill":
            selector = action.get("selector")
            value = action.get("value", "")
            if selector:
                page.fill(selector, value)
                result["message"] = f"Filled {selector} with {value[:20]}..."
        
        elif action_type == "select":
            selector = action.get("selector")
            value = action.get("value")
            if selector:
                page.select_option(selector, value)
                result["message"] = f"Selected {value} in {selector}"
        
        elif action_type == "hover":
            selector = action.get("selector")
            if selector:
                page.hover(selector)
                result["message"] = f"Hovered over {selector}"
        
        elif action_type == "scroll":
            direction = action.get("direction", "down")
            amount = action.get("amount", 500)
            if direction == "down":
                page.mouse.wheel(0, amount)
            else:
                page.mouse.wheel(0, -amount)
            result["message"] = f"Scrolled {direction} by {amount}"
        
        elif action_type == "sleep":
            seconds = action.get("seconds", 1)
            time.sleep(seconds)
            result["message"] = f"Slept for {seconds}s"
        
        elif action_type == "extract":
            selector = action.get("selector")
            attribute = action.get("attribute", "text")
            
            if selector:
                element = page.locator(selector).first
                if attribute == "text":
                    result["data"] = element.inner_text()
                elif attribute == "html":
                    result["data"] = element.inner_html()
                else:
                    result["data"] = element.get_attribute(attribute)
                
                result["message"] = f"Extracted {attribute} from {selector}"
        
        elif action_type == "extract_all":
            selector = action.get("selector")
            attribute = action.get("attribute", "text")
            
            if selector:
                elements = page.locator(selector).all()
                results = []
                for el in elements:
                    if attribute == "text":
                        results.append(el.inner_text())
                    elif attribute == "html":
                        results.append(el.inner_html())
                    else:
                        results.append(el.get_attribute(attribute))
                
                result["data"] = results
                result["message"] = f"Extracted {len(results)} elements from {selector}"
        
        else:
            result["success"] = False
            result["message"] = f"Unknown action type: {action_type}"
        
        return result
    
    def _get_performance_metrics(self, page: Page) -> Dict:
        """获取页面性能指标"""
        try:
            metrics = page.evaluate("() => JSON.parse(JSON.stringify(performance.timing))")
            return {
                "dns_lookup": metrics.get("domainLookupEnd", 0) - metrics.get("domainLookupStart", 0),
                "tcp_connection": metrics.get("connectEnd", 0) - metrics.get("connectStart", 0),
                "response_time": metrics.get("responseEnd", 0) - metrics.get("responseStart", 0),
                "dom_content_loaded": metrics.get("domContentLoadedEventEnd", 0) - metrics.get("navigationStart", 0),
                "full_load": metrics.get("loadEventEnd", 0) - metrics.get("navigationStart", 0),
            }
        except:
            return {}
    
    def classify_error(self, error: Exception, context: ExecutionContext) -> ErrorType:
        """错误分类"""
        error_str = str(error).lower()
        error_type = type(error).__name__
        
        if isinstance(error, PlaywrightTimeoutError) or "timeout" in error_str:
            return ErrorType.TIMEOUT
        
        if any(x in error_str for x in ["selector", "element", "locator"]):
            return ErrorType.NO_SUCH_ELEMENT
        
        if any(x in error_str for x in ["net::", "connection", "network", "dns", "refused"]):
            return ErrorType.NETWORK_ERROR
        
        if any(x in error_str for x in ["captcha", "403", "blocked", "ban", "unauthorized"]):
            return ErrorType.CAPTCHA_DETECTED
        
        if any(x in error_str for x in ["frame", "context", "navigation"]):
            return ErrorType.UNEXPECTED_STRUCTURE
        
        return ErrorType.UNKNOWN
    
    def close(self):
        """关闭浏览器资源"""
        if self._context:
            self._context.close()
            self._context = None
        if self._browser:
            self._browser.close()
            self._browser = None
        if self._playwright:
            self._playwright.stop()
            self._playwright = None


# 注册执行器
from core.base import ExecutorRegistry

ExecutorRegistry.register("playwright_enhanced", EnhancedPlaywrightExecutor())
