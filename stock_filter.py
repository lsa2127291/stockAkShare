"""
股票筛选逻辑模块
根据多条件筛选股票
"""

import pandas as pd
from typing import Optional


def filter_stocks(
    df: pd.DataFrame,
    market_cap_min: Optional[float] = None,
    market_cap_max: Optional[float] = None,
    pe_min: Optional[float] = None,
    pe_max: Optional[float] = None,
    roe_min: Optional[float] = None,
    roe_max: Optional[float] = None,
    dividend_yield_min: Optional[float] = None,
    dividend_yield_max: Optional[float] = None,
    kdj_k_min: Optional[float] = None,
    kdj_k_max: Optional[float] = None,
    kdj_d_min: Optional[float] = None,
    kdj_d_max: Optional[float] = None,
    kdj_j_min: Optional[float] = None,
    kdj_j_max: Optional[float] = None,
) -> pd.DataFrame:
    """
    根据条件筛选股票
    
    参数:
        df: 包含股票数据的 DataFrame
        market_cap_min/max: 市值范围（亿元）
        pe_min/max: 市盈率范围
        roe_min/max: ROE 范围（%）
        dividend_yield_min/max: 股息率范围（%）
        kdj_k_min/max: KDJ K 值范围
        kdj_d_min/max: KDJ D 值范围
        kdj_j_min/max: KDJ J 值范围
    
    返回: 筛选后的 DataFrame
    """
    result = df.copy()
    
    # 市值筛选（转换为亿元）
    if 'market_cap' in result.columns:
        if market_cap_min is not None:
            result = result[result['market_cap'] >= market_cap_min * 1e8]
        if market_cap_max is not None:
            result = result[result['market_cap'] <= market_cap_max * 1e8]
    
    # 市盈率筛选
    if 'pe_ratio' in result.columns:
        if pe_min is not None:
            result = result[(result['pe_ratio'] >= pe_min) | (result['pe_ratio'].isna())]
        if pe_max is not None:
            result = result[(result['pe_ratio'] <= pe_max) | (result['pe_ratio'].isna())]
    
    # ROE 筛选
    if 'roe' in result.columns:
        if roe_min is not None:
            result = result[(result['roe'] >= roe_min) | (result['roe'].isna())]
        if roe_max is not None:
            result = result[(result['roe'] <= roe_max) | (result['roe'].isna())]
    
    # 股息率筛选
    if 'dividend_yield' in result.columns:
        if dividend_yield_min is not None:
            result = result[(result['dividend_yield'] >= dividend_yield_min) | (result['dividend_yield'].isna())]
        if dividend_yield_max is not None:
            result = result[(result['dividend_yield'] <= dividend_yield_max) | (result['dividend_yield'].isna())]
    
    # KDJ K 值筛选
    if 'K' in result.columns:
        if kdj_k_min is not None:
            result = result[(result['K'] >= kdj_k_min) | (result['K'].isna())]
        if kdj_k_max is not None:
            result = result[(result['K'] <= kdj_k_max) | (result['K'].isna())]
    
    # KDJ D 值筛选
    if 'D' in result.columns:
        if kdj_d_min is not None:
            result = result[(result['D'] >= kdj_d_min) | (result['D'].isna())]
        if kdj_d_max is not None:
            result = result[(result['D'] <= kdj_d_max) | (result['D'].isna())]
    
    # KDJ J 值筛选
    if 'J' in result.columns:
        if kdj_j_min is not None:
            result = result[(result['J'] >= kdj_j_min) | (result['J'].isna())]
        if kdj_j_max is not None:
            result = result[(result['J'] <= kdj_j_max) | (result['J'].isna())]
    
    return result


def apply_kdj_filter_by_period(
    df: pd.DataFrame,
    kdj_data: dict,
    period: str,
    k_range: tuple = None,
    d_range: tuple = None,
    j_range: tuple = None,
) -> pd.DataFrame:
    """
    根据指定周期的 KDJ 指标筛选股票
    
    参数:
        df: 股票基本面数据
        kdj_data: {code: {period: {K, D, J}}} 格式的 KDJ 数据
        period: 'daily', 'weekly', 'monthly'
        k_range: (min, max) K 值范围
        d_range: (min, max) D 值范围  
        j_range: (min, max) J 值范围
    
    返回: 筛选后的 DataFrame
    """
    if not kdj_data:
        return df
    
    result = df.copy()
    codes_to_keep = []
    
    for code in result['code'].tolist():
        if code not in kdj_data or period not in kdj_data[code]:
            codes_to_keep.append(code)  # 没有数据的保留
            continue
        
        kdj = kdj_data[code][period]
        k_val = kdj.get('K', 50)
        d_val = kdj.get('D', 50)
        j_val = kdj.get('J', 50)
        
        keep = True
        
        if k_range:
            if k_range[0] is not None and k_val < k_range[0]:
                keep = False
            if k_range[1] is not None and k_val > k_range[1]:
                keep = False
        
        if d_range:
            if d_range[0] is not None and d_val < d_range[0]:
                keep = False
            if d_range[1] is not None and d_val > d_range[1]:
                keep = False
        
        if j_range:
            if j_range[0] is not None and j_val < j_range[0]:
                keep = False
            if j_range[1] is not None and j_val > j_range[1]:
                keep = False
        
        if keep:
            codes_to_keep.append(code)
    
    return result[result['code'].isin(codes_to_keep)]
