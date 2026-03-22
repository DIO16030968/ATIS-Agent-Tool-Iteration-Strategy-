"""
ATIS策略Schema定义

使用Pydantic定义策略配置的完整Schema
"""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class WaitStrategy(str, Enum):
    """页面加载等待策略"""
    NETWORKIDLE = "networkidle"
    DOMCONTENTLOADED = "domcontentloaded"
    LOAD = "load"
    COMMIT = "commit"


class SelectorConfig(BaseModel):
    """选择器配置"""
    selector: str = Field(..., description="CSS选择器或XPath")
    attribute: str = Field("text", description="要提取的属性(text/html/src/href等)")
    transform: Optional[str] = Field(None, description="转换规则(regex/replace/strip)")
    fallback: List[str] = Field(default_factory=list, description="备用选择器列表")
    
    @field_validator('selector')
    @classmethod
    def validate_selector(cls, v):
        if not v or not isinstance(v, str):
            raise ValueError("Selector must be a non-empty string")
        return v


class LoadingConfig(BaseModel):
    """页面加载配置"""
    wait_strategy: WaitStrategy = Field(WaitStrategy.DOMCONTENTLOADED)
    timeout: int = Field(30000, ge=1000, le=120000, description="超时时间(毫秒)")
    element_wait: Optional[str] = Field(None, description="等待特定元素出现")
    
    @field_validator('timeout')
    @classmethod
    def validate_timeout(cls, v):
        if v < 1000:
            raise ValueError("Timeout must be at least 1000ms")
        return v


class TimingConfig(BaseModel):
    """时机控制配置"""
    stay_time: List[Union[int, float]] = Field(
        default_factory=lambda: [1, 3],
        description="页面停留时间范围[min, max](秒)"
    )
    between_pages: List[Union[int, float]] = Field(
        default_factory=lambda: [2, 4],
        description="页面间间隔范围[min, max](秒)"
    )
    after_action: float = Field(0.5, description="每个动作后等待时间(秒)")
    
    @field_validator('stay_time', 'between_pages')
    @classmethod
    def validate_time_range(cls, v):
        if len(v) != 2:
            raise ValueError("Time range must have exactly 2 values [min, max]")
        if v[0] > v[1]:
            raise ValueError("Min must be less than or equal to max")
        if v[0] < 0:
            raise ValueError("Time values must be non-negative")
        return v


class ProxyConfig(BaseModel):
    """代理配置"""
    enabled: bool = Field(False)
    server: Optional[str] = Field(None, description="代理服务器地址")
    username: Optional[str] = Field(None)
    password: Optional[str] = Field(None)
    rotation: bool = Field(False, description="是否轮换代理")


class AntiDetectionConfig(BaseModel):
    """反检测配置"""
    enabled: bool = Field(True)
    stealth: bool = Field(True, description="启用隐身模式")
    random_user_agent: bool = Field(True)
    random_viewport: bool = Field(False)
    disable_webdriver: bool = Field(True)


class ExtractionRule(BaseModel):
    """数据提取规则"""
    field: str = Field(..., description="字段名")
    pattern: Optional[str] = Field(None, description="匹配模式(正则或关键词)")
    selector_config: SelectorConfig
    required: bool = Field(True, description="是否必需字段")
    default_value: Optional[Any] = Field(None)


class ExtractionConfig(BaseModel):
    """数据提取配置"""
    selectors: Dict[str, SelectorConfig] = Field(default_factory=dict)
    rules: List[ExtractionRule] = Field(default_factory=list)
    list_selector: Optional[str] = Field(None, description="列表项选择器")


class RetryConfig(BaseModel):
    """重试配置"""
    max_attempts: int = Field(3, ge=0, le=10)
    backoff_factor: float = Field(2.0, ge=1.0, le=5.0)
    retry_on: List[str] = Field(
        default_factory=lambda: ["timeout", "network_error"]
    )


class PolicySchema(BaseModel):
    """
    策略配置完整Schema
    
    这是策略配置的根模型，定义了所有可配置项
    """
    
    # 基本信息
    version: str = Field("1.0", pattern=r"^\d+\.\d+$")
    id: str = Field(..., description="策略唯一标识")
    target: str = Field(..., description="目标网站标识")
    page_type: str = Field("detail", description="页面类型(list/detail/search)")
    description: Optional[str] = Field(None)
    
    # 核心配置
    loading: LoadingConfig = Field(default_factory=LoadingConfig)
    timing: TimingConfig = Field(default_factory=TimingConfig)
    proxy: ProxyConfig = Field(default_factory=ProxyConfig)
    anti_detection: AntiDetectionConfig = Field(default_factory=AntiDetectionConfig)
    extraction: ExtractionConfig = Field(default_factory=ExtractionConfig)
    retry: RetryConfig = Field(default_factory=RetryConfig)
    
    # 扩展配置
    custom_headers: Dict[str, str] = Field(default_factory=dict)
    cookies: List[Dict[str, str]] = Field(default_factory=list)
    
    # 元信息
    created_at: Optional[str] = Field(None)
    updated_at: Optional[str] = Field(None)
    author: Optional[str] = Field(None)
    
    class Config:
        json_schema_extra = {
            "example": {
                "version": "1.0",
                "id": "fang_zufang_detail_v1",
                "target": "fang_zufang",
                "page_type": "detail",
                "loading": {
                    "wait_strategy": "domcontentloaded",
                    "timeout": 30000,
                    "element_wait": ".title"
                },
                "timing": {
                    "stay_time": [1, 3],
                    "between_pages": [2, 4]
                },
                "extraction": {
                    "selectors": {
                        "title": {
                            "selector": ".title",
                            "attribute": "text",
                            "fallback": ["h1"]
                        }
                    }
                }
            }
        }


# 策略版本兼容性检查
def check_policy_compatibility(policy_dict: Dict, target_version: str = "1.0") -> bool:
    """
    检查策略版本兼容性
    
    Args:
        policy_dict: 策略字典
        target_version: 目标版本
        
    Returns:
        是否兼容
    """
    policy_version = policy_dict.get("version", "1.0")
    
    # 简单版本比较（假设版本格式为 x.y）
    try:
        policy_major, policy_minor = map(int, policy_version.split("."))
        target_major, target_minor = map(int, target_version.split("."))
        
        # 主版本必须相同
        if policy_major != target_major:
            return False
        
        # 次版本可以更高（向后兼容）
        return policy_minor >= target_minor
        
    except (ValueError, AttributeError):
        return False


# 导出
__all__ = [
    "WaitStrategy",
    "SelectorConfig",
    "LoadingConfig",
    "TimingConfig",
    "ProxyConfig",
    "AntiDetectionConfig",
    "ExtractionRule",
    "ExtractionConfig",
    "RetryConfig",
    "PolicySchema",
    "check_policy_compatibility",
]
