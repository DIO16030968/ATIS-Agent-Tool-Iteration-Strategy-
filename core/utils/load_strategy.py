"""
ATIS 智能加载策略切换器

根据采集需求自动切换 domcontentloaded 和 networkidle
"""

from enum import Enum
from typing import Optional


class LoadStrategy(Enum):
    """页面加载策略"""
    DOM_CONTENT_LOADED = "domcontentloaded"  # 快速，适合文本
    NETWORK_IDLE = "networkidle"              # 完整，适合图片/视频
    LOAD = "load"                             # 中等，适合一般场景
    COMMIT = "commit"                         # 最快，仅导航开始


class SmartLoadStrategy:
    """
    智能加载策略选择器
    
    根据采集需求自动选择最优加载策略
    """
    
    @staticmethod
    def select_strategy(
        require_images: bool = False,
        require_videos: bool = False,
        require_screenshot: bool = False,
        is_detail_page: bool = False,
        website_speed: str = "normal"
    ) -> LoadStrategy:
        """
        选择最优加载策略
        
        Args:
            require_images: 是否需要采集图片
            require_videos: 是否需要采集视频
            require_screenshot: 是否需要完整截图
            is_detail_page: 是否是详情页（通常资源更多）
            website_speed: 网站速度 (fast/normal/slow)
        
        Returns:
            LoadStrategy: 推荐的加载策略
        """
        
        # 如果需要截图，必须用 networkidle
        if require_screenshot:
            return LoadStrategy.NETWORK_IDLE
        
        # 如果需要视频，需要完整加载
        if require_videos:
            return LoadStrategy.NETWORK_IDLE
        
        # 如果需要图片
        if require_images:
            # 详情页图片较多，视情况而定
            if is_detail_page and website_speed == "slow":
                return LoadStrategy.LOAD  # 折中方案
            return LoadStrategy.NETWORK_IDLE
        
        # 纯文本采集
        return LoadStrategy.DOM_CONTENT_LOADED
    
    @staticmethod
    def get_timeout(strategy: LoadStrategy, website_speed: str = "normal") -> int:
        """
        获取推荐的超时时间（毫秒）
        
        Args:
            strategy: 加载策略
            website_speed: 网站速度
        
        Returns:
            int: 超时时间（毫秒）
        """
        base_timeouts = {
            LoadStrategy.COMMIT: 10000,              # 10秒
            LoadStrategy.DOM_CONTENT_LOADED: 20000,  # 20秒
            LoadStrategy.LOAD: 30000,                # 30秒
            LoadStrategy.NETWORK_IDLE: 60000,        # 60秒
        }
        
        base = base_timeouts.get(strategy, 30000)
        
        # 根据网站速度调整
        speed_multipliers = {
            "fast": 0.7,
            "normal": 1.0,
            "slow": 1.5
        }
        
        multiplier = speed_multipliers.get(website_speed, 1.0)
        return int(base * multiplier)
    
    @staticmethod
    def analyze_website_speed(
        avg_response_time_ms: float,
        timeout_count: int,
        total_requests: int
    ) -> str:
        """
        分析网站速度等级
        
        Args:
            avg_response_time_ms: 平均响应时间
            timeout_count: 超时次数
            total_requests: 总请求数
        
        Returns:
            str: 速度等级 (fast/normal/slow)
        """
        if total_requests == 0:
            return "normal"
        
        timeout_rate = timeout_count / total_requests
        
        if avg_response_time_ms < 5000 and timeout_rate < 0.1:
            return "fast"
        elif avg_response_time_ms > 15000 or timeout_rate > 0.3:
            return "slow"
        else:
            return "normal"


class PageLoadConfig:
    """
    页面加载配置
    
    预定义常见场景的加载配置
    """
    
    # 列表页采集（只需文本）
    LIST_PAGE_TEXT = {
        "strategy": LoadStrategy.DOM_CONTENT_LOADED,
        "timeout": 20000,
        "require_images": False,
        "description": "列表页文本采集 - 快速"
    }
    
    # 列表页采集（需要图片）
    LIST_PAGE_WITH_IMAGES = {
        "strategy": LoadStrategy.LOAD,
        "timeout": 30000,
        "require_images": True,
        "description": "列表页带图片 - 中等"
    }
    
    # 详情页采集（只需文本）
    DETAIL_PAGE_TEXT = {
        "strategy": LoadStrategy.DOM_CONTENT_LOADED,
        "timeout": 20000,
        "require_images": False,
        "description": "详情页文本 - 快速"
    }
    
    # 详情页采集（需要图片）
    DETAIL_PAGE_WITH_IMAGES = {
        "strategy": LoadStrategy.NETWORK_IDLE,
        "timeout": 60000,
        "require_images": True,
        "description": "详情页带图片 - 完整"
    }
    
    # 详情页采集（需要截图）
    DETAIL_PAGE_SCREENSHOT = {
        "strategy": LoadStrategy.NETWORK_IDLE,
        "timeout": 60000,
        "require_screenshot": True,
        "description": "详情页截图 - 完整等待"
    }
    
    # 视频页面
    VIDEO_PAGE = {
        "strategy": LoadStrategy.NETWORK_IDLE,
        "timeout": 90000,
        "require_videos": True,
        "description": "视频页面 - 最长等待"
    }


# 便捷函数
def get_load_config(
    page_type: str = "list",  # list/detail
    content_type: str = "text",  # text/images/video/screenshot
    website_speed: str = "normal"
) -> dict:
    """
    获取推荐的加载配置
    
    Args:
        page_type: 页面类型 (list/detail)
        content_type: 内容类型 (text/images/video/screenshot)
        website_speed: 网站速度
    
    Returns:
        dict: 配置参数
    """
    selector = SmartLoadStrategy()
    
    require_images = content_type in ["images", "screenshot"]
    require_videos = content_type == "video"
    require_screenshot = content_type == "screenshot"
    is_detail_page = page_type == "detail"
    
    strategy = selector.select_strategy(
        require_images=require_images,
        require_videos=require_videos,
        require_screenshot=require_screenshot,
        is_detail_page=is_detail_page,
        website_speed=website_speed
    )
    
    timeout = selector.get_timeout(strategy, website_speed)
    
    return {
        "wait_until": strategy.value,
        "timeout": timeout,
        "strategy": strategy,
        "description": f"{page_type}页-{content_type}采集"
    }


# 使用示例
if __name__ == "__main__":
    print("ATIS 智能加载策略示例")
    print("=" * 60)
    
    # 示例1: 列表页文本
    config = get_load_config("list", "text")
    print(f"\n1. 列表页文本采集:")
    print(f"   策略: {config['wait_until']}")
    print(f"   超时: {config['timeout']}ms")
    
    # 示例2: 详情页截图
    config = get_load_config("detail", "screenshot")
    print(f"\n2. 详情页截图:")
    print(f"   策略: {config['wait_until']}")
    print(f"   超时: {config['timeout']}ms")
    
    # 示例3: 列表页带图片
    config = get_load_config("list", "images")
    print(f"\n3. 列表页带图片:")
    print(f"   策略: {config['wait_until']}")
    print(f"   超时: {config['timeout']}ms")
    
    # 示例4: 视频页面
    config = get_load_config("detail", "video")
    print(f"\n4. 视频页面:")
    print(f"   策略: {config['wait_until']}")
    print(f"   超时: {config['timeout']}ms")
