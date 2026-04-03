"""
化工原材料价格爬取与展示应用 - Render部署版本
"""
import os
import json
from datetime import datetime
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS

from models import init_db, Product, PriceRecord, Source

app = Flask(__name__)
CORS(app)

# 配置
app.config['JSON_AS_ASCII'] = False  # 支持中文JSON响应

# 初始化数据库
init_db()


# ============ API 路由 ============

@app.route('/api/prices', methods=['GET'])
def get_prices():
    """获取价格列表"""
    keyword = request.args.get('search', '')
    page = int(request.args.get('page', 1))
    limit = int(request.args.get('limit', 50))
    offset = (page - 1) * limit
    
    prices = PriceRecord.get_latest(
        limit=limit, 
        offset=offset, 
        product_name=keyword if keyword else None
    )
    total = PriceRecord.get_count(product_name=keyword if keyword else None)
    
    return jsonify({
        'success': True,
        'data': prices,
        'pagination': {
            'page': page,
            'limit': limit,
            'total': total,
            'pages': (total + limit - 1) // limit
        }
    })


@app.route('/api/products', methods=['GET'])
def get_products():
    """获取产品列表"""
    keyword = request.args.get('search', '')
    
    if keyword:
        products = Product.search(keyword)
    else:
        products = Product.get_all()
    
    return jsonify({
        'success': True,
        'data': products
    })


@app.route('/api/products/<int:product_id>/history', methods=['GET'])
def get_product_history(product_id):
    """获取产品价格历史"""
    days = int(request.args.get('days', 30))
    history = PriceRecord.get_history(product_id, days=days)
    
    return jsonify({
        'success': True,
        'data': history
    })


@app.route('/api/sources', methods=['GET'])
def get_sources():
    """获取数据来源列表"""
    sources = Source.get_all()
    return jsonify({
        'success': True,
        'data': sources
    })


@app.route('/api/scrape', methods=['POST'])
def trigger_scrape():
    """手动触发爬取"""
    try:
        from scrapers import ShengyisheScraper
        scraper = ShengyisheScraper()
        data = scraper.scrape(pages=3)
        
        success_count = 0
        for item in data:
            try:
                product_id = Product.get_or_create(
                    name=item['name'],
                    specification=item.get('specification'),
                    unit='元/吨'
                )
                
                PriceRecord.add(
                    product_id=product_id,
                    price=item['price'],
                    source='生意社(100ppi.com)',
                    source_url=item.get('source_url'),
                    region=item.get('region'),
                    supplier=item.get('supplier'),
                    price_type=item.get('price_type', '市场价'),
                    record_date=item.get('date')
                )
                success_count += 1
            except Exception:
                pass
        
        Source.update_last_updated('生意社(100ppi.com)')
        
        return jsonify({
            'success': True,
            'message': f'爬取完成，成功 {success_count} 条',
            'results': {'total': success_count}
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """获取统计数据"""
    total_products = len(Product.get_all())
    total_records = PriceRecord.get_count()
    sources = Source.get_all()
    
    return jsonify({
        'success': True,
        'data': {
            'total_products': total_products,
            'total_records': total_records,
            'sources': sources,
            'last_update': sources[0]['last_updated'] if sources else None
        }
    })


# ============ 页面路由 ============

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
