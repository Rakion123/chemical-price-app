"""
化工原材料价格数据模型 - 使用Turso HTTP API
"""
import sqlite3
import os
import json
import requests
from datetime import datetime
from contextlib import contextmanager

# Turso云数据库配置
TURSO_URL = 'https://chemical-price-rakion.aws-ap-northeast-1.turso.io'
TURSO_TOKEN = 'eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJhIjoicnciLCJpYXQiOjE3NzUxNzQxMDUsImlkIjoiMDE5ZDUwOWUtOGIwMS03NWNhLThmMTYtZDI5MDIxNDBlZjJlIiwicmlkIjoiOWJiOTU4MTMtYmYwOS00MjI1LWE2NzAtZDBlMTI5NWIwOGMxIn0.CCBPAeP9_fGh-KDj_DNKwFuTCnJhuXw03CWzErrt6326N8en2P_-7CCbFUK33lo_hP9ksaSS7D2m3c42BpPWDA'

# 本地SQLite数据库路径（备用/缓存）
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'prices.db')

# 是否使用云数据库
USE_CLOUD_DB = True


class TursoClient:
    """Turso HTTP API客户端"""
    
    def __init__(self, url, token):
        self.url = url.rstrip('/')
        self.token = token
        self.headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    
    def execute(self, sql, params=None):
        """执行单条SQL语句"""
        request_item = {'type': 'execute', 'stmt': {'sql': sql}}
        if params:
            request_item['stmt']['args'] = [{'type': 'text', 'value': str(p) if p is not None else ''} for p in params]
        
        payload = {'requests': [request_item]}
        
        try:
            response = requests.post(
                f'{self.url}/v2/pipeline',
                headers=self.headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            result = response.json()
            
            if result and result.get('results') and len(result['results']) > 0:
                return result['results'][0]
            return None
        except Exception as e:
            print(f"Turso API错误: {e}")
            return None
    
    def execute_many(self, sql_list):
        """执行多条SQL语句"""
        requests_list = []
        for item in sql_list:
            req = {'type': 'execute', 'stmt': {'sql': item['sql'] if isinstance(item, dict) else item}}
            if isinstance(item, dict) and item.get('params'):
                req['stmt']['args'] = [{'type': 'text', 'value': str(p) if p is not None else ''} for p in item['params']]
            requests_list.append(req)
        
        payload = {'requests': requests_list}
        
        try:
            response = requests.post(
                f'{self.url}/v2/pipeline',
                headers=self.headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Turso API错误: {e}")
            return None
    
    def parse_result(self, result):
        """解析查询结果为字典列表"""
        if not result or result.get('type') == 'error':
            return []
        
        response = result.get('response', {})
        if response.get('type') != 'execute':
            return []
        
        res = response.get('result', {})
        cols = [c['name'] for c in res.get('cols', [])]
        rows = res.get('rows', [])
        
        result_list = []
        for row in rows:
            values = [v.get('value', '') if isinstance(v, dict) else v for v in row]
            result_list.append(dict(zip(cols, values)))
        
        return result_list
    
    def get_last_insert_rowid(self, result):
        """获取最后插入的ID"""
        if not result or result.get('type') == 'error':
            return None
        response = result.get('response', {})
        res = response.get('result', {})
        rowid = res.get('last_insert_rowid')
        return rowid


def get_turso_client():
    """获取Turso客户端"""
    return TursoClient(TURSO_URL, TURSO_TOKEN)


def get_local_db():
    """获取本地数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    """数据库连接上下文管理器"""
    if USE_CLOUD_DB:
        yield get_turso_client()
    else:
        conn = get_local_db()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def init_db():
    """初始化数据库表结构"""
    print("数据库表已创建（通过curl初始化）")
    print("数据库初始化完成")


class Product:
    """产品模型"""
    
    @staticmethod
    def get_or_create(name, specification=None, unit='元/吨'):
        """获取或创建产品"""
        if USE_CLOUD_DB:
            client = get_turso_client()
            
            # 尝试获取现有产品
            result = client.execute(
                'SELECT id FROM products WHERE name = ? AND specification = ?',
                [name, specification or '']
            )
            
            rows = client.parse_result(result)
            if rows:
                return int(rows[0]['id'])
            
            # 创建新产品
            result = client.execute(
                'INSERT INTO products (name, specification, unit) VALUES (?, ?, ?)',
                [name, specification or '', unit]
            )
            
            return client.get_last_insert_rowid(result)
        else:
            with get_local_db() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT id FROM products WHERE name = ? AND specification = ?',
                    (name, specification)
                )
                row = cursor.fetchone()
                if row:
                    return row['id']
                cursor.execute(
                    'INSERT INTO products (name, specification, unit) VALUES (?, ?, ?)',
                    (name, specification, unit)
                )
                return cursor.lastrowid
    
    @staticmethod
    def get_all():
        """获取所有产品"""
        if USE_CLOUD_DB:
            client = get_turso_client()
            result = client.execute('''
                SELECT p.*, 
                       (SELECT price FROM price_records WHERE product_id = p.id 
                        ORDER BY record_date DESC, created_at DESC LIMIT 1) as latest_price
                FROM products p
                ORDER BY p.name
            ''')
            return client.parse_result(result)
        else:
            with get_local_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT p.*, 
                           (SELECT price FROM price_records WHERE product_id = p.id 
                            ORDER BY record_date DESC, created_at DESC LIMIT 1) as latest_price
                    FROM products p
                    ORDER BY p.name
                ''')
                return [dict(row) for row in cursor.fetchall()]


class PriceRecord:
    """价格记录模型"""
    
    @staticmethod
    def add(product_id, price, source, source_url=None, region=None, 
            supplier=None, price_type='市场价', record_date=None, price_change=0):
        """添加价格记录"""
        if record_date is None:
            record_date = datetime.now().strftime('%Y-%m-%d')
        
        if USE_CLOUD_DB:
            client = get_turso_client()
            result = client.execute('''
                INSERT INTO price_records 
                (product_id, price, price_change, source, source_url, region, 
                 supplier, price_type, record_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', [product_id, price, price_change, source, source_url or '', 
                  region or '', supplier or '', price_type, record_date])
            
            return client.get_last_insert_rowid(result)
        else:
            with get_local_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO price_records 
                    (product_id, price, price_change, source, source_url, region, 
                     supplier, price_type, record_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (product_id, price, price_change, source, source_url, region,
                      supplier, price_type, record_date))
                return cursor.lastrowid
    
    @staticmethod
    def get_latest(limit=100, offset=0, product_name=None):
        """获取最新价格记录"""
        if USE_CLOUD_DB:
            client = get_turso_client()
            
            if product_name:
                result = client.execute('''
                    SELECT pr.id, pr.product_id, pr.price, pr.source, pr.source_url, 
                           pr.region, pr.supplier, pr.price_type, pr.record_date,
                           p.name as product_name, p.specification, p.unit
                    FROM price_records pr
                    JOIN products p ON pr.product_id = p.id
                    WHERE p.name LIKE ?
                    ORDER BY pr.record_date DESC, pr.created_at DESC
                    LIMIT ? OFFSET ?
                ''', [f'%{product_name}%', limit, offset])
            else:
                result = client.execute('''
                    SELECT pr.id, pr.product_id, pr.price, pr.source, pr.source_url, 
                           pr.region, pr.supplier, pr.price_type, pr.record_date,
                           p.name as product_name, p.specification, p.unit
                    FROM price_records pr
                    JOIN products p ON pr.product_id = p.id
                    ORDER BY pr.record_date DESC, pr.created_at DESC
                    LIMIT ? OFFSET ?
                ''', [limit, offset])
            
            return client.parse_result(result)
        else:
            with get_local_db() as conn:
                cursor = conn.cursor()
                if product_name:
                    cursor.execute('''
                        SELECT pr.*, p.name as product_name, p.specification, p.unit
                        FROM price_records pr
                        JOIN products p ON pr.product_id = p.id
                        WHERE p.name LIKE ?
                        ORDER BY pr.record_date DESC, pr.created_at DESC
                        LIMIT ? OFFSET ?
                    ''', (f'%{product_name}%', limit, offset))
                else:
                    cursor.execute('''
                        SELECT pr.*, p.name as product_name, p.specification, p.unit
                        FROM price_records pr
                        JOIN products p ON pr.product_id = p.id
                        ORDER BY pr.record_date DESC, pr.created_at DESC
                        LIMIT ? OFFSET ?
                    ''', (limit, offset))
                return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def get_history(product_id, days=30):
        """获取产品历史价格"""
        if USE_CLOUD_DB:
            client = get_turso_client()
            result = client.execute('''
                SELECT DISTINCT record_date, price, source, price_type
                FROM price_records
                WHERE product_id = ?
                ORDER BY record_date DESC
                LIMIT ?
            ''', [product_id, days])
            
            return client.parse_result(result)
        else:
            with get_local_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT DISTINCT record_date, price, source, price_type
                    FROM price_records
                    WHERE product_id = ?
                    ORDER BY record_date DESC
                ''', (product_id,))
                return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def get_count(product_name=None):
        """获取价格记录总数"""
        if USE_CLOUD_DB:
            client = get_turso_client()
            
            if product_name:
                result = client.execute('''
                    SELECT COUNT(*) as count
                    FROM price_records pr
                    JOIN products p ON pr.product_id = p.id
                    WHERE p.name LIKE ?
                ''', [f'%{product_name}%'])
            else:
                result = client.execute('SELECT COUNT(*) as count FROM price_records')
            
            rows = client.parse_result(result)
            return int(rows[0]['count']) if rows else 0
        else:
            with get_local_db() as conn:
                cursor = conn.cursor()
                if product_name:
                    cursor.execute('''
                        SELECT COUNT(*) as count
                        FROM price_records pr
                        JOIN products p ON pr.product_id = p.id
                        WHERE p.name LIKE ?
                    ''', (f'%{product_name}%',))
                else:
                    cursor.execute('SELECT COUNT(*) as count FROM price_records')
                return cursor.fetchone()['count']


class Source:
    """数据来源模型"""
    
    @staticmethod
    def update_last_updated(name):
        """更新数据来源的最后更新时间"""
        if USE_CLOUD_DB:
            client = get_turso_client()
            client.execute('''
                INSERT INTO sources (name, last_updated) 
                VALUES (?, datetime('now'))
                ON CONFLICT(name) DO UPDATE SET last_updated = datetime('now')
            ''', [name])
        else:
            with get_local_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO sources (name, last_updated) 
                    VALUES (?, CURRENT_TIMESTAMP)
                    ON CONFLICT(name) DO UPDATE SET last_updated = CURRENT_TIMESTAMP
                ''', (name,))
    
    @staticmethod
    def get_all():
        """获取所有数据来源"""
        if USE_CLOUD_DB:
            client = get_turso_client()
            result = client.execute('SELECT * FROM sources ORDER BY name')
            return client.parse_result(result)
        else:
            with get_local_db() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM sources ORDER BY name')
                return [dict(row) for row in cursor.fetchall()]


# 初始化数据库
if __name__ == '__main__':
    init_db()
