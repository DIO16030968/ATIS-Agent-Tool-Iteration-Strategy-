"""
⚠️  WARNING: URL Construction Strategy (Test Version Only)
⚠️  警告: URL构造策略（仅测试版本）

This script uses URL construction strategy which is NOT the default safe strategy.
本脚本使用URL构造策略，这不是默认的安全策略。

According to ATIS Strategy Priority Guidelines (docs/STRATEGY_PRIORITY.md):
根据ATIS策略优先级规范 (docs/STRATEGY_PRIORITY.md):

1. First Priority: Click Simulation (Safe Strategy) - 第一优先: 点击模拟 (安全策略)
2. Second Priority: URL Construction (Speed Strategy, Requires Authorization) - 第二优先: URL构造 (速度策略，需授权)

⚠️  DO NOT USE in production without:
⚠️  未经以下许可请勿在生产环境使用:
   - Website anti-crawl level verified as LOW (网站反爬等级经验证为低)
   - A/B test proven success rate > 95% (A/B测试证明成功率>95%)
   - Explicit authorization from Big Boss (获得Big Boss明确授权)

⚠️  URL construction may:
⚠️  URL构造可能会导致:
   - Trigger anti-crawl mechanisms (触发反爬机制)
   - Get IP blocked (导致IP被封锁)
   - Consume IP pool resources (消耗IP池资源)
   - Fail silently without detection (静默失败无法检测)

For standard safe approach, use: fang_shenyang_click_test.py (Click Simulation)
标准安全方式请使用: fang_shenyang_click_test.py (点击模拟)

房天下沈阳租房采集测试 - 直接URL搜索 (测试版本)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from playwright.async_api import async_playwright
from core.utils.url_utils import resolve_url
from core.experience.library import ExperienceLibrary, ExecutionExperience


async def test_fang_shenyang_direct():
    """测试房天下沈阳站采集 - 直接URL搜索"""
    print("="*60)
    print("🏠 房天下沈阳租房采集测试 (直接URL)")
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
            # 步骤1: 直接访问搜索页面
            print("\n📍 步骤1: 直接访问搜索页面...")
            search_url = "https://sy.zu.fang.com/house/i31/?keyword=万锦和平里"
            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            print(f"✅ 搜索页面加载: {page.url}")
            await page.screenshot(path="/tmp/fang_sy_direct_step1.png")
            
            # 步骤2: 等待列表加载
            print("\n📍 步骤2: 等待房源列表加载...")
            await page.wait_for_timeout(3000)
            
            # 步骤3: 采集房源列表
            print("\n📍 步骤3: 采集房源列表...")
            
            # 查找房源列表项 - 根据HTML结构
            list_items = await page.query_selector_all('.houseList dl.list')
            print(f"   找到 {len(list_items)} 个房源")
            
            houses = []
            base_url = "https://sy.zu.fang.com"
            
            for i, item in enumerate(list_items[:15]):  # 采集前15个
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
                        price_text = await price_elem.text_content()
                        price = price_text.strip()
                    
                    # 户型/面积
                    layout = ""
                    layout_elem = await item.query_selector('p.font15, p[class*="font"]')
                    if layout_elem:
                        layout_text = await layout_elem.text_content()
                        layout = layout_text.strip()
                    
                    # 区域
                    area = ""
                    area_elem = await item.query_selector('.gray6 a')
                    if area_elem:
                        area = await area_elem.text_content()
                    
                    house = {
                        "index": i + 1,
                        "title": title.strip()[:60],
                        "price": price,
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
            
            # 步骤4: 采集详情页 (6-10)
            if len(houses) >= 6:
                print("\n📍 步骤4: 采集详情页(第6-10套)...")
                
                detail_results = []
                for house in houses[5:10]:
                    if not house.get("url"):
                        continue
                    
                    try:
                        print(f"   [{house['index']}] 访问: {house['title'][:30]}...")
                        await page.goto(house["url"], wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(2000)
                        
                        # 采集详情信息
                        detail = {
                            "index": house["index"],
                            "title": house["title"],
                            "url": house["url"],
                            "screenshot": f"/tmp/fang_sy_direct_detail_{house['index']}.png"
                        }
                        
                        # 获取电话
                        phone_elem = await page.query_selector('.tel, .phone, .broker-tel')
                        if phone_elem:
                            detail["phone"] = await phone_elem.text_content()
                        
                        # 获取描述
                        desc_elem = await page.query_selector('.describe, .detail, .house-info')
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
            await page.screenshot(path="/tmp/fang_sy_direct_error.png")
        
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
        "url": "https://sy.zu.fang.com/",
        "search_keyword": "万锦和平里",
        "method": "direct_url",
        "duration_ms": results.get("duration_ms", 0),
        "results": results
    }
    
    with open("/tmp/fang_sy_direct_result.json", 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    # 记录到经验库
    lib = ExperienceLibrary()
    
    list_success = results["list_page"]["success"]
    detail_success = results["detail_pages"].get("success", False)
    
    exp = ExecutionExperience.from_execution_result(
        url="https://sy.zu.fang.com/house/i31/?keyword=万锦和平里",
        policy_id="fang_shenyang_direct",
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
    print("📊 测试结果摘要")
    print("="*60)
    
    # 列表页结果
    list_data = results["list_page"]["data"]
    print(f"\n📋 列表页房源 ({len(list_data)}套):")
    for house in list_data:
        print(f"  [{house['index']}] {house['title']}")
        print(f"      💰 {house['price']} | 🏠 {house['layout'][:30]}...")
    
    # 详情页结果
    detail_data = results["detail_pages"].get("data", [])
    if detail_data:
        print(f"\n📄 详情页房源:")
        for detail in detail_data:
            if "error" in detail:
                print(f"  ❌ [{detail.get('index', '?')}] 失败: {detail['error']}")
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
║     房天下沈阳租房采集测试 (直接URL版)                        ║
║     真实测试 - 记录到经验库                                   ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # 执行测试
    results = await test_fang_shenyang_direct()
    
    # 保存结果并记录到经验库
    output, exp = save_and_record_results(results)
    
    # 打印摘要
    print_summary(results)
    
    print(f"\n📝 经验记录已创建:")
    print(f"   ID: {exp.id}")
    print(f"   成功: {exp.success}")
    print(f"   耗时: {exp.duration_ms}ms")
    
    print(f"\n💾 结果已保存: /tmp/fang_sy_direct_result.json")
    print("\n🎉 测试完成！监控面板数据已更新！")
    
    return results, exp


if __name__ == '__main__':
    results, exp = asyncio.run(main())
