"""
测试执行器基础功能
"""

import pytest
from core.base import (
    BaseExecutor, ExecutionResult, ExecutionContext,
    Policy, ErrorType, ExecutorRegistry
)
from core.executors import ScraplingExecutor, PlaywrightExecutor


class TestBaseExecutor:
    """测试基础执行器"""
    
    def test_error_type_enum(self):
        """测试错误类型枚举"""
        assert ErrorType.TIMEOUT.value == "timeout"
        assert ErrorType.NO_SUCH_ELEMENT.value == "no_such_element"
        assert ErrorType.CAPTCHA_DETECTED.value == "captcha"
    
    def test_execution_result_creation(self):
        """测试执行结果创建"""
        result = ExecutionResult(
            success=True,
            data={"title": "test"},
            duration_ms=100.0
        )
        assert result.success is True
        assert result.data["title"] == "test"
    
    def test_policy_creation(self):
        """测试策略创建"""
        policy = Policy(
            id="test_policy",
            target="test_site",
            config={"timeout": 30}
        )
        assert policy.id == "test_policy"
        assert policy.config["timeout"] == 30
    
    def test_executor_registry(self):
        """测试执行器注册表"""
        executors = ExecutorRegistry.list_executors()
        assert "scrapling" in executors
        assert "playwright" in executors


class TestScraplingExecutor:
    """测试Scrapling执行器"""
    
    def test_executor_initialization(self):
        """测试执行器初始化"""
        executor = ScraplingExecutor()
        assert executor.name == "scrapling"
        assert executor.use_browser is False
    
    def test_error_classification(self):
        """测试错误分类"""
        executor = ScraplingExecutor()
        context = ExecutionContext(url="https://example.com", policy_id="test")
        
        # 测试超时错误
        timeout_error = Exception("Connection timeout")
        error_type = executor.classify_error(timeout_error, context)
        assert error_type == ErrorType.TIMEOUT
        
        # 测试网络错误
        network_error = Exception("Network connection refused")
        error_type = executor.classify_error(network_error, context)
        assert error_type == ErrorType.NETWORK_ERROR


class TestPlaywrightExecutor:
    """测试Playwright执行器"""
    
    def test_executor_initialization(self):
        """测试执行器初始化"""
        executor = PlaywrightExecutor()
        assert executor.name == "playwright"
        assert executor.headless is True
    
    def test_error_classification(self):
        """测试错误分类"""
        executor = PlaywrightExecutor()
        context = ExecutionContext(url="https://example.com", policy_id="test")
        
        # 测试元素未找到
        element_error = Exception("Selector not found: .title")
        error_type = executor.classify_error(element_error, context)
        assert error_type == ErrorType.NO_SUCH_ELEMENT


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
