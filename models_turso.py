"""
化工原材料价格数据模型 - 支持Turso云数据库
"""
import sqlite3
import os
from datetime import datetime
from contextlib import contextmanager

# Turso云数据库配置
TURSO_URL = os.environ.get('TURSO_URL', 'libsql://chemical-price-rakion.aws-ap-northeast-1.turso.io')
TURSO_TOKEN = os.environ.get('TURSO_TOKEN', 'eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJhIjoicnciLCJpYXQiOjE3NzUxNzQxMDUsImlkIjoiMDE5ZDUwOWUtOGIwMS03NWNhLThmMTYtZDI5MDIxNDBlZjJlIiwicmlkIjoiOWJiOTU4MTMtYmYwOS00MjI1LWE2NzAtZDBlMTI5NWIwOGMxIn0.CCBPAeP9_fGh-KDj_DNKwFuTCnJhuXw03CWzErrt6326N8en2P_-7CCbFUK33lo_hP9ksaSS7D2m3c42BpPWDA')

# 本地SQLite数据库路径（备用）
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'prices.db')

# 是否使用云数据库
USE_CLOUD_DB = True


def get_db_connection():
    """获取数据库连接"""
    if USE_CLOUD_DB:
        try:
            from libsql_client import create_client
            # 使用Turso云数据库
            return create_client(url=f"https://{TURSO_URL.replace('libsql://', '')}", auth_token=TURSO_TOKEN)
        except Exception as e:
            print(f"连接云数据库失败，使用本地数据库: {e}")
            return sqlite3.connect(DB_PATH)
    else:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn


@contextmanager
def get_db():
    """数据库连接上下文管理器"""
    conn = get_db_connection()
    try:
        yield conn
        if hasattr(conn, 'commit'):
            conn.commit()
    except Exception:
        if hasattr(conn, 'rollback'):
            conn.rollback()
        raise
    finally:
        if hasattr(conn, 'close'):
            conn.close()


def execute_sql(cursor, sql, params=()):
    """执行SQL语句（兼容sqlite3和libsql）"""
    if hasattr(cursor, 'execute'):
        return cursor.execute(sql, params)
    else:
        # libsql client
        return cursor.execute(sql, list(params) if params else [])


def init_db():
    """初始化数据库表结构"""
    if not USE_CLOUD_DB:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    with get_db() as conn:
        cursor = conn.cursor()
        
        # 产品表
        execute_sql(cursor, '''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                specification TEXT,
                unit TEXT DEFAULT '元/吨',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(name, specification)
            )
        ''')
        
        # 价格记录表
        execute_sql(cursor, '''
            CREATE TABLE IF NOT EXISTS price_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                price REAL NOT NULL,
                price_change REAL DEFAULT 0,
                source TEXT NOT NULL,
                source_url TEXT,
                region TEXT,
                supplier TEXT,
                price_type TEXT DEFAULT '市场价',
                record_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')
        
        # 数据来源表
        execute_sql(cursor, '''
            CREATE TABLE IF NOT EXISTS sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                url TEXT,
                description TEXT,
                last_updated TIMESTAMP
            )
        ''')
        
        # 创建索引
        execute_sql(cursor, '''
            CREATE INDEX IF NOT EXISTS idx_price_records_product_id 
            ON price_records(product_id)
        ''')
        execute_sql(cursor, '''
            CREATE INDEX IF NOT EXISTS idx_price_records_date 
            ON price_records(record_date)
        ''')
        execute_sql(cursor, '''
            CREATE INDEX IF NOT EXISTS idx_products_name 
            ON products(name)
        ''')
        
        print("数据库初始化完成")


class Product:
    """产品模型"""
    
    @staticmethod
    def get_or_create(name, specification=None, unit='元/吨'):
        """获取或创建产品"""
        with get_db() as conn:
            cursor = conn.cursor()
            
            # 尝试获取现有产品
            execute_sql(cursor,
                'SELECT id FROM products WHERE name = ? AND specification = ?',
                (name, specification)
            )
            row = cursor.fetchone()
            
            if row:
                return row['id'] if hasattr(row, '__getitem__') else row[0]
            
            # 创建新产品
            execute_sql(cursor,
                'INSERT INTO products (name, specification, unit) VALUES (?, ?, ?)',
                (name, specification, unit)
            )
            return cursor.lastrowid
    
    @staticmethod
    def get_all():
        """获取所有产品"""
        with get_db() as conn:
            cursor = conn.cursor()
            execute_sql(cursor, '''
                SELECT p.*, 
                       (SELECT price FROM price_records WHERE product_id = p.id 
                        ORDER BY record_date DESC, created_at DESC LIMIT 1) as latest_price,
                       (SELECT record_date FROM price_records WHERE product_id = p.id 
                        ORDER BY record_date DESC, created_at DESC LIMIT 1) as latest_date
                FROM products p
                ORDER BY p.name
            ''')
            rows = cursor.fetchall()
            return [dict(row) if hasattr(row, 'keys') else dict(zip(['id', 'name', 'specification', 'unit', 'created_at', 'latest_price', 'latest_date'], row)) for row in rows]
    
    @staticmethod
    def search(keyword):
        """搜索产品"""
        with get_db() as conn:
            cursor = conn.cursor()
            execute_sql(cursor, '''
                SELECT p.*, 
                       (SELECT price FROM price_records WHERE product_id = p.id 
                        ORDER BY record_date DESC, created_at DESC LIMIT 1) as latest_price
                FROM products p
                WHERE p.name LIKE ? OR p.specification LIKE ?
                ORDER BY p.name
            ''', (f'%{keyword}%', f'%{keyword}%'))
            rows = cursor.fetchall()
            return [dict(row) if hasattr(row, 'keys') else dict(zip(['id', 'name', 'specification', 'unit', 'created_at', 'latest_price'], row)) for row in rows]


class PriceRecord:
    """价格记录模型"""
    
    @staticmethod
    def add(product_id, price, source, source_url=None, region=None, 
            supplier=None, price_type='市场价', record_date=None, price_change=0):
        """添加价格记录"""
        if record_date is None:
            record_date = datetime.now().strftime('%Y-%m-%d')
        
        with get_db() as conn:
            cursor = conn.cursor()
            execute_sql(cursor, '''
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
        with get_db() as conn:
            cursor = conn.cursor()
            
            if product_name:
                execute_sql(cursor, '''
                    SELECT pr.*, p.name as product_name, p.specification, p.unit
                    FROM price_records pr
                    JOIN products p ON pr.product_id = p.id
                    WHERE p.name LIKE ?
                    ORDER BY pr.record_date DESC, pr.created_at DESC
                    LIMIT ? OFFSET ?
                ''', (f'%{product_name}%', limit, offset))
            else:
                execute_sql(cursor, '''
                    SELECT pr.*, p.name as product_name, p.specification, p.unit
                    FROM price_records pr
                    JOIN products p ON pr.product_id = p.id
                    ORDER BY pr.record_date DESC, pr.created_at DESC
                    LIMIT ? OFFSET ?
                ''', (limit, offset))
            
            rows = cursor.fetchall()
            return [dict(row) if hasattr(row, 'keys') else row for row in rows]
    
    @staticmethod
    def get_history(product_id, days=30):
        """获取产品历史价格"""
        with get_db() as conn:
            cursor = conn.cursor()
            execute_sql(cursor, '''
                SELECT DISTINCT record_date, price, source, price_type
                FROM price_records
                WHERE product_id = ?
                AND record_date >= date('now', ?)
                ORDER BY record_date DESC
            ''', (product_id, f'-{days} days'))
            rows = cursor.fetchall()
            return [dict(row) if hasattr(row, 'keys') else row for row in rows]
    
    @staticmethod
    def get_count(product_name=None):
        """获取价格记录总数"""
        with get_db() as conn:
            cursor = conn.cursor()
            
            if product_name:
                execute_sql(cursor, '''
                    SELECT COUNT(*) as count
                    FROM price_records pr
                    JOIN products p ON pr.product_id = p.id
                    WHERE p.name LIKE ?
                ''', (f'%{product_name}%',))
            else:
                execute_sql(cursor, 'SELECT COUNT(*) as count FROM price_records')
            
            row = cursor.fetchone()
            return row['count'] if hasattr(row, '__getitem__') else row[0]


class Source:
    """数据来源模型"""
    
    @staticmethod
    def update_last_updated(name):
        """更新数据来源的最后更新时间"""
        with get_db() as conn:
            cursor = conn.cursor()
            execute_sql(cursor, '''
                INSERT INTO sources (name, last_updated) 
                VALUES (?, CURRENT_TIMESTAMP)
                ON CONFLICT(name) DO UPDATE SET last_updated = CURRENT_TIMESTAMP
            ''', (name,))
    
    @staticmethod
    def get_all():
        """获取所有数据来源"""
        with get_db() as conn:
            cursor = conn.cursor()
            execute_sql(cursor, 'SELECT * FROM sources ORDER BY name')
            rows = cursor.fetchall()
            return [dict(row) if hasattr(row, 'keys') else row for row in rows]


# 初始化数据库
if __name__ == '__main__':
    init_db()
