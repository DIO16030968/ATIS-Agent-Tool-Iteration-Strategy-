"""
百姓网沈阳租房采集测试 - 处理反爬验证

百姓网有安全验证页面，需要等待倒计时完成
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from playwright.async_api import async_playwright
from core.utils.url_utils import resolve_url


async def test_baixing_with_protection():
    """测试百姓网采集 - 处理反爬"""
    print("="*60)
    print("🏠 百姓网沈阳租房采集测试 (处理反爬)")
    print("="*60)
    
    results = {
        "list_page": {"success": False, "data": [], "message": ""},
        "detail_pages": {"success": False, "data": []},
        "errors": []
    }
    
    async with async_playwright() as p:
        # 启动浏览器 - 使用更真实的配置
        browser = await p.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
            ]
        )
        
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )
        
        # 注入脚本隐藏自动化特征
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
        """)
        
        page = await context.new_page()
        
        try:
            # 步骤1: 访问首页并处理验证
            print("\n📍 步骤1: 访问百姓网沈阳站...")
            await page.goto("https://shenyang.baixing.com/", wait_until="networkidle", timeout=30000)
            
            # 检查是否有验证页面
            title = await page.title()
            print(f"   页面标题: {title}")
            
            if "关注公众号提醒" in title or "安全验证" in title:
                print("   ⚠️  检测到安全验证页面，等待倒计时...")
                # 等待5秒让倒计时完成
                await page.wait_for_timeout(5000)
                
                # 尝试点击跳转按钮或等待自动跳转
                try:
                    jump_btn = await page.query_selector('#public-web-jump-button, .button-container a')
                    if jump_btn:
                        await jump_btn.click()
                        await page.wait_for_load_state("networkidle")
                        print("   ✅ 已跳过验证")
                except:
                    # 等待自动跳转
                    await page.wait_for_timeout(3000)
                    print("   ⏳ 等待自动跳转...")
            
            print(f"   当前URL: {page.url}")
            await page.screenshot(path="/tmp/baixing_v2_step1.png")
            
            # 步骤2: 直接访问出租搜索页面
            print("\n📍 步骤2: 访问出租搜索页面...")
            search_url = "https://shenyang.baixing.com/chuzu/?keyword=万锦和平里"
            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            
            # 再次检查验证
            title = await page.title()
            if "关注公众号提醒" in title:
                print("   ⚠️  再次遇到验证，等待...")
                await page.wait_for_timeout(5000)
            
            print(f"   当前URL: {page.url}")
            print(f"   页面标题: {title}")
            await page.screenshot(path="/tmp/baixing_v2_step2.png")
            
            # 步骤3: 等待页面内容加载
            print("\n📍 步骤3: 等待页面内容加载...")
            await page.wait_for_timeout(3000)
            
            # 检查页面内容
            content = await page.content()
            if "万锦" in content or "和平里" in content or "list" in content:
                print("   ✅ 页面包含房源信息")
            else:
                print("   ⚠️  页面可能仍需要验证")
                print(f"   内容长度: {len(content)}")
            
            # 步骤4: 采集房源列表
            print("\n📍 步骤4: 采集房源列表...")
            
            # 尝试多种选择器
            selectors = [
                '.list-item',
                '.listing-item', 
                'article',
                '.item',
                'li[data-aid]',
                '.media',
                '.result-list li',
                '.house-list li',
                '.content-item'
            ]
            
            houses = []
            for selector in selectors:
                items = await page.query_selector_all(selector)
                if len(items) > 0:
                    print(f"   使用选择器 '{selector}' 找到 {len(items)} 个元素")
                    
                    for i, item in enumerate(items[:10]):
                        try:
                            # 获取链接
                            link_elem = await item.query_selector('a[href]')
                            if not link_elem:
                                continue
                            
                            href = await link_elem.get_attribute('href')
                            title = await link_elem.text_content()
                            
                            if not title or len(title.strip()) < 5:
                                continue
                            
                            # 价格
                            price = ""
                            price_elem = await item.query_selector('.price, .amount, [class*="price"]')
                            if price_elem:
                                price = await price_elem.text_content()
                            
                            house = {
                                "index": i + 1,
                                "title": title.strip()[:50],
                                "price": price.strip() if price else "",
                                "url": resolve_url("https://shenyang.baixing.com", href) if href else ""
                            }
                            houses.append(house)
                            print(f"     [{i+1}] {house['title'][:30]}... {house['price']}")
                            
                        except Exception as e:
                            continue
                    
                    if len(houses) >= 5:
                        break
            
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
                        print(f"   访问: {house['title'][:30]}...")
                        await page.goto(house["url"], wait_until="domcontentloaded", timeout=15000)
                        await page.wait_for_timeout(2000)
                        
                        # 检查是否又有验证
                        title = await page.title()
                        if "关注公众号" in title:
                            print("   ⚠️ 详情页遇到验证，跳过")
                            detail_results.append({
                                "title": house["title"],
                                "error": "遇到安全验证"
                            })
                            continue
                        
                        # 采集详情信息
                        detail = {
                            "index": house["index"],
                            "title": house["title"],
                            "url": house["url"],
                            "screenshot": f"/tmp/baixing_v2_detail_{house['index']}.png"
                        }
                        
                        # 尝试获取电话
                        phone_elem = await page.query_selector('.phone, .contact-phone, [class*="phone"]')
                        if phone_elem:
                            detail["phone"] = await phone_elem.text_content()
                        
                        # 获取描述
                        desc_elem = await page.query_selector('.description, .detail-content, [class*="desc"]')
                        if desc_elem:
                            detail["description"] = await desc_elem.text_content()
                        
                        await page.screenshot(path=detail["screenshot"])
                        detail_results.append(detail)
                        print(f"   ✅ 成功")
                        
                    except Exception as e:
                        print(f"   ❌ 失败: {e}")
                        detail_results.append({
                            "title": house["title"],
                            "error": str(e)
                        })
                
                results["detail_pages"]["success"] = True
                results["detail_pages"]["data"] = detail_results
                results["detail_pages"]["count"] = len(detail_results)
            else:
                results["list_page"]["message"] += " (房源不足6套，跳过详情页采集)"
            
        except Exception as e:
            print(f"\n❌ 测试失败: {e}")
            results["errors"].append(str(e))
            await page.screenshot(path="/tmp/baixing_v2_error.png")
        
        finally:
            await browser.close()
    
    return results


def save_and_print_results(results):
    """保存并打印结果"""
    import json
    from datetime import datetime
    
    output = {
        "timestamp": datetime.now().isoformat(),
        "target": "百姓网沈阳租房",
        "url": "https://shenyang.baixing.com/",
        "search_keyword": "万锦和平里",
        "results": results
    }
    
    # 保存JSON
    with open("/tmp/baixing_v2_result.json", 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    # 打印摘要
    print("\n" + "="*60)
    print("📊 测试结果摘要")
    print("="*60)
    
    list_data = results["list_page"]["data"]
    print(f"\n📋 列表页房源 ({len(list_data)}套):")
    for house in list_data:
        print(f"  [{house['index']}] {house['title']}")
        print(f"      💰 {house['price']} | 🔗 {house['url'][:50]}...")
    
    detail_data = results["detail_pages"].get("data", [])
    if detail_data:
        print(f"\n📄 详情页房源 ({len(detail_data)}套):")
        for detail in detail_data:
            if "error" in detail:
                print(f"  ❌ [{detail.get('index', '?')}] {detail['title'][:30]}... - {detail['error']}")
            else:
                print(f"  ✅ [{detail['index']}] {detail['title'][:30]}...")
    
    print(f"\n💾 结果已保存: /tmp/baixing_v2_result.json")
    print("="*60)
    
    return output


async def main():
    """主函数"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║     百姓网沈阳租房采集测试 (v2 - 处理反爬)                     ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    results = await test_baixing_with_protection()
    output = save_and_print_results(results)
    
    # 创建经验记录
    from core.experience.library import ExecutionExperience
    
    success = results["list_page"]["success"]
    total_extracted = len(results["list_page"]["data"]) + len(results["detail_pages"].get("data", []))
    
    exp = ExecutionExperience.from_execution_result(
        url="https://shenyang.baixing.com/",
        policy_id="baixing_shenyang_v2",
        executor_name="playwright_enhanced",
        success=success,
        duration_ms=0,
        extracted_count=total_extracted,
        error_message="; ".join(results["errors"]) if results["errors"] else None
    )
    
    print(f"\n📝 经验记录:")
    print(f"   ID: {exp.id}")
    print(f"   成功: {exp.success}")
    print(f"   提取: {exp.extracted_count} 条")
    
    return results, exp


if __name__ == '__main__':
    results, exp = asyncio.run(main())
