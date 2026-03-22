"""
百姓网沈阳租房采集测试

测试目标: https://shenyang.baixing.com/
流程: 首页 -> 出租 -> 搜索"万锦和平里" -> 列表页 -> 采集房源
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from playwright.async_api import async_playwright
from core.utils.url_utils import resolve_url


async def test_baixing():
    """测试百姓网采集"""
    print("="*60)
    print("🏠 百姓网沈阳租房采集测试")
    print("="*60)
    
    results = {
        "list_page": {"success": False, "data": []},
        "detail_pages": {"success": False, "data": []},
        "errors": []
    }
    
    async with async_playwright() as p:
        # 启动浏览器
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await context.new_page()
        
        try:
            # 步骤1: 访问首页
            print("\n📍 步骤1: 访问百姓网沈阳站...")
            await page.goto("https://shenyang.baixing.com/", wait_until="networkidle", timeout=30000)
            print(f"✅ 首页加载成功: {page.url}")
            
            # 截图保存
            await page.screenshot(path="/tmp/baixing_step1_home.png")
            
            # 步骤2: 点击"出租"
            print("\n📍 步骤2: 点击'出租'分类...")
            
            # 查找出租链接
            rental_links = await page.query_selector_all('a[href*="/chuzu/"], a:has-text("出租"), .category a')
            print(f"   找到 {len(rental_links)} 个可能链接")
            
            # 尝试点击第一个包含"出租"的链接
            clicked = False
            for link in rental_links[:5]:
                text = await link.text_content()
                href = await link.get_attribute('href')
                print(f"   检查: {text} -> {href}")
                if text and ("出租" in text or "chuzu" in (href or "")):
                    await link.click()
                    await page.wait_for_load_state("networkidle")
                    clicked = True
                    print(f"✅ 点击成功，当前URL: {page.url}")
                    break
            
            if not clicked:
                # 直接访问出租页面
                print("   直接访问出租页面...")
                await page.goto("https://shenyang.baixing.com/chuzu/", wait_until="networkidle")
                print(f"✅ 出租页面加载: {page.url}")
            
            await page.screenshot(path="/tmp/baixing_step2_rental.png")
            
            # 步骤3: 搜索"万锦和平里"
            print("\n📍 步骤3: 搜索'万锦和平里'...")
            
            # 查找搜索框
            search_input = await page.query_selector('input[name="keyword"], input[placeholder*="搜索"], .search-input, #searchInput')
            if search_input:
                await search_input.fill("万锦和平里")
                print("   输入搜索关键词")
                
                # 查找搜索按钮
                search_btn = await page.query_selector('button[type="submit"], .search-btn, .btn-search, button:has-text("搜索")')
                if search_btn:
                    await search_btn.click()
                    await page.wait_for_load_state("networkidle")
                    print(f"✅ 搜索完成，当前URL: {page.url}")
                else:
                    # 按回车键
                    await search_input.press("Enter")
                    await page.wait_for_load_state("networkidle")
                    print(f"✅ 搜索完成(回车)，当前URL: {page.url}")
            else:
                # 直接构造搜索URL
                print("   使用URL搜索...")
                await page.goto("https://shenyang.baixing.com/chuzu/?keyword=万锦和平里", wait_until="networkidle")
                print(f"✅ 搜索页面加载: {page.url}")
            
            await page.screenshot(path="/tmp/baixing_step3_search.png")
            
            # 步骤4: 采集列表页房源
            print("\n📍 步骤4: 采集列表页房源...")
            
            # 等待列表加载
            await page.wait_for_timeout(2000)
            
            # 查找房源列表项
            list_items = await page.query_selector_all('.list-item, .item, [data-type="ad"], .house-item, .listing-item')
            print(f"   找到 {len(list_items)} 个列表项")
            
            houses = []
            for i, item in enumerate(list_items[:10]):  # 采集前10个
                try:
                    # 标题
                    title_elem = await item.query_selector('.title, .item-title, h3, a[href]')
                    title = await title_elem.text_content() if title_elem else ""
                    title = title.strip() if title else ""
                    
                    # 链接
                    link_elem = await item.query_selector('a[href]')
                    href = await link_elem.get_attribute('href') if link_elem else ""
                    if href and not href.startswith('http'):
                        href = resolve_url("https://shenyang.baixing.com", href)
                    
                    # 价格
                    price_elem = await item.query_selector('.price, .amount, [class*="price"]')
                    price = await price_elem.text_content() if price_elem else ""
                    
                    # 区域
                    area_elem = await item.query_selector('.area, .location, [class*="area"], [class*="location"]')
                    area = await area_elem.text_content() if area_elem else ""
                    
                    house = {
                        "index": i + 1,
                        "title": title[:50] if title else "",
                        "price": price.strip() if price else "",
                        "area": area.strip() if area else "",
                        "url": href
                    }
                    houses.append(house)
                    print(f"   [{i+1}] {house['title'][:30]}... - {house['price']}")
                    
                except Exception as e:
                    print(f"   [{i+1}] 解析失败: {e}")
                    continue
            
            results["list_page"]["success"] = True
            results["list_page"]["data"] = houses[:5]  # 前5个
            results["list_page"]["count"] = len(houses)
            
            print(f"\n✅ 列表页采集完成: {len(houses)} 套房源")
            
            # 步骤5: 采集详情页 (6-10)
            print("\n📍 步骤5: 采集详情页房源(6-10)...")
            
            detail_results = []
            for house in houses[5:10]:  # 第6-10个
                if not house.get("url"):
                    continue
                    
                try:
                    print(f"   访问详情页: {house['title'][:30]}...")
                    await page.goto(house["url"], wait_until="domcontentloaded", timeout=15000)
                    await page.wait_for_timeout(2000)
                    
                    # 采集详情
                    detail = {
                        "title": house["title"],
                        "url": house["url"],
                        "screenshot": f"/tmp/baixing_detail_{house['index']}.png"
                    }
                    
                    # 尝试获取更多信息
                    phone_elem = await page.query_selector('.phone, .contact-phone, [class*="phone"]')
                    if phone_elem:
                        detail["phone"] = await phone_elem.text_content()
                    
                    desc_elem = await page.query_selector('.description, .detail, [class*="desc"]')
                    if desc_elem:
                        detail["description"] = await desc_elem.text_content()
                    
                    await page.screenshot(path=detail["screenshot"])
                    detail_results.append(detail)
                    print(f"   ✅ 详情页采集成功")
                    
                except Exception as e:
                    print(f"   ❌ 详情页失败: {e}")
                    detail_results.append({
                        "title": house["title"],
                        "error": str(e)
                    })
            
            results["detail_pages"]["success"] = True
            results["detail_pages"]["data"] = detail_results
            results["detail_pages"]["count"] = len(detail_results)
            
            print(f"\n✅ 详情页采集完成: {len(detail_results)} 套")
            
        except Exception as e:
            print(f"\n❌ 测试失败: {e}")
            results["errors"].append(str(e))
            await page.screenshot(path="/tmp/baixing_error.png")
        
        finally:
            await browser.close()
    
    return results


def save_results(results):
    """保存测试结果"""
    import json
    from datetime import datetime
    
    output = {
        "timestamp": datetime.now().isoformat(),
        "target": "百姓网沈阳租房",
        "url": "https://shenyang.baixing.com/",
        "search_keyword": "万锦和平里",
        "results": results
    }
    
    output_file = "/tmp/baixing_test_result.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 结果已保存: {output_file}")
    return output_file


def print_summary(results):
    """打印测试摘要"""
    print("\n" + "="*60)
    print("📊 测试结果摘要")
    print("="*60)
    
    # 列表页结果
    list_data = results["list_page"]["data"]
    print(f"\n📋 列表页房源 ({len(list_data)}套):")
    for house in list_data:
        print(f"  [{house['index']}] {house['title']}")
        print(f"      💰 {house['price']} | 📍 {house['area']}")
    
    # 详情页结果
    detail_data = results["detail_pages"]["data"]
    print(f"\n📄 详情页房源 ({len(detail_data)}套):")
    for detail in detail_data:
        if "error" in detail:
            print(f"  ❌ {detail['title'][:30]}... - 失败: {detail['error']}")
        else:
            print(f"  ✅ {detail['title'][:30]}...")
    
    # 成功率
    total = len(list_data) + len(detail_data)
    success = len([d for d in detail_data if "error" not in d]) + len(list_data)
    rate = success / total * 100 if total > 0 else 0
    
    print(f"\n📈 总体成功率: {rate:.0f}% ({success}/{total})")
    
    if results["errors"]:
        print(f"\n⚠️  错误: {results['errors']}")
    
    print("="*60)


async def main():
    """主函数"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║     百姓网沈阳租房采集测试                                     ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # 运行测试
    results = await test_baixing()
    
    # 保存结果
    output_file = save_results(results)
    
    # 打印摘要
    print_summary(results)
    
    # 返回经验记录
    from core.experience.library import ExecutionExperience
    
    exp = ExecutionExperience.from_execution_result(
        url="https://shenyang.baixing.com/",
        policy_id="baixing_shenyang_test",
        executor_name="playwright",
        success=results["list_page"]["success"] and results["detail_pages"]["success"],
        duration_ms=0,  # 需要实际计算
        extracted_count=len(results["list_page"]["data"]) + len(results["detail_pages"]["data"]),
        error_message="; ".join(results["errors"]) if results["errors"] else None
    )
    
    print(f"\n📝 经验记录已创建: {exp.id}")
    print(f"   成功: {exp.success}")
    print(f"   提取: {exp.extracted_count} 条")
    
    return results, exp


if __name__ == '__main__':
    results, exp = asyncio.run(main())
