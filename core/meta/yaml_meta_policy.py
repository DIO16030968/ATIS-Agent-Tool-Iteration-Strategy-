"""
ATIS元策略YAML配置系统

将硬编码元策略转换为YAML配置，支持热加载和版本管理
"""

import os
import yaml
import time
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from pathlib import Path
from enum import Enum
import hashlib

from core.base import ErrorType


class ConfigChangeType(str, Enum):
    """配置变更类型"""
    MULTIPLY = "multiply"           # 乘法：current * value
    ADD = "add"                     # 加法：current + value
    SET = "set"                     # 设置：直接赋值
    MAP = "map"                     # 映射：从映射表中查找
    ROTATE = "rotate"               # 轮换：使用下一个备选


@dataclass
class AdjustmentConfig:
    """调整配置"""
    type: str
    description: str
    config_changes: Optional[Dict[str, Any]] = None
    action: Optional[str] = None
    requires_human: bool = False
    
    @classmethod
    def from_dict(cls, data: Dict) -> "AdjustmentConfig":
        return cls(
            type=data.get("type", ""),
            description=data.get("description", ""),
            config_changes=data.get("config_changes"),
            action=data.get("action"),
            requires_human=data.get("requires_human", False)
        )


@dataclass
class MetaPolicyRule:
    """元策略规则"""
    error_type: str
    name: str
    description: str
    priority: int
    max_applications: int
    adjustments: List[AdjustmentConfig]
    conditions: Optional[List[Dict]] = None
    enabled: bool = True
    
    @classmethod
    def from_dict(cls, error_type: str, data: Dict) -> "MetaPolicyRule":
        return cls(
            error_type=error_type,
            name=data.get("name", ""),
            description=data.get("description", ""),
            priority=data.get("priority", 50),
            max_applications=data.get("max_applications", 3),
            adjustments=[
                AdjustmentConfig.from_dict(adj)
                for adj in data.get("adjustments", [])
            ],
            conditions=data.get("conditions"),
            enabled=data.get("enabled", True)
        )
    
    def to_dict(self) -> Dict:
        """转换为字典（用于保存）"""
        return {
            "name": self.name,
            "description": self.description,
            "priority": self.priority,
            "max_applications": self.max_applications,
            "adjustments": [
                {
                    "type": adj.type,
                    "description": adj.description,
                    "config_changes": adj.config_changes,
                    "action": adj.action,
                    "requires_human": adj.requires_human
                }
                for adj in self.adjustments
            ],
            "conditions": self.conditions,
            "enabled": self.enabled
        }


class MetaPolicyLoader:
    """
    元策略加载器
    
    支持从YAML文件加载元策略，热加载，版本管理
    """
    
    def __init__(
        self,
        meta_policy_dir: str = "meta_policies",
        enable_hot_reload: bool = True,
        cache_ttl: int = 60
    ):
        self.meta_policy_dir = Path(meta_policy_dir)
        self.enable_hot_reload = enable_hot_reload
        self.cache_ttl = cache_ttl
        
        self._rules: Dict[str, MetaPolicyRule] = {}
        self._file_cache: Dict[str, Dict] = {}  # path -> {mtime, hash, rules}
        self._last_load_time: float = 0
        
        # 确保目录存在
        self.meta_policy_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载默认规则
        self._load_default_rules()
    
    def _load_default_rules(self):
        """加载默认规则（如果没有YAML文件）"""
        default_file = self.meta_policy_dir / "default_rules.yaml"
        
        if not default_file.exists():
            # 创建默认规则文件
            self._create_default_rules_file(default_file)
        
        self.load_from_file(default_file)
    
    def _create_default_rules_file(self, filepath: Path):
        """创建默认规则文件"""
        default_rules = {
            "version": "1.0.0",
            "description": "默认元策略规则",
            "rules": {
                "TIMEOUT": {
                    "name": "超时错误处理",
                    "description": "页面加载超时，尝试减少等待时间或更换等待策略",
                    "priority": 100,
                    "max_applications": 3,
                    "adjustments": [
                        {
                            "type": "reduce_timeout",
                            "description": "减少超时时间到70%",
                            "config_changes": {
                                "loading.timeout": {
                                    "change_type": "multiply",
                                    "value": 0.7
                                }
                            }
                        },
                        {
                            "type": "switch_wait_strategy",
                            "description": "更换等待策略",
                            "config_changes": {
                                "loading.wait_strategy": {
                                    "change_type": "map",
                                    "mapping": {
                                        "networkidle": "domcontentloaded",
                                        "domcontentloaded": "commit",
                                        "commit": "load"
                                    }
                                }
                            }
                        }
                    ]
                },
                "NO_SUCH_ELEMENT": {
                    "name": "元素未找到处理",
                    "description": "选择器无法找到元素，尝试备用选择器或等待",
                    "priority": 90,
                    "max_applications": 3,
                    "adjustments": [
                        {
                            "type": "try_backup_selectors",
                            "description": "使用备用选择器",
                            "action": "rotate_to_next_fallback"
                        },
                        {
                            "type": "increase_delay",
                            "description": "增加等待时间",
                            "config_changes": {
                                "timing.after_action": {
                                    "change_type": "add",
                                    "value": 1.0
                                }
                            }
                        }
                    ]
                },
                "CAPTCHA_DETECTED": {
                    "name": "验证码拦截处理",
                    "description": "检测到验证码，启用反检测措施",
                    "priority": 95,
                    "max_applications": 1,
                    "adjustments": [
                        {
                            "type": "enable_proxy",
                            "description": "启用代理",
                            "config_changes": {
                                "proxy.enabled": {
                                    "change_type": "set",
                                    "value": True
                                }
                            }
                        },
                        {
                            "type": "escalate_to_human",
                            "description": "需要人工介入",
                            "requires_human": True
                        }
                    ]
                },
                "NETWORK_ERROR": {
                    "name": "网络错误处理",
                    "description": "网络连接失败，重试或更换代理",
                    "priority": 80,
                    "max_applications": 3,
                    "adjustments": [
                        {
                            "type": "switch_proxy",
                            "description": "更换代理",
                            "action": "rotate_proxy"
                        }
                    ]
                },
                "PROXY_BLOCKED": {
                    "name": "代理被封处理",
                    "description": "代理IP被封，更换代理",
                    "priority": 85,
                    "max_applications": 2,
                    "adjustments": [
                        {
                            "type": "switch_proxy",
                            "description": "更换代理",
                            "action": "rotate_proxy"
                        },
                        {
                            "type": "increase_delay",
                            "description": "增加延迟避免连续触发",
                            "config_changes": {
                                "timing.after_action": {
                                    "change_type": "add",
                                    "value": 5.0
                                }
                            }
                        }
                    ]
                },
                "DATA_EMPTY": {
                    "name": "数据为空处理",
                    "description": "提取结果为空，检查选择器或等待更长时间",
                    "priority": 70,
                    "max_applications": 2,
                    "adjustments": [
                        {
                            "type": "adjust_selector",
                            "description": "尝试备用选择器",
                            "action": "rotate_to_next_fallback"
                        }
                    ]
                },
                "UNEXPECTED_STRUCTURE": {
                    "name": "结构异常处理",
                    "description": "页面结构与预期不符",
                    "priority": 60,
                    "max_applications": 1,
                    "adjustments": [
                        {
                            "type": "switch_wait_strategy",
                            "description": "等待更长时间让页面稳定",
                            "config_changes": {
                                "timing.after_action": {
                                    "change_type": "add",
                                    "value": 3.0
                                }
                            }
                        }
                    ]
                }
            }
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            yaml.dump(default_rules, f, allow_unicode=True, sort_keys=False)
        
        print(f"📝 创建默认元策略规则文件: {filepath}")
    
    def load_from_file(self, filepath: Path) -> bool:
        """从YAML文件加载规则"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            if not data or 'rules' not in data:
                print(f"⚠️  无效的元策略文件: {filepath}")
                return False
            
            # 更新缓存
            file_stat = filepath.stat()
            file_hash = hashlib.md5(open(filepath, 'rb').read()).hexdigest()[:8]
            
            self._file_cache[str(filepath)] = {
                'mtime': file_stat.st_mtime,
                'hash': file_hash,
                'data': data
            }
            
            # 加载规则
            version = data.get('version', 'unknown')
            rules_data = data.get('rules', {})
            
            for error_type, rule_data in rules_data.items():
                rule = MetaPolicyRule.from_dict(error_type, rule_data)
                self._rules[error_type] = rule
            
            print(f"✅ 加载元策略规则: {filepath} (版本 {version}, {len(rules_data)}条规则)")
            self._last_load_time = time.time()
            return True
            
        except Exception as e:
            print(f"❌ 加载元策略文件失败: {filepath} - {e}")
            return False
    
    def check_hot_reload(self) -> bool:
        """检查并执行热加载"""
        if not self.enable_hot_reload:
            return False
        
        if time.time() - self._last_load_time < self.cache_ttl:
            return False
        
        reloaded = False
        for filepath_str, cache_info in list(self._file_cache.items()):
            filepath = Path(filepath_str)
            if not filepath.exists():
                continue
            
            current_mtime = filepath.stat().st_mtime
            if current_mtime > cache_info['mtime']:
                print(f"🔄 检测到元策略文件变化: {filepath.name}")
                if self.load_from_file(filepath):
                    reloaded = True
        
        return reloaded
    
    def get_rule(self, error_type: ErrorType) -> Optional[MetaPolicyRule]:
        """获取错误类型对应的规则"""
        # 先检查热加载
        self.check_hot_reload()
        
        error_type_str = error_type.value if isinstance(error_type, ErrorType) else str(error_type)
        return self._rules.get(error_type_str)
    
    def get_all_rules(self) -> List[MetaPolicyRule]:
        """获取所有规则"""
        self.check_hot_reload()
        return list(self._rules.values())
    
    def save_rule(self, rule: MetaPolicyRule, filepath: Optional[Path] = None):
        """保存规则到文件"""
        if filepath is None:
            filepath = self.meta_policy_dir / "custom_rules.yaml"
        
        # 读取现有文件或创建新文件
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f) or {}
        else:
            data = {
                "version": "1.0.0",
                "description": "自定义元策略规则",
                "rules": {}
            }
        
        # 更新规则
        if 'rules' not in data:
            data['rules'] = {}
        
        data['rules'][rule.error_type] = rule.to_dict()
        
        # 保存
        with open(filepath, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, allow_unicode=True, sort_keys=False)
        
        print(f"💾 保存规则到: {filepath}")
    
    def get_rules_summary(self) -> Dict[str, Any]:
        """获取规则摘要"""
        return {
            "total_rules": len(self._rules),
            "enabled_rules": sum(1 for r in self._rules.values() if r.enabled),
            "error_types": list(self._rules.keys()),
            "files_loaded": list(self._file_cache.keys())
        }


# 导出
__all__ = [
    'MetaPolicyLoader',
    'MetaPolicyRule',
    'AdjustmentConfig',
    'ConfigChangeType',
]
