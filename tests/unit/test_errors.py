"""
测试错误处理框架
"""

import pytest
from datetime import datetime
from core.errors import ErrorRecord, ErrorHandler, RetryManager
from core.base import ErrorType, ExecutionContext


class TestErrorRecord:
    """测试错误记录"""
    
    def test_error_record_creation(self):
        """测试错误记录创建"""
        context = ExecutionContext(
            url="https://example.com",
            policy_id="test_policy"
        )
        
        record = ErrorRecord(
            error_id="abc123",
            error_type=ErrorType.TIMEOUT,
            error_message="Connection timeout",
            stack_trace="Traceback...",
            context=context
        )
        
        assert record.error_id == "abc123"
        assert record.error_type == ErrorType.TIMEOUT
        assert record.resolved is False
    
    def test_error_record_from_exception(self):
        """测试从异常创建错误记录"""
        context = ExecutionContext(
            url="https://example.com",
            policy_id="test_policy"
        )
        
        try:
            raise Exception("Test error")
        except Exception as e:
            record = ErrorRecord.from_exception(
                e, ErrorType.TIMEOUT, context
            )
        
        assert record.error_type == ErrorType.TIMEOUT
        assert "Test error" in record.error_message
        assert record.stack_trace is not None


class TestErrorHandler:
    """测试错误处理器"""
    
    def test_handler_initialization(self):
        """测试处理器初始化"""
        handler = ErrorHandler()
        assert handler.error_log_path == "/tmp/atis_errors.jsonl"
    
    def test_handle_timeout_error(self):
        """测试处理超时错误"""
        handler = ErrorHandler()
        context = ExecutionContext(
            url="https://example.com",
            policy_id="test_policy"
        )
        
        error = Exception("Timeout after 30s")
        result = handler.handle(error, ErrorType.TIMEOUT, context)
        
        assert result["error_type"] == "timeout"
        assert len(result["suggestions"]) > 0
        assert result["suggestions"][0]["type"] == "adjust_timeout"
    
    def test_handle_captcha_error(self):
        """测试处理验证码错误"""
        handler = ErrorHandler()
        context = ExecutionContext(
            url="https://example.com",
            policy_id="test_policy"
        )
        
        error = Exception("Captcha detected")
        result = handler.handle(error, ErrorType.CAPTCHA_DETECTED, context)
        
        assert result["error_type"] == "captcha"
        assert result["suggestions"][0].get("requires_human") is True


class TestRetryManager:
    """测试重试管理器"""
    
    def test_retry_policy_for_timeout(self):
        """测试超时错误的重试策略"""
        manager = RetryManager()
        policy = manager.get_retry_policy(ErrorType.TIMEOUT)
        
        assert policy["max_retries"] == 2
        assert policy["backoff_factor"] == 2
    
    def test_should_retry(self):
        """测试是否应该重试"""
        manager = RetryManager()
        
        # 第1次尝试，应该重试
        assert manager.should_retry(ErrorType.TIMEOUT, 0) is True
        # 第2次尝试，应该重试
        assert manager.should_retry(ErrorType.TIMEOUT, 1) is True
        # 第3次尝试，不应该重试（超时最大2次）
        assert manager.should_retry(ErrorType.TIMEOUT, 2) is False
    
    def test_should_not_retry_captcha(self):
        """测试验证码错误不重试"""
        manager = RetryManager()
        
        # 验证码错误应该立即上报，不重试
        assert manager.should_retry(ErrorType.CAPTCHA_DETECTED, 0) is False
    
    def test_get_delay(self):
        """测试获取重试延迟"""
        manager = RetryManager()
        
        delay_0 = manager.get_delay(ErrorType.TIMEOUT, 0)
        delay_1 = manager.get_delay(ErrorType.TIMEOUT, 1)
        
        assert delay_0 == 2  # 第1次2秒
        assert delay_1 == 4  # 第2次4秒
    
    def test_get_adjustments(self):
        """测试获取调整建议"""
        manager = RetryManager()
        adjustments = manager.get_adjustments(ErrorType.NO_SUCH_ELEMENT)
        
        assert len(adjustments) > 0
        assert any(a["type"] == "use_backup_selectors" for a in adjustments)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
