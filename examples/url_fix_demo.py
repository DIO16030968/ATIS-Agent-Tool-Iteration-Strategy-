"""
ATIS URL处理问题修复验证

修复房天下详情页URL相对路径问题
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.utils.url_utils import resolve_url, extract_base_url, normalize_url


def test_url_resolution():
    """测试URL解析功能"""
    print("=" * 60)
    print("🧪 测试URL解析功能")
    print("=" * 60)
    
    test_cases = [
        # (基础URL, 相对URL, 期望结果)
        (
            "https://zu.fang.com/",
            "/chuzu/3_123.html",
            "https://zu.fang.com/chuzu/3_123.html"
        ),
        (
            "https://zu.fang.com/list/pg2/",
            "../chuzu/3_123.html",
            "https://zu.fang.com/chuzu/3_123.html"
        ),
        (
            "https://zu.fang.com/",
            "chuzu/3_123.html",
            "https://zu.fang.com/chuzu/3_123.html"
        ),
        (
            "https://zu.fang.com/",
            "https://zu.fang.com/chuzu/3_123.html",
            "https://zu.fang.com/chuzu/3_123.html"
        ),
        (
            "https://zu.fang.com/",
            "//zu.fang.com/chuzu/3_123.html",
            "https://zu.fang.com/chuzu/3_123.html"
        ),
    ]
    
    all_passed = True
    
    for base_url, relative_url, expected in test_cases:
        result = resolve_url(base_url, relative_url)
        status = "✅" if result == expected else "❌"
        
        print(f"\n{status} 测试用例:")
        print(f"   基础URL: {base_url}")
        print(f"   相对URL: {relative_url}")
        print(f"   期望结果: {expected}")
        print(f"   实际结果: {result}")
        
        if result != expected:
            all_passed = False
            print(f"   ⚠️ 结果不匹配!")
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ 所有测试通过!")
    else:
        print("❌ 部分测试失败")
    print("=" * 60)
    
    return all_passed


def test_fang_scenario():
    """测试房天下实际场景"""
    print("\n" + "=" * 60)
    print("🏠 测试房天下实际场景")
    print("=" * 60)
    
    # 模拟房天下列表页URL和详情页相对路径
    list_page_url = "https://zu.fang.com/house/i31/"
    base_url = extract_base_url(list_page_url)
    
    detail_links = [
        "/chuzu/3_42345678.html",
        "/chuzu/3_42345679.html",
        "/chuzu/3_42345680.html",
    ]
    
    print(f"\n列表页: {list_page_url}")
    print(f"基础URL: {base_url}")
    print("\n详情页链接转换:")
    
    for link in detail_links:
        absolute = resolve_url(base_url, link)
        print(f"  {link} → {absolute}")
    
    print("\n✅ 房天下场景测试完成!")
    print("=" * 60)


def demonstrate_fix():
    """演示修复方案"""
    print("\n" + "=" * 60)
    print("🔧 房天下URL问题修复方案")
    print("=" * 60)
    
    print("""
【问题描述】
房天下列表页中的详情链接是相对路径:
  - 页面中: <a href="/chuzu/3_42345678.html">房源标题</a>
  - 需要转换为: https://zu.fang.com/chuzu/3_42345678.html

【解决方案】
1. 新增核心工具: core/utils/url_utils.py
   - resolve_url(): 相对URL转绝对URL
   - extract_base_url(): 提取基础URL

2. 新增列表页策略: policies/fang_zufang_list_v1.yaml
   - 配置 base_url: "https://zu.fang.com"
   - 配置 transform: resolve_url

3. 在提取数据时自动处理:
   detail_url:
     selector: .title a
     attribute: href
     transform: resolve_url  # 自动拼接

【使用方法】
from core.utils.url_utils import resolve_url

base_url = "https://zu.fang.com/"
relative_url = "/chuzu/3_42345678.html"
absolute_url = resolve_url(base_url, relative_url)
# 结果: "https://zu.fang.com/chuzu/3_42345678.html"
""")
    print("=" * 60)


def main():
    """主函数"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║     ATIS URL问题修复验证                                      ║
║     修复房天下详情页URL相对路径问题                            ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # 运行测试
    test_url_resolution()
    test_fang_scenario()
    demonstrate_fix()
    
    print("\n" + "=" * 60)
    print("🎉 修复验证完成!")
    print("=" * 60)
    print("""
【下一步】
1. 将URL处理集成到策略提取器中
2. 测试房天下完整采集流程
3. 验证详情页URL正确性
""")


if __name__ == '__main__':
    main()
