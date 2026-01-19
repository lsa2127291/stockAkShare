"""
股票数据获取模块
使用 akshare 获取 A 股数据，支持本地数据库同步
"""

import time
import akshare as ak
import pandas as pd
from typing import Optional, Callable
import database as db
from indicators import calculate_all_indicators, get_latest_indicators

# 请求延时（秒），避免触发 akshare 限流
REQUEST_DELAY = 0.15


def get_all_stocks_from_api() -> pd.DataFrame:
    """
    从 API 获取 A 股全部股票实时行情
    返回: DataFrame 包含基本行情数据
    """
    df = ak.stock_zh_a_spot_em()
    time.sleep(REQUEST_DELAY)
    
    # 提取主要列
    columns_map = {
        '代码': 'code',
        '名称': 'name',
        '最新价': 'price',
        '总市值': 'market_cap',
        '市盈率-动态': 'pe_ratio',
        '市净率': 'pb_ratio',
    }
    
    result = df[list(columns_map.keys())].rename(columns=columns_map)
    return result


def get_stock_kline_from_api(stock_code: str, period: str = 'weekly') -> pd.DataFrame:
    """
    从 API 获取个股 K 线数据
    
    参数:
        stock_code: 股票代码，如 '000001'
        period: 周期，'daily'=日线, 'weekly'=周线, 'monthly'=月线
    """
    try:
        df = ak.stock_zh_a_hist(symbol=stock_code, period=period, adjust="qfq")
        time.sleep(REQUEST_DELAY)
        
        columns_map = {
            '日期': 'date',
            '开盘': 'open',
            '最高': 'high',
            '最低': 'low',
            '收盘': 'close',
            '成交量': 'volume',
        }
        
        return df[list(columns_map.keys())].rename(columns=columns_map)
    except Exception:
        return pd.DataFrame()


def get_stock_detail_from_api(stock_code: str) -> dict:
    """
    从 API 获取个股详细财务指标（ROE、毛利率等）
    """
    result = {
        'code': stock_code,
        'roe': None,
        'gross_margin': None,
        'dividend_yield': None,
        'revenue_growth': None,
        'profit_growth': None,
    }
    
    try:
        df = ak.stock_financial_analysis_indicator(symbol=stock_code, start_year="2024")
        time.sleep(REQUEST_DELAY)
        
        if not df.empty:
            latest = df.iloc[-1]
            
            if '净资产收益率(%)' in df.columns:
                result['roe'] = latest.get('净资产收益率(%)', None)
            if '销售毛利率(%)' in df.columns:
                result['gross_margin'] = latest.get('销售毛利率(%)', None)
            if '股息发放率(%)' in df.columns:
                result['dividend_yield'] = latest.get('股息发放率(%)', None)
            if '主营业务收入增长率(%)' in df.columns:
                result['revenue_growth'] = latest.get('主营业务收入增长率(%)', None)
            if '净利润增长率(%)' in df.columns:
                result['profit_growth'] = latest.get('净利润增长率(%)', None)
    except Exception:
        pass
    
    return result


# ========== 同步功能 ==========

def sync_all_data(
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    sync_klines: bool = True,
    periods: list = ['weekly']
) -> dict:
    """
    同步所有股票数据到本地数据库
    
    参数:
        progress_callback: 进度回调函数 (current, total, message) -> None
        sync_klines: 是否同步K线数据
        periods: 要同步的K线周期列表
    
    返回: 同步结果统计
    """
    result = {
        'stocks_count': 0,
        'klines_count': 0,
        'indicators_count': 0,
        'errors': []
    }
    
    # 阶段1: 获取所有股票基本面
    if progress_callback:
        progress_callback(1, 100, "阶段1: 正在获取股票列表...")
    
    try:
        stocks_df = get_all_stocks_from_api()
        db.save_stocks(stocks_df)
        result['stocks_count'] = len(stocks_df)
    except Exception as e:
        result['errors'].append(f"获取股票列表失败: {e}")
        return result
    
    if progress_callback:
        progress_callback(5, 100, f"阶段1完成: 获取到 {len(stocks_df)} 只股票")
    
    if not sync_klines:
        db.set_sync_status('last_full_sync', 'partial')
        return result
    
    # 阶段2: 逐只获取K线并计算指标
    stock_codes = stocks_df['code'].tolist()
    total = len(stock_codes)
    
    for i, code in enumerate(stock_codes):
        # 计算进度: 5% 已完成(阶段1) + 95% * (当前/总数)
        progress_pct = 5 + int(95 * (i / total))
        
        if progress_callback:
            progress_callback(progress_pct, 100, f"阶段2: 同步 {code} ({i+1}/{total})")
        
        try:
            for period in periods:
                # 获取K线
                kline_df = get_stock_kline_from_api(code, period)
                if not kline_df.empty:
                    db.save_klines(code, period, kline_df)
                    result['klines_count'] += 1
                    
                    # 计算并保存技术指标
                    indicators = get_latest_indicators(kline_df)
                    if indicators:
                        db.save_indicators(code, period, indicators)
                        result['indicators_count'] += 1
        except Exception as e:
            result['errors'].append(f"{code}: {e}")
    
    if progress_callback:
        progress_callback(100, 100, "同步完成!")
    
    db.set_sync_status('last_full_sync', 'complete')
    return result


# ========== 本地优先查询 ==========

def get_stocks(use_cache: bool = True) -> pd.DataFrame:
    """
    获取股票基本面数据（本地优先）
    """
    if use_cache and db.get_stocks_count() > 0:
        return db.get_all_stocks()
    
    # 本地无数据，从API获取
    df = get_all_stocks_from_api()
    db.save_stocks(df)
    return df


def get_stock_indicators(code: str, period: str, use_cache: bool = True) -> Optional[dict]:
    """
    获取个股技术指标（本地优先）
    """
    if use_cache:
        cached = db.get_indicators(code, period)
        if cached:
            return cached
    
    # 本地无数据，从API获取并计算
    kline_df = get_stock_kline_from_api(code, period)
    if kline_df.empty:
        return None
    
    indicators = get_latest_indicators(kline_df)
    if indicators:
        db.save_indicators(code, period, indicators)
        db.save_klines(code, period, kline_df)
    
    return indicators


def get_all_stock_indicators(period: str) -> pd.DataFrame:
    """
    获取所有股票的技术指标（仅从本地数据库）
    """
    return db.get_all_indicators(period)


def filter_stocks_with_indicators(
    df: pd.DataFrame,
    period: str,
    k_range: tuple = None,
    d_range: tuple = None,
    j_range: tuple = None,
) -> pd.DataFrame:
    """
    使用本地数据库的技术指标筛选股票
    """
    indicators_df = db.get_all_indicators(period)
    if indicators_df.empty:
        return df
    
    # 合并基本面和技术指标
    merged = df.merge(indicators_df[['code', 'K', 'D', 'J']], on='code', how='left')
    
    # 应用筛选条件
    if k_range:
        if k_range[0] is not None:
            merged = merged[(merged['K'] >= k_range[0]) | (merged['K'].isna())]
        if k_range[1] is not None:
            merged = merged[(merged['K'] <= k_range[1]) | (merged['K'].isna())]
    
    if d_range:
        if d_range[0] is not None:
            merged = merged[(merged['D'] >= d_range[0]) | (merged['D'].isna())]
        if d_range[1] is not None:
            merged = merged[(merged['D'] <= d_range[1]) | (merged['D'].isna())]
    
    if j_range:
        if j_range[0] is not None:
            merged = merged[(merged['J'] >= j_range[0]) | (merged['J'].isna())]
        if j_range[1] is not None:
            merged = merged[(merged['J'] <= j_range[1]) | (merged['J'].isna())]
    
    return merged
