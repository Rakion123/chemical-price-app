"""
生意社(100ppi.com)化工原材料价格爬虫
数据来源: https://www.100ppi.com/mprice/mlist-1-14-1.html
使用Playwright绕过安全检查
"""
import re
import asyncio
from datetime import datetime
from typing import List, Dict, Optional

from playwright.async_api import async_playwright


class ShengyisheScraper:
    """生意社化工价格爬虫"""
    
    BASE_URL = 'https://www.100ppi.com'
    LIST_URL = 'https://www.100ppi.com/mprice/mlist-1-14-{}.html'
    
    def __init__(self, timeout: int = 60000):
        self.timeout = timeout
    
    def parse_price(self, price_str: str) -> Optional[float]:
        """解析价格字符串，提取数值"""
        if not price_str:
            return None
        # 提取数字（支持小数）
        match = re.search(r'([\d,]+\.?\d*)', price_str.replace(',', ''))
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                return None
        return None
    
    async def scrape_page_async(self, page_num: int = 1) -> List[Dict]:
        """异步爬取单页数据"""
        url = self.LIST_URL.format(page_num)
        print(f"  正在爬取: {url}")
        
        results = []
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1920, 'height': 1080}
            )
            page = await context.new_page()
            
            try:
                # 访问页面
                await page.goto(url, timeout=self.timeout, wait_until='networkidle')
                await asyncio.sleep(1)
                
                # 获取所有表格行
                rows = await page.query_selector_all('table tr')
                
                for row in rows:
                    try:
                        cells = await row.query_selector_all('td')
                        if len(cells) < 5:
                            continue
                        
                        # 商品名称 (第一个单元格)
                        name_cell = cells[0]
                        name = await name_cell.text_content()
                        name = name.strip() if name else None
                        
                        if not name or name == '商品名称':
                            continue
                        
                        # 获取链接
                        link = await name_cell.query_selector('a')
                        href = await link.get_attribute('href') if link else None
                        detail_url = self.BASE_URL + href if href else None
                        
                        # 规格 (第二个单元格)
                        spec_cell = cells[1] if len(cells) > 1 else None
                        specification = await spec_cell.text_content() if spec_cell else None
                        specification = specification.strip() if specification else None
                        
                        # 品牌/产地 (第三个单元格)
                        brand_cell = cells[2] if len(cells) > 2 else None
                        brand = await brand_cell.text_content() if brand_cell else None
                        brand = brand.strip() if brand else None
                        
                        # 报价 (第四个单元格)
                        price_cell = cells[3] if len(cells) > 3 else None
                        price_str = await price_cell.text_content() if price_cell else None
                        price = self.parse_price(price_str)
                        
                        if price is None or price <= 0:
                            continue
                        
                        # 报价类型 (第五个单元格)
                        type_cell = cells[4] if len(cells) > 4 else None
                        price_type = await type_cell.text_content() if type_cell else None
                        price_type = price_type.strip() if price_type else '市场价'
                        
                        # 交货地 (第六个单元格)
                        region_cell = cells[5] if len(cells) > 5 else None
                        region = await region_cell.text_content() if region_cell else None
                        region = region.strip() if region else None
                        
                        # 交易商 (第七个单元格)
                        supplier_cell = cells[6] if len(cells) > 6 else None
                        supplier = await supplier_cell.text_content() if supplier_cell else None
                        supplier = supplier.strip() if supplier else None
                        
                        # 发布时间 (第八个单元格)
                        date_cell = cells[7] if len(cells) > 7 else None
                        date_str = await date_cell.text_content() if date_cell else None
                        date_str = date_str.strip() if date_str else None
                        
                        results.append({
                            'name': name,
                            'specification': specification,
                            'brand': brand,
                            'price': price,
                            'price_type': price_type,
                            'region': region,
                            'supplier': supplier,
                            'date': date_str,
                            'source_url': detail_url
                        })
                        
                    except Exception as e:
                        continue
                
            except Exception as e:
                print(f"  页面加载失败: {e}")
            finally:
                await browser.close()
        
        print(f"  获取到 {len(results)} 条数据")
        return results
    
    def scrape(self, pages: int = 3) -> List[Dict]:
        """
        爬取多页数据
        
        Args:
            pages: 要爬取的页数，默认3页
        
        Returns:
            价格数据列表
        """
        all_results = []
        seen = set()  # 用于去重
        
        async def run():
            for page in range(1, pages + 1):
                items = await self.scrape_page_async(page)
                
                for item in items:
                    # 生成唯一键用于去重
                    key = f"{item['name']}|{item['specification']}|{item['supplier']}|{item['date']}"
                    if key not in seen:
                        seen.add(key)
                        all_results.append(item)
        
        # 运行异步任务
        asyncio.run(run())
        
        print(f"\n生意社爬取完成，共获取 {len(all_results)} 条去重后数据")
        return all_results


def main():
    """测试爬虫"""
    scraper = ShengyisheScraper()
    data = scraper.scrape(pages=2)
    
    print("\n前5条数据:")
    for i, item in enumerate(data[:5], 1):
        print(f"\n{i}. {item['name']}")
        print(f"   规格: {item['specification']}")
        print(f"   品牌: {item['brand']}")
        print(f"   价格: {item['price']} 元/吨")
        print(f"   地区: {item['region']}")
        print(f"   供应商: {item['supplier']}")
        print(f"   日期: {item['date']}")


if __name__ == '__main__':
    main()
