"""
ATIS基础策略库

预定义的策略配置模板
"""

from typing import Dict, Any


def get_fang_zufang_policy() -> Dict[str, Any]:
    """
    房天下租房策略
    
    适用于：房天下网站租房信息采集
    """
    return {
        "version": "1.0",
        "id": "fang_zufang_detail_v1",
        "target": "fang_zufang",
        "page_type": "detail",
        "description": "房天下租房详情页采集策略",
        
        "loading": {
            "wait_strategy": "domcontentloaded",
            "timeout": 30000,
            "element_wait": ".trl-item1"
        },
        
        "timing": {
            "stay_time": [1, 3],
            "between_pages": [2, 4],
            "after_action": 0.5
        },
        
        "proxy": {
            "enabled": False,
            "server": None,
            "rotation": False
        },
        
        "anti_detection": {
            "enabled": True,
            "stealth": True,
            "random_user_agent": True,
            "random_viewport": False,
            "disable_webdriver": True
        },
        
        "extraction": {
            "selectors": {
                "title": {
                    "selector": ".title",
                    "attribute": "text",
                    "fallback": ["h1", ".house-title"]
                },
                "price": {
                    "selector": ".trl-item1 .tt",
                    "attribute": "text",
                    "transform": "extract_number"
                },
                "layout": {
                    "selector": ".trl-item1:contains('户型') .tt",
                    "attribute": "text"
                },
                "area": {
                    "selector": ".trl-item1:contains('建筑面积') .tt",
                    "attribute": "text",
                    "transform": "extract_number"
                },
                "floor": {
                    "selector": ".trl-item1:contains('楼层') .tt",
                    "attribute": "text"
                },
                "orientation": {
                    "selector": ".trl-item1:contains('朝向') .tt",
                    "attribute": "text"
                }
            },
            "rules": [
                {
                    "field": "price",
                    "pattern": "\\d+",
                    "required": True
                },
                {
                    "field": "layout",
                    "pattern": ".*室.*厅.*卫",
                    "required": True
                }
            ]
        },
        
        "retry": {
            "max_attempts": 3,
            "backoff_factor": 2,
            "retry_on": ["timeout", "network_error", "no_such_element"]
        },
        
        "custom_headers": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
        },
        
        "created_at": "2026-03-22",
        "updated_at": "2026-03-22",
        "author": "ATIS"
    }


def get_58_zufang_policy() -> Dict[str, Any]:
    """
    58同城租房策略
    
    适用于：58同城租房信息采集（需要更强的反爬措施）
    """
    return {
        "version": "1.0",
        "id": "58_zufang_detail_v1",
        "target": "58_zufang",
        "page_type": "detail",
        "description": "58同城租房详情页采集策略（强反爬）",
        
        "loading": {
            "wait_strategy": "domcontentloaded",
            "timeout": 45000,
            "element_wait": ".house-title"
        },
        
        "timing": {
            "stay_time": [3, 5],  # 58需要更长停留
            "between_pages": [5, 8],  # 间隔更长
            "after_action": 1.0
        },
        
        "proxy": {
            "enabled": True,  # 58必须使用代理
            "server": "http://proxy.example.com:8080",
            "rotation": True
        },
        
        "anti_detection": {
            "enabled": True,
            "stealth": True,
            "random_user_agent": True,
            "random_viewport": True,
            "disable_webdriver": True
        },
        
        "extraction": {
            "selectors": {
                "title": {
                    "selector": ".house-title",
                    "attribute": "text",
                    "fallback": ["h1", ".c-title"]
                },
                "price": {
                    "selector": ".c-content .price",
                    "attribute": "text",
                    "transform": "extract_number"
                },
                "room_count": {
                    "selector": ".room .main",
                    "attribute": "text"
                },
                "area": {
                    "selector": ".area .main",
                    "attribute": "text",
                    "transform": "extract_number"
                },
                "floor": {
                    "selector": ".floor .main",
                    "attribute": "text"
                },
                "direction": {
                    "selector": ".toward .main",
                    "attribute": "text"
                },
                "community": {
                    "selector": ".community .main a",
                    "attribute": "text"
                },
                "address": {
                    "selector": ".addr .main",
                    "attribute": "text"
                }
            }
        },
        
        "retry": {
            "max_attempts": 5,  # 58重试次数更多
            "backoff_factor": 2,
            "retry_on": ["timeout", "network_error", "captcha"]
        },
        
        "custom_headers": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": "https://{city}.58.com/",
        },
        
        "created_at": "2026-03-22",
        "updated_at": "2026-03-22",
        "author": "ATIS"
    }


def get_xiaohongshu_policy() -> Dict[str, Any]:
    """
    小红书策略
    
    适用于：小红书笔记信息采集
    """
    return {
        "version": "1.0",
        "id": "xiaohongshu_note_v1",
        "target": "xiaohongshu",
        "page_type": "detail",
        "description": "小红书笔记详情页采集策略",
        
        "loading": {
            "wait_strategy": "networkidle",  # 小红书需要等待JS加载
            "timeout": 30000,
            "element_wait": ".note-content"
        },
        
        "timing": {
            "stay_time": [2, 4],
            "between_pages": [3, 5],
            "after_action": 0.5
        },
        
        "proxy": {
            "enabled": False,
            "server": None,
            "rotation": False
        },
        
        "anti_detection": {
            "enabled": True,
            "stealth": True,
            "random_user_agent": True,
            "random_viewport": False,
            "disable_webdriver": True
        },
        
        "extraction": {
            "selectors": {
                "title": {
                    "selector": ".title",
                    "attribute": "text",
                    "fallback": ["h1"]
                },
                "content": {
                    "selector": ".note-content .desc",
                    "attribute": "text"
                },
                "author": {
                    "selector": ".author .name",
                    "attribute": "text"
                },
                "likes": {
                    "selector": ".like-count",
                    "attribute": "text",
                    "transform": "extract_number"
                },
                "comments": {
                    "selector": ".comment-count",
                    "attribute": "text",
                    "transform": "extract_number"
                },
                "images": {
                    "selector": ".note-content img",
                    "attribute": "src"
                }
            }
        },
        
        "retry": {
            "max_attempts": 3,
            "backoff_factor": 2,
            "retry_on": ["timeout", "network_error"]
        },
        
        "created_at": "2026-03-22",
        "updated_at": "2026-03-22",
        "author": "ATIS"
    }


# 策略模板库
POLICY_TEMPLATES = {
    "fang_zufang_detail": get_fang_zufang_policy,
    "58_zufang_detail": get_58_zufang_policy,
    "xiaohongshu_note": get_xiaohongshu_policy,
}


def get_policy_template(template_name: str) -> Dict[str, Any]:
    """
    获取策略模板
    
    Args:
        template_name: 模板名称
        
    Returns:
        策略字典
    """
    if template_name in POLICY_TEMPLATES:
        return POLICY_TEMPLATES[template_name]()
    
    raise ValueError(f"Unknown policy template: {template_name}")


def list_policy_templates() -> list:
    """列出所有可用模板"""
    return list(POLICY_TEMPLATES.keys())


def create_policy_from_template(
    template_name: str,
    policy_id: str,
    customizations: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    基于模板创建策略
    
    Args:
        template_name: 模板名称
        policy_id: 新策略ID
        customizations: 自定义配置
        
    Returns:
        新策略字典
    """
    # 获取基础模板
    policy = get_policy_template(template_name)
    
    # 更新ID
    policy["id"] = policy_id
    policy["base_template"] = template_name
    
    # 应用自定义配置
    if customizations:
        _deep_update(policy, customizations)
    
    # 更新时间戳
    from datetime import datetime
    policy["updated_at"] = datetime.now().isoformat()
    
    return policy


def _deep_update(base_dict: Dict, update_dict: Dict):
    """深度更新字典"""
    for key, value in update_dict.items():
        if key in base_dict and isinstance(base_dict[key], dict) and isinstance(value, dict):
            _deep_update(base_dict[key], value)
        else:
            base_dict[key] = value


# 导出
__all__ = [
    "get_fang_zufang_policy",
    "get_58_zufang_policy",
    "get_xiaohongshu_policy",
    "get_policy_template",
    "list_policy_templates",
    "create_policy_from_template",
    "POLICY_TEMPLATES",
]
