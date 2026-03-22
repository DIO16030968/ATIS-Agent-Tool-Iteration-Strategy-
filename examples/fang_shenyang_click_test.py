"""
房天下沈阳租房采集测试 - 点击模拟方式 (标准策略)

遵循ATIS策略优先级规范:
- 第一优先: 点击模拟策略 (安全策略)
- 第二优先: URL构造策略 (需授权)

文档: docs/STRATEGY_PRIORITY.md
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
import random  # 新增：随机延迟
from playwright.async_api import async_playwright
from core.utils.url_utils import resolve_url
from core.utils.load_strategy import get_load_config  # 新增：智能加载策略
from core.experience.library import ExperienceLibrary, ExecutionExperience


async def test_fang_shenyang_click():
    """测试房天下沈阳站采集 - 点击模拟方式 (标准策略)"""
    print("="*60)
    print("🏠 房天下沈阳租房采集测试 (点击模拟 - 标准策略)")
    print("="*60)
    
    # 搜索关键词
    keyword = "城开中心"
    
    results = {
        "list_page": {"success": False, "data": [], "message": ""},
        "detail_pages": {"success": False, "data": []},
        "errors": [],
        "start_time": None,
        "end_time": None,
        "keyword": keyword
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
            # 步骤1: 访问房天下沈阳站 (使用智能加载策略)
            print("\n📍 步骤1: 访问房天下沈阳站...")
            config = get_load_config("list", "text")  # 列表页文本采集
            print(f"   加载策略: {config['wait_until']}, 超时: {config['timeout']}ms")
            await page.goto("https://sy.fang.com/", wait_until=config['wait_until'], timeout=config['timeout'])
            print(f"✅ 首页加载成功: {page.url}")
            
            # 随机延迟 1000-5000ms
            delay = random.randint(1000, 5000)
            print(f"   随机延迟 {delay}ms...")
            await page.wait_for_timeout(delay)
            
            await page.screenshot(path="/tmp/fang_sy_click_step1.png")
            
            # 步骤2: 点击"租房"链接
            print("\n📍 步骤2: 点击'租房'链接...")
            
            # 查找租房链接
            rental_link = await page.wait_for_selector(
                'a[href*="zu"], a:has-text("租房"), .nav a:has-text("租")',
                timeout=10000
            )
            
            if rental_link:
                await rental_link.click()
                await page.wait_for_load_state("networkidle")
                print(f"✅ 点击成功，当前URL: {page.url}")
                
                # 随机延迟 1000-5000ms
                delay = random.randint(1000, 5000)
                print(f"   随机延迟 {delay}ms...")
                await page.wait_for_timeout(delay)
            else:
                raise Exception("未找到租房链接")
            
            await page.screenshot(path="/tmp/fang_sy_click_step2.png")
            
            # 步骤3: 点击搜索框并输入关键词
            print("\n📍 步骤3: 搜索'万锦和平里'...")
            
            # 等待搜索框出现
            search_input = await page.wait_for_selector(
                '#input_key, .searchbox input, input[placeholder*="关键字"]',
                timeout=10000
            )
            
            if search_input:
                # 先点击搜索框激活
                await search_input.click()
                await page.wait_for_timeout(500)
                
                # 清除可能的placeholder
                await search_input.fill("")
                await page.wait_for_timeout(200)
                
                # 输入关键词
                await search_input.fill(keyword)
                print(f"   输入搜索关键词: {keyword}")
                
                # 查找搜索按钮
                search_btn = await page.wait_for_selector(
                    '#rentid_39, .btn-search, input[type="submit"], button:has-text("搜索")',
                    timeout=5000
                )
                
                if search_btn:
                    await search_btn.click()
                    await page.wait_for_load_state("networkidle")
                    print(f"✅ 搜索完成: {page.url}")
                else:
                    # 回车搜索
                    await search_input.press("Enter")
                    await page.wait_for_load_state("networkidle")
                    print(f"✅ 搜索完成(回车): {page.url}")
                
                # 随机延迟 1000-5000ms
                delay = random.randint(1000, 5000)
                print(f"   随机延迟 {delay}ms...")
                await page.wait_for_timeout(delay)
            else:
                raise Exception("未找到搜索框")
            
            await page.wait_for_timeout(3000)
            await page.screenshot(path="/tmp/fang_sy_click_step3.png")
            
            # 步骤4: 采集列表页房源
            print("\n📍 步骤4: 采集房源列表...")
            
            # 等待列表加载
            await page.wait_for_selector('.houseList, .list', timeout=15000)
            
            # 查找房源列表项
            list_items = await page.query_selector_all('.houseList dl.list, .list .item')
            print(f"   找到 {len(list_items)} 个房源")
            
            houses = []
            base_url = "https://sy.zu.fang.com"
            
            for i, item in enumerate(list_items[:15]):
                try:
                    # 标题和链接
                    title_elem = await item.query_selector('.title a')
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
                    price_elem = await item.query_selector('.price')
                    if price_elem:
                        price = await price_elem.text_content()
                    
                    # 户型
                    layout = ""
                    layout_elem = await item.query_selector('p.font15')
                    if layout_elem:
                        layout = await layout_elem.text_content()
                    
                    # 区域
                    area = ""
                    area_elem = await item.query_selector('.gray6 a')
                    if area_elem:
                        area = await area_elem.text_content()
                    
                    house = {
                        "index": i + 1,
                        "title": title.strip()[:60],
                        "price": price.strip() if price else "",
                        "layout": layout[:50] if layout else "",
                        "area": area.strip() if area else "",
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
                    
                    # 随机延迟 1000-5000ms
                    delay = random.randint(1000, 5000)
                    print(f"   随机延迟 {delay}ms...")
                    await page.wait_for_timeout(delay)
                    
                    try:
                        print(f"   [{house['index']}] 访问: {house['title'][:30]}...")
                        
                        # 访问详情页 - 带重试机制和智能加载策略
                        success = False
                        for attempt in range(2):  # 尝试2次
                            try:
                                # 详情页文本采集，使用domcontentloaded
                                detail_config = get_load_config("detail", "text")
                                print(f"       加载策略: {detail_config['wait_until']}, 超时: {detail_config['timeout']}ms")
                                await page.goto(house["url"], wait_until=detail_config['wait_until'], timeout=detail_config['timeout'])
                                success = True
                                break
                            except Exception as e:
                                if attempt == 0:
                                    print(f"       第1次失败，等待重试...")
                                    retry_delay = random.randint(3000, 5000)
                                    await page.wait_for_timeout(retry_delay)
                                else:
                                    raise e
                        
                        if not success:
                            raise Exception("两次尝试都失败")
                        
                        await page.wait_for_timeout(2000)
                        
                        detail = {
                            "index": house["index"],
                            "title": house["title"],
                            "url": house["url"],
                            "screenshot": f"/tmp/fang_sy_click_detail_{house['index']}.png"
                        }
                        
                        # 获取电话
                        phone_elem = await page.query_selector('.tel, .phone')
                        if phone_elem:
                            detail["phone"] = await phone_elem.text_content()
                        
                        # 获取描述
                        desc_elem = await page.query_selector('.describe, .detail')
                        if desc_elem:
                            detail["description"] = await desc_elem.text_content()
                        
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
                
                success_count = len([d for d in detail_results if "error" not in d])
                results["detail_pages"]["success"] = success_count > 0
                results["detail_pages"]["data"] = detail_results
                results["detail_pages"]["count"] = len(detail_results)
                
                print(f"\n✅ 详情页采集完成: {success_count}/{len(detail_results)} 套成功")
            else:
                results["list_page"]["message"] += " (房源不足6套，跳过详情页)"
            
        except Exception as e:
            print(f"\n❌ 测试失败: {e}")
            results["errors"].append(str(e))
            await page.screenshot(path="/tmp/fang_sy_click_error.png")
        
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
    
    keyword = results.get("keyword", "城开中心")
    
    output = {
        "timestamp": datetime.now().isoformat(),
        "target": "房天下沈阳租房",
        "url": "https://sy.fang.com/",
        "search_keyword": keyword,
        "method": "click_simulation",  # 标准策略
        "strategy": "safe_first",       # 安全优先
        "optimization": "20s_timeout_random_delay_1retry",  # 优化配置
        "duration_ms": results.get("duration_ms", 0),
        "results": results
    }
    
    with open("/tmp/fang_sy_click_result.json", 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    # 记录到经验库
    lib = ExperienceLibrary()
    
    list_success = results["list_page"]["success"]
    
    exp = ExecutionExperience.from_execution_result(
        url=f"https://sy.fang.com/chuzu/?keyword={keyword}",
        policy_id="fang_shenyang_click_optimized",
        executor_name="playwright",
        success=list_success,
        duration_ms=results.get("duration_ms", 0),
        error_message="; ".join(results["errors"]) if results["errors"] else None
    )
    
    lib.add_experience(exp)
    
    return output, exp


def print_summary(results):
    """打印测试摘要"""
    print("\n" + "="*60)
    print("📊 测试结果摘要 (点击模拟策略)")
    print("="*60)
    
    list_data = results["list_page"]["data"]
    print(f"\n📋 列表页房源 ({len(list_data)}套):")
    for house in list_data:
        print(f"  [{house['index']}] {house['title']}")
        print(f"      💰 {house['price']} | 🏠 {house['layout'][:30]}...")
    
    detail_data = results["detail_pages"].get("data", [])
    if detail_data:
        print(f"\n📄 详情页房源:")
        for detail in detail_data:
            if "error" in detail:
                print(f"  ❌ [{detail.get('index', '?')}] 失败: {detail['error']}")
            else:
                print(f"  ✅ [{detail['index']}] {detail['title'][:30]}...")
    
    duration = results.get("duration_ms", 0)
    print(f"\n⏱️  耗时: {duration}ms")
    print(f"📦 总提取: {len(list_data) + len(detail_data)} 条")
    print(f"🔒 策略: 点击模拟 (安全优先)")
    
    if results["errors"]:
        print(f"\n⚠️  错误: {results['errors']}")
    
    print("="*60)


async def main():
    """主函数"""
    keyword = "城开中心"
    print(f"""
╔═══════════════════════════════════════════════════════════════╗
║     房天下沈阳租房采集测试 (点击模拟 - 标准策略)              ║
║     关键词: {keyword}                                    ║
║     优化: 20秒超时 + 1-5秒随机延迟 + 1次重试                 ║
║     遵循ATIS策略优先级规范: 安全优先，点击优先               ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # 执行测试
    results = await test_fang_shenyang_click()
    
    # 保存结果并记录到经验库
    output, exp = save_and_record_results(results)
    
    # 打印摘要
    print_summary(results)
    
    print(f"\n📝 经验记录已创建:")
    print(f"   ID: {exp.id}")
    print(f"   成功: {exp.success}")
    print(f"   耗时: {exp.duration_ms}ms")
    print(f"   策略: 点击模拟 (安全优先)")
    
    print(f"\n💾 结果已保存: /tmp/fang_sy_click_result.json")
    print("\n🎉 测试完成！使用标准安全策略！")
    
    return results, exp


if __name__ == '__main__':
    results, exp = asyncio.run(main())
