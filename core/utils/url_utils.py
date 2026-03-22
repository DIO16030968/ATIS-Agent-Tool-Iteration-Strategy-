"""
ATIS URL处理工具

处理URL拼接、相对路径转绝对路径等
"""

from urllib.parse import urljoin, urlparse, urlunparse
from typing import Optional


def resolve_url(base_url: str, relative_url: str) -> str:
    """
    将相对URL转换为绝对URL
    
    Args:
        base_url: 基础URL (如 https://zu.fang.com/)
        relative_url: 相对URL (如 /chuzu/3_123.html)
        
    Returns:
        str: 绝对URL
        
    Example:
        >>> resolve_url("https://zu.fang.com/", "/chuzu/3_123.html")
        "https://zu.fang.com/chuzu/3_123.html"
        
        >>> resolve_url("https://zu.fang.com/list/", "../detail/123.html")
        "https://zu.fang.com/detail/123.html"
        
        >>> resolve_url("https://zu.fang.com/", "https://zu.fang.com/chuzu/3_123.html")
        "https://zu.fang.com/chuzu/3_123.html"
    """
    # 如果已经是绝对URL，直接返回
    if relative_url.startswith(('http://', 'https://', '//')):
        if relative_url.startswith('//'):
            # protocol-relative URL
            parsed_base = urlparse(base_url)
            return f"{parsed_base.scheme}:{relative_url}"
        return relative_url
    
    # 使用urljoin处理相对路径
    absolute_url = urljoin(base_url, relative_url)
    
    return absolute_url


def normalize_url(url: str) -> str:
    """
    规范化URL
    
    - 去除尾部斜杠
    - 转换为小写scheme和host
    - 去除默认端口
    
    Args:
        url: 原始URL
        
    Returns:
        str: 规范化后的URL
    """
    parsed = urlparse(url)
    
    # scheme和host小写
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    
    # 去除默认端口
    if (scheme == 'http' and netloc.endswith(':80')) or \
       (scheme == 'https' and netloc.endswith(':443')):
        netloc = netloc.rsplit(':', 1)[0]
    
    # 去除尾部斜杠（保留根路径）
    path = parsed.path
    if path != '/' and path.endswith('/'):
        path = path[:-1]
    
    # 重新组装URL
    normalized = urlunparse((
        scheme,
        netloc,
        path,
        parsed.params,
        parsed.query,
        parsed.fragment
    ))
    
    return normalized


def extract_base_url(url: str) -> str:
    """
    从完整URL中提取基础URL (scheme + netloc)
    
    Args:
        url: 完整URL
        
    Returns:
        str: 基础URL (如 https://zu.fang.com)
    """
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def is_same_domain(url1: str, url2: str) -> bool:
    """
    检查两个URL是否属于同一域名
    
    Args:
        url1: 第一个URL
        url2: 第二个URL
        
    Returns:
        bool: 是否同一域名
    """
    domain1 = urlparse(url1).netloc.lower()
    domain2 = urlparse(url2).netloc.lower()
    return domain1 == domain2


def add_url_params(url: str, params: dict) -> str:
    """
    向URL添加查询参数
    
    Args:
        url: 原始URL
        params: 参数字典
        
    Returns:
        str: 添加参数后的URL
    """
    from urllib.parse import urlencode, parse_qs
    
    parsed = urlparse(url)
    query_dict = parse_qs(parsed.query)
    query_dict.update(params)
    
    # 将列表值转换为单个值（如果是单元素列表）
    query_dict = {
        k: v[0] if len(v) == 1 else v
        for k, v in query_dict.items()
    }
    
    new_query = urlencode(query_dict, doseq=True)
    
    return urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        new_query,
        parsed.fragment
    ))


# 导出
__all__ = [
    'resolve_url',
    'normalize_url',
    'extract_base_url',
    'is_same_domain',
    'add_url_params',
]
