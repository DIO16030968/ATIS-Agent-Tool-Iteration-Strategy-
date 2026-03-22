"""
ATIS使用示例

展示如何使用ATIS进行各种采集任务
"""

from core.client import ATISClient, quick_crawl, smart_crawl
from core.base import Policy


def example_1_simple_crawl():
    """示例1: 简单采集"""
    print("="*60)
    print("示例1: 简单采集 (Scrapling)")
    print("="*60)
    
    result = quick_crawl(
        url="https://quotes.toscrape.com/",
        selectors={
            "quote": ".quote .text::text",
            "author": ".quote .author::text"
        },
        executor="scrapling"
    )
    
    if result.success:
        print(f"✅ 采集成功!")
        print(f"Quote: {result.data.get('quote', 'N/A')}")
        print(f"Author: {result.data.get('author', 'N/A')}")
    else:
        print(f"❌ 采集失败: {result.error_message}")
    
    print()


def example_2_browser_automation():
    """示例2: 浏览器自动化"""
    print("="*60)
    print("示例2: 浏览器自动化 (Playwright)")
    print("="*60)
    
    client = ATISClient()
    
    result = client.crawl(
        url="https://quotes.toscrape.com/",
        actions=[
            {"type": "wait", "selector": ".quote"},
            {"type": "extract", "selector": ".quote .text", "field": "quote", "attribute": "text"},
            {"type": "extract", "selector": ".quote .author", "field": "author", "attribute": "text"}
        ],
        executor="playwright",
        timeout=10,
        save_screenshot=True,
        screenshot_path="/tmp/example2_screenshot.png"
    )
    
    if result.success:
        print(f"✅ 采集成功!")
        extracted = result.data.get("extracted", {})
        print(f"Quote: {extracted.get('quote', 'N/A')}")
        print(f"Author: {extracted.get('author', 'N/A')}")
        print(f"截图保存: {result.data.get('screenshot', 'N/A')}")
    else:
        print(f"❌ 采集失败: {result.error_message}")
    
    print()


def example_3_enhanced_with_proxy():
    """示例3: 使用代理的增强版采集"""
    print("="*60)
    print("示例3: 增强版采集 + 代理")
    print("="*60)
    
    client = ATISClient()
    
    # 定义策略
    policy = Policy(
        id="enhanced_policy",
        target="example_site",
        config={
            "timeout": 30000,
            "wait_strategy": "domcontentloaded",
            "headless": True
        }
    )
    
    result = client.crawl(
        url="https://quotes.toscrape.com/",
        actions=[
            {"type": "wait", "selector": ".quote"},
            {"type": "extract_all", "selector": ".quote .text", "field": "quotes", "attribute": "text"}
        ],
        executor="playwright_enhanced",
        policy=policy,
        # proxy="http://user:pass@proxy.example.com:8080",  # 如需代理，取消注释
        save_screenshot=True
    )
    
    if result.success:
        print(f"✅ 采集成功!")
        extracted = result.data.get("extracted", {})
        quotes = extracted.get("quotes", [])
        print(f"共采集 {len(quotes)} 条引用")
        for i, quote in enumerate(quotes[:3], 1):
            print(f"  {i}. {quote[:50]}...")
        
        # 性能指标
        perf = result.data.get("performance", {})
        if perf:
            print(f"\n性能指标:")
            print(f"  DNS查询: {perf.get('dns_lookup', 0)}ms")
            print(f"  页面加载: {perf.get('full_load', 0)}ms")
    else:
        print(f"❌ 采集失败: {result.error_message}")
    
    print()


def example_4_batch_crawl():
    """示例4: 批量采集"""
    print("="*60)
    print("示例4: 批量采集")
    print("="*60)
    
    client = ATISClient()
    
    urls = [
        "https://quotes.toscrape.com/page/1/",
        "https://quotes.toscrape.com/page/2/",
        "https://quotes.toscrape.com/page/3/",
    ]
    
    results = client.crawl_batch(
        urls=urls,
        selectors={
            "quotes_count": ".quote"
        },
        executor="scrapling",
        max_workers=3
    )
    
    success_count = sum(1 for r in results if r.success)
    print(f"✅ 批量采集完成: {success_count}/{len(urls)} 成功")
    
    for i, (url, result) in enumerate(zip(urls, results)):
        status = "✅" if result.success else "❌"
        print(f"  {status} [{i+1}] {url}")
    
    print()


def example_5_error_handling():
    """示例5: 错误处理"""
    print("="*60)
    print("示例5: 错误处理")
    print("="*60)
    
    # 故意访问不存在的页面
    result = quick_crawl(
        url="https://quotes.toscrape.com/nonexistent-page-404/",
        selectors={"title": "h1"},
        executor="scrapling",
        retries=1
    )
    
    if not result.success:
        print(f"❌ 预期中的失败")
        print(f"  错误类型: {result.error_type.value if result.error_type else 'N/A'}")
        print(f"  错误信息: {result.error_message}")
        print(f"  重试次数: {result.retries}")
        print(f"  耗时: {result.duration_ms:.0f}ms")
    else:
        print(f"⚠️ 意外成功 (可能页面存在)")
    
    print()


def example_6_list_executors():
    """示例6: 列出可用执行器"""
    print("="*60)
    print("示例6: 可用执行器列表")
    print("="*60)
    
    client = ATISClient()
    executors = client.list_executors()
    
    print(f"共 {len(executors)} 个执行器:")
    for i, name in enumerate(executors, 1):
        print(f"  {i}. {name}")
    
    print()


if __name__ == "__main__":
    """运行所有示例"""
    print("\n" + "="*60)
    print("ATIS 使用示例")
    print("="*60 + "\n")
    
    # 运行示例
    example_6_list_executors()  # 先列出可用执行器
    
    # 以下示例需要网络连接，可以选择性运行
    # example_1_simple_crawl()
    # example_2_browser_automation()
    # example_3_enhanced_with_proxy()
    # example_4_batch_crawl()
    # example_5_error_handling()
    
    print("="*60)
    print("示例完成!")
    print("="*60)
    print("\n提示: 取消注释示例函数调用来运行实际采集")
