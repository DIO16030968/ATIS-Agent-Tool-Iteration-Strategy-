"""
ATIS策略验证器

验证策略配置的完整性和有效性
"""

from typing import Dict, List, Any, Optional, Tuple
from pydantic import ValidationError
import re

from schemas.policy import PolicySchema


class ValidationResult:
    """验证结果"""
    
    def __init__(self):
        self.valid = True
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def add_error(self, message: str):
        """添加错误"""
        self.valid = False
        self.errors.append(message)
    
    def add_warning(self, message: str):
        """添加警告"""
        self.warnings.append(message)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "valid": self.valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
        }
    
    def __bool__(self):
        return self.valid
    
    def __str__(self):
        if self.valid:
            return "Validation passed"
        return f"Validation failed: {len(self.errors)} errors, {len(self.warnings)} warnings"


class PolicyValidator:
    """
    策略验证器
    
    多级验证：
    1. Schema验证（Pydantic）
    2. 选择器语法验证
    3. 逻辑一致性验证
    """
    
    def __init__(self):
        self._selector_cache: Dict[str, bool] = {}
    
    def validate(self, policy: Dict) -> ValidationResult:
        """
        验证策略
        
        Args:
            policy: 策略字典
            
        Returns:
            ValidationResult: 验证结果
        """
        result = ValidationResult()
        
        # 第1层：Schema验证
        self._validate_schema(policy, result)
        if not result.valid:
            return result  # Schema验证失败，停止后续验证
        
        # 第2层：选择器语法验证
        self._validate_selectors(policy, result)
        
        # 第3层：逻辑一致性验证
        self._validate_logic(policy, result)
        
        return result
    
    def validate_strict(self, policy: Dict) -> PolicySchema:
        """
        严格验证，返回PolicySchema对象
        
        Args:
            policy: 策略字典
            
        Returns:
            PolicySchema: 验证后的策略对象
            
        Raises:
            ValidationError: 验证失败时抛出
        """
        return PolicySchema(**policy)
    
    def _validate_schema(self, policy: Dict, result: ValidationResult):
        """Schema验证"""
        try:
            PolicySchema(**policy)
        except ValidationError as e:
            for error in e.errors():
                field = ".".join(str(x) for x in error["loc"])
                message = error["msg"]
                result.add_error(f"[{field}] {message}")
    
    def _validate_selectors(self, policy: Dict, result: ValidationResult):
        """选择器语法验证"""
        extraction = policy.get("extraction", {})
        selectors = extraction.get("selectors", {})
        
        for field_name, selector_config in selectors.items():
            if isinstance(selector_config, dict):
                selector = selector_config.get("selector", "")
            else:
                selector = str(selector_config)
            
            # 验证选择器语法
            is_valid, message = self._check_selector_syntax(selector)
            if not is_valid:
                result.add_error(f"[extraction.selectors.{field_name}] {message}")
            
            # 验证备用选择器
            fallbacks = selector_config.get("fallback", []) if isinstance(selector_config, dict) else []
            for i, fallback in enumerate(fallbacks):
                is_valid, message = self._check_selector_syntax(fallback)
                if not is_valid:
                    result.add_error(f"[extraction.selectors.{field_name}.fallback[{i}]] {message}")
        
        # 验证列表选择器
        list_selector = extraction.get("list_selector")
        if list_selector:
            is_valid, message = self._check_selector_syntax(list_selector)
            if not is_valid:
                result.add_error(f"[extraction.list_selector] {message}")
    
    def _validate_logic(self, policy: Dict, result: ValidationResult):
        """逻辑一致性验证"""
        
        # 1. 验证代理配置一致性
        proxy = policy.get("proxy", {})
        if proxy.get("enabled") and not proxy.get("server"):
            result.add_warning("[proxy] Proxy is enabled but server is not set")
        
        # 2. 验证等待策略和超时
        loading = policy.get("loading", {})
        timeout = loading.get("timeout", 30000)
        element_wait = loading.get("element_wait")
        
        if element_wait and timeout < 5000:
            result.add_warning(f"[loading] Short timeout ({timeout}ms) with element_wait may cause flakiness")
        
        # 3. 验证时间范围合理性
        timing = policy.get("timing", {})
        stay_time = timing.get("stay_time", [1, 3])
        between_pages = timing.get("between_pages", [2, 4])
        
        if stay_time[0] > 10:
            result.add_warning(f"[timing] Very long stay_time min ({stay_time[0]}s)")
        
        if between_pages[0] < 0.5:
            result.add_warning(f"[timing] Very short between_pages min ({between_pages[0]}s) may trigger anti-bot")
        
        # 4. 验证提取规则
        extraction = policy.get("extraction", {})
        selectors = extraction.get("selectors", {})
        rules = extraction.get("rules", [])
        
        # 检查是否有重复的字段名
        field_names = set()
        for field_name in selectors.keys():
            if field_name in field_names:
                result.add_error(f"[extraction.selectors] Duplicate field name: {field_name}")
            field_names.add(field_name)
        
        for rule in rules:
            field = rule.get("field")
            if field in field_names:
                result.add_error(f"[extraction.rules] Duplicate field name: {field}")
            field_names.add(field)
        
        # 5. 验证重试配置
        retry = policy.get("retry", {})
        max_attempts = retry.get("max_attempts", 3)
        
        if max_attempts > 10:
            result.add_warning(f"[retry] Very high max_attempts ({max_attempts}) may waste resources")
        
        if max_attempts == 0:
            result.add_warning("[retry] max_attempts is 0, no retries will be performed")
    
    def _check_selector_syntax(self, selector: str) -> Tuple[bool, str]:
        """
        检查选择器语法
        
        Returns:
            (是否有效, 错误信息)
        """
        if not selector:
            return False, "Selector is empty"
        
        if not isinstance(selector, str):
            return False, f"Selector must be string, got {type(selector)}"
        
        # 缓存检查结果
        if selector in self._selector_cache:
            if self._selector_cache[selector]:
                return True, ""
            else:
                return False, "Invalid selector syntax (cached)"
        
        # CSS选择器基本验证
        # 检查常见的语法错误
        if selector.count("[") != selector.count("]"):
            self._selector_cache[selector] = False
            return False, "Unmatched brackets in selector"
        
        if selector.count("(") != selector.count(")"):
            self._selector_cache[selector] = False
            return False, "Unmatched parentheses in selector"
        
        # 检查非法字符
        invalid_chars = ["\n", "\t"]
        for char in invalid_chars:
            if char in selector:
                self._selector_cache[selector] = False
                return False, f"Selector contains invalid characters"
        
        # 简单的CSS选择器验证
        # 允许的选择器模式：
        # - 类名：.class
        # - ID：#id
        # - 标签：div
        # - 属性：[attr=value]
        # - 组合：div.class#id[attr=value]
        
        valid_pattern = re.compile(
            r'^[\w\s\.#\[\]=\^\$\*\|~:\-\\\(\)\",\+\>\+]+$'
        )
        
        if not valid_pattern.match(selector):
            self._selector_cache[selector] = False
            return False, "Selector contains invalid characters for CSS selector"
        
        self._selector_cache[selector] = True
        return True, ""


# 便捷函数
def validate_policy(policy: Dict) -> ValidationResult:
    """便捷函数：验证策略"""
    validator = PolicyValidator()
    return validator.validate(policy)


def is_policy_valid(policy: Dict) -> bool:
    """便捷函数：检查策略是否有效"""
    result = validate_policy(policy)
    return result.valid


# 导出
__all__ = [
    "ValidationResult",
    "PolicyValidator",
    "validate_policy",
    "is_policy_valid",
]
