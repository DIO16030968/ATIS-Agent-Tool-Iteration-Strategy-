"""
房天下沈阳租房采集测试

目标: https://sy.fang.com/
流程: 首页 -> 出租 -> 搜索"万锦和平里" -> 列表页 -> 采集房源
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from playwright.async_api import async_playwright
from core.utils.url_utils import resolve_url
from core.experience.library import ExperienceLibrary, ExecutionExperience


async def test_fang_shenyang():
    """测试房天下沈阳站采集"""
    print("="*60)
    print("🏠 房天下沈阳租房采集测试")
    print("="*60)
    
    results = {
        "list_page": {"success": False, "data": [], "message": ""},
        "detail_pages": {"success": False, "data": []},
        "errors": [],
        "start_time": None,
        "end_time": None
    }
    
    import time
    start_time = time.time()
    results["start_time"] = start_time
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await context.new_page()
        
        try:
            # 步骤1: 访问房天下沈阳站
            print("\n📍 步骤1: 访问房天下沈阳站...")
            await page.goto("https://sy.fang.com/", wait_until="networkidle", timeout=30000)
            print(f"✅ 首页加载成功: {page.url}")
            await page.screenshot(path="/tmp/fang_sy_step1.png")
            
            # 步骤2: 点击"租房"
            print("\n📍 步骤2: 点击'租房'...")
            
            # 查找租房链接
            rental_link = await page.query_selector('a[href*="chuzu"], a:has-text("租房"), .nav a:has-text("租")')
            if rental_link:
                await rental_link.click()
                await page.wait_for_load_state("networkidle")
                print(f"✅ 点击成功: {page.url}")
            else:
                # 直接访问租房页面
                print("   直接访问租房页面...")
                await page.goto("https://sy.fang.com/chuzu/", wait_until="networkidle")
                print(f"✅ 租房页面: {page.url}")
            
            await page.screenshot(path="/tmp/fang_sy_step2.png")
            
            # 步骤3: 搜索"万锦和平里"
            print("\n📍 步骤3: 搜索'万锦和平里'...")
            
            # 等待页面加载完成
            await page.wait_for_timeout(2000)
            
            # 查找搜索框 - 尝试多种选择器
            search_selectors = [
                'input[name="keyword"]',
                'input[placeholder*="搜索"]',
                '.search-input input',
                '#keyword',
                'input[type="text"]',
                '.search-wrap input'
            ]
            
            search_input = None
            for selector in search_selectors:
                try:
                    search_input = await page.wait_for_selector(selector, timeout=5000)
                    if search_input:
                        print(f"   找到搜索框: {selector}")
                        break
                except:
                    continue
            
            if search_input:
                # 确保元素可见
                await search_input.scroll_into_view_if_needed()
                await search_input.fill("万锦和平里")
                print("   输入搜索关键词")
                
                # 查找搜索按钮
                search_btn = await page.query_selector('button[type="submit"], .search-btn, .btn-search, .search-button')
                if search_btn:
                    await search_btn.click()
                    await page.wait_for_load_state("networkidle")
                    print(f"✅ 搜索完成: {page.url}")
                else:
                    await search_input.press("Enter")
                    await page.wait_for_load_state("networkidle")
                    print(f"✅ 搜索完成(回车): {page.url}")
            else:
                # 直接构造搜索URL
                print("   使用URL搜索...")
                await page.goto("https://sy.zu.fang.com/house/i31/?keyword=万锦和平里", wait_until="networkidle")
                print(f"✅ 搜索页面: {page.url}")
            
            await page.wait_for_timeout(3000)
            await page.screenshot(path="/tmp/fang_sy_step3.png")
            
            # 步骤4: 采集列表页房源
            print("\n📍 步骤4: 采集列表页房源...")
            
            # 等待列表加载
            await page.wait_for_selector('.houseList, .list, .contentList', timeout=10000)
            
            # 查找房源列表项
            list_items = await page.query_selector_all('.houseList .list, .list .item, .contentList li')
            print(f"   找到 {len(list_items)} 个列表项")
            
            houses = []
            base_url = "https://sy.fang.com"
            
            for i, item in enumerate(list_items[:15]):  # 采集前15个
                try:
                    # 标题和链接
                    title_elem = await item.query_selector('.title a, h3 a, .house-title a')
                    if not title_elem:
                        continue
                    
                    title = await title_elem.text_content()
                    href = await title_elem.get_attribute('href')
                    
                    if not title or len(title.strip()) < 3:
                        continue
                    
                    # 处理相对URL
                    if href and not href.startswith('http'):
                        href = resolve_url(base_url, href)
                    
                    # 价格
                    price = ""
                    price_elem = await item.query_selector('.price, .money, .rent')
                    if price_elem:
                        price = await price_elem.text_content()
                    
                    # 户型/面积
                    layout = ""
                    layout_elem = await item.query_selector('.room, .layout, .hx')
                    if layout_elem:
                        layout = await layout_elem.text_content()
                    
                    house = {
                        "index": i + 1,
                        "title": title.strip()[:60],
                        "price": price.strip() if price else "",
                        "layout": layout.strip() if layout else "",
                        "url": href
                    }
                    houses.append(house)
                    print(f"   [{i+1}] {house['title'][:35]}... {house['price']}")
                    
                except Exception as e:
                    print(f"   [{i+1}] 解析失败: {e}")
                    continue
            
            results["list_page"]["success"] = len(houses) > 0
            results["list_page"]["data"] = houses[:5]
            results["list_page"]["count"] = len(houses)
            results["list_page"]["message"] = f"找到 {len(houses)} 套房源"
            
            print(f"\n✅ 列表页采集完成: {len(houses)} 套房源")
            
            # 步骤5: 采集详情页 (6-10)
            if len(houses) >= 6:
                print("\n📍 步骤5: 采集详情页(第6-10套)...")
                
                detail_results = []
                for house in houses[5:10]:
                    if not house.get("url"):
                        continue
                    
                    try:
                        print(f"   [{house['index']}] 访问详情: {house['title'][:30]}...")
                        await page.goto(house["url"], wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(2000)
                        
                        # 采集详情信息
                        detail = {
                            "index": house["index"],
                            "title": house["title"],
                            "url": house["url"],
                            "screenshot": f"/tmp/fang_sy_detail_{house['index']}.png"
                        }
                        
                        # 获取电话
                        phone_elem = await page.query_selector('.tel, .phone, .broker-tel, [class*="phone"]')
                        if phone_elem:
                            detail["phone"] = await phone_elem.text_content()
                        
                        # 获取描述
                        desc_elem = await page.query_selector('.describe, .detail, .house-info, [class*="desc"]')
                        if desc_elem:
                            detail["description"] = await desc_elem.text_content()
                        
                        # 获取地址
                        addr_elem = await page.query_selector('.address, .location, [class*="addr"]')
                        if addr_elem:
                            detail["address"] = await addr_elem.text_content()
                        
                        await page.screenshot(path=detail["screenshot"])
                        detail_results.append(detail)
                        print(f"       ✅ 成功")
                        
                    except Exception as e:
                        print(f"       ❌ 失败: {e}")
                        detail_results.append({
                            "index": house["index"],
                            "title": house["title"],
                            "error": str(e)
                        })
                
                results["detail_pages"]["success"] = len([d for d in detail_results if "error" not in d]) > 0
                results["detail_pages"]["data"] = detail_results
                results["detail_pages"]["count"] = len(detail_results)
                
                success_count = len([d for d in detail_results if "error" not in d])
                print(f"\n✅ 详情页采集完成: {success_count}/{len(detail_results)} 套成功")
            else:
                results["list_page"]["message"] += " (房源不足6套，跳过详情页)"
            
        except Exception as e:
            print(f"\n❌ 测试失败: {e}")
            results["errors"].append(str(e))
            await page.screenshot(path="/tmp/fang_sy_error.png")
        
        finally:
            await browser.close()
    
    end_time = time.time()
    results["end_time"] = end_time
    results["duration_ms"] = int((end_time - start_time) * 1000)
    
    return results


def save_and_record_results(results):
    """保存结果并记录到经验库"""
    import json
    from datetime import datetime
    
    # 保存JSON结果
    output = {
        "timestamp": datetime.now().isoformat(),
        "target": "房天下沈阳租房",
        "url": "https://sy.fang.com/",
        "search_keyword": "万锦和平里",
        "duration_ms": results.get("duration_ms", 0),
        "results": results
    }
    
    with open("/tmp/fang_sy_result.json", 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    # 记录到经验库
    lib = ExperienceLibrary()
    
    list_success = results["list_page"]["success"]
    detail_success = results["detail_pages"].get("success", False)
    total_extracted = len(results["list_page"]["data"]) + len(results["detail_pages"].get("data", []))
    
    exp = ExecutionExperience.from_execution_result(
        url="https://sy.fang.com/chuzu/?keyword=万锦和平里",
        policy_id="fang_shenyang_list",
        executor_name="playwright",
        success=list_success and detail_success,
        duration_ms=results.get("duration_ms", 0),
        error_message="; ".join(results["errors"]) if results["errors"] else None
    )
    
    lib.add_experience(exp)
    
    return output, exp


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
        print(f"      💰 {house['price']} | 🏠 {house['layout']}")
    
    # 详情页结果
    detail_data = results["detail_pages"].get("data", [])
    if detail_data:
        print(f"\n📄 详情页房源:")
        for detail in detail_data:
            if "error" in detail:
                print(f"  ❌ [{detail['index']}] 失败: {detail['error']}")
            else:
                print(f"  ✅ [{detail['index']}] {detail['title'][:30]}...")
    
    # 统计
    duration = results.get("duration_ms", 0)
    print(f"\n⏱️  耗时: {duration}ms")
    print(f"📦 总提取: {len(list_data) + len(detail_data)} 条")
    
    if results["errors"]:
        print(f"\n⚠️  错误: {results['errors']}")
    
    print("="*60)


async def main():
    """主函数"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║     房天下沈阳租房采集测试                                    ║
║     真实测试 - 记录到经验库                                   ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # 执行测试
    results = await test_fang_shenyang()
    
    # 保存结果并记录到经验库
    output, exp = save_and_record_results(results)
    
    # 打印摘要
    print_summary(results)
    
    print(f"\n📝 经验记录已创建:")
    print(f"   ID: {exp.id}")
    print(f"   成功: {exp.success}")
    print(f"   提取: {exp.extracted_count} 条")
    print(f"   耗时: {exp.duration_ms}ms")
    
    print(f"\n💾 结果已保存: /tmp/fang_sy_result.json")
    print("\n🎉 测试完成！监控面板数据已更新！")
    
    return results, exp


if __name__ == '__main__':
    results, exp = asyncio.run(main())
