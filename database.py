"""
SQLite 数据库层
管理股票数据的本地存储和查询
"""

import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List

# 数据库文件路径
DB_PATH = Path(__file__).parent / "stock_data.db"


def get_connection() -> sqlite3.Connection:
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 股票基本信息表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stocks (
            code TEXT PRIMARY KEY,
            name TEXT,
            price REAL,
            market_cap REAL,
            pe_ratio REAL,
            pb_ratio REAL,
            roe REAL,
            gross_margin REAL,
            dividend_yield REAL,
            revenue_growth REAL,
            profit_growth REAL,
            updated_at TIMESTAMP
        )
    """)
    
    # K线数据表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS klines (
            code TEXT,
            period TEXT,
            date TEXT,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume REAL,
            PRIMARY KEY (code, period, date)
        )
    """)
    
    # 技术指标表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS indicators (
            code TEXT,
            period TEXT,
            K REAL, D REAL, J REAL,
            RSI6 REAL, RSI12 REAL, RSI24 REAL,
            MACD REAL, DIF REAL, DEA REAL,
            BOLL_MID REAL, BOLL_UP REAL, BOLL_DOWN REAL,
            BIAS6 REAL, BIAS12 REAL, BIAS24 REAL,
            updated_at TIMESTAMP,
            PRIMARY KEY (code, period)
        )
    """)
    
    # 同步状态表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sync_status (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()


# ========== 股票基本面 ==========

def save_stocks(df: pd.DataFrame):
    """批量保存股票基本面数据"""
    conn = get_connection()
    now = datetime.now().isoformat()
    
    for _, row in df.iterrows():
        conn.execute("""
            INSERT OR REPLACE INTO stocks 
            (code, name, price, market_cap, pe_ratio, pb_ratio, roe, 
             gross_margin, dividend_yield, revenue_growth, profit_growth, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row.get('code'), row.get('name'), row.get('price'),
            row.get('market_cap'), row.get('pe_ratio'), row.get('pb_ratio'),
            row.get('roe'), row.get('gross_margin'), row.get('dividend_yield'),
            row.get('revenue_growth'), row.get('profit_growth'), now
        ))
    
    conn.commit()
    conn.close()


def get_all_stocks() -> pd.DataFrame:
    """获取所有股票基本面数据"""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM stocks", conn)
    conn.close()
    return df


def get_stocks_count() -> int:
    """获取股票数量"""
    conn = get_connection()
    cursor = conn.execute("SELECT COUNT(*) FROM stocks")
    count = cursor.fetchone()[0]
    conn.close()
    return count


# ========== K线数据 ==========

def save_klines(code: str, period: str, df: pd.DataFrame):
    """保存个股K线数据"""
    if df.empty:
        return
    
    conn = get_connection()
    for _, row in df.iterrows():
        conn.execute("""
            INSERT OR REPLACE INTO klines 
            (code, period, date, open, high, low, close, volume)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, period, str(row.get('date')),
            row.get('open'), row.get('high'), row.get('low'),
            row.get('close'), row.get('volume')
        ))
    conn.commit()
    conn.close()


def get_klines(code: str, period: str) -> pd.DataFrame:
    """获取个股K线数据"""
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM klines WHERE code = ? AND period = ? ORDER BY date",
        conn, params=(code, period)
    )
    conn.close()
    return df


# ========== 技术指标 ==========

def save_indicators(code: str, period: str, indicators: dict):
    """保存个股技术指标"""
    conn = get_connection()
    now = datetime.now().isoformat()
    
    conn.execute("""
        INSERT OR REPLACE INTO indicators 
        (code, period, K, D, J, RSI6, RSI12, RSI24, MACD, DIF, DEA,
         BOLL_MID, BOLL_UP, BOLL_DOWN, BIAS6, BIAS12, BIAS24, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        code, period,
        indicators.get('K'), indicators.get('D'), indicators.get('J'),
        indicators.get('RSI6'), indicators.get('RSI12'), indicators.get('RSI24'),
        indicators.get('MACD'), indicators.get('DIF'), indicators.get('DEA'),
        indicators.get('BOLL_MID'), indicators.get('BOLL_UP'), indicators.get('BOLL_DOWN'),
        indicators.get('BIAS6'), indicators.get('BIAS12'), indicators.get('BIAS24'),
        now
    ))
    conn.commit()
    conn.close()


def get_indicators(code: str, period: str) -> Optional[dict]:
    """获取个股技术指标"""
    conn = get_connection()
    cursor = conn.execute(
        "SELECT * FROM indicators WHERE code = ? AND period = ?",
        (code, period)
    )
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def get_all_indicators(period: str) -> pd.DataFrame:
    """获取所有股票的技术指标"""
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM indicators WHERE period = ?",
        conn, params=(period,)
    )
    conn.close()
    return df


# ========== 同步状态 ==========

def set_sync_status(key: str, value: str):
    """设置同步状态"""
    conn = get_connection()
    now = datetime.now().isoformat()
    conn.execute(
        "INSERT OR REPLACE INTO sync_status (key, value, updated_at) VALUES (?, ?, ?)",
        (key, value, now)
    )
    conn.commit()
    conn.close()


def get_sync_status(key: str) -> Optional[str]:
    """获取同步状态"""
    conn = get_connection()
    cursor = conn.execute("SELECT value, updated_at FROM sync_status WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return row['value']
    return None


def get_last_sync_time() -> Optional[datetime]:
    """获取上次同步时间"""
    conn = get_connection()
    cursor = conn.execute("SELECT updated_at FROM sync_status WHERE key = 'last_full_sync'")
    row = cursor.fetchone()
    conn.close()
    
    if row and row['updated_at']:
        return datetime.fromisoformat(row['updated_at'])
    return None


def is_data_stale(hours: int = 24) -> bool:
    """检查数据是否过期"""
    last_sync = get_last_sync_time()
    if not last_sync:
        return True
    return datetime.now() - last_sync > timedelta(hours=hours)


# 初始化数据库
init_db()
