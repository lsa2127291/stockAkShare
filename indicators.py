"""
技术指标计算模块
计算 KDJ、RSI、MACD、布林线、乖离率等技术指标
"""

import pandas as pd
import numpy as np
from typing import Tuple


def calculate_kdj(df: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
    """
    计算 KDJ 指标
    
    参数:
        df: K线数据，需包含 high, low, close 列
        n: RSV 周期，默认 9
        m1: K 值平滑周期，默认 3
        m2: D 值平滑周期，默认 3
    
    返回: 添加了 K, D, J 列的 DataFrame
    """
    df = df.copy()
    
    # 计算 RSV
    low_n = df['low'].rolling(window=n, min_periods=1).min()
    high_n = df['high'].rolling(window=n, min_periods=1).max()
    
    df['rsv'] = (df['close'] - low_n) / (high_n - low_n) * 100
    df['rsv'] = df['rsv'].fillna(50)
    
    # 计算 K、D、J
    df['K'] = df['rsv'].ewm(alpha=1/m1, adjust=False).mean()
    df['D'] = df['K'].ewm(alpha=1/m2, adjust=False).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']
    
    df.drop(columns=['rsv'], inplace=True)
    
    return df


def calculate_rsi(df: pd.DataFrame, periods: list = [6, 12, 24]) -> pd.DataFrame:
    """
    计算 RSI 指标
    
    参数:
        df: K线数据，需包含 close 列
        periods: RSI 周期列表，默认 [6, 12, 24]
    
    返回: 添加了 RSI6, RSI12, RSI24 列的 DataFrame
    """
    df = df.copy()
    
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = (-delta).where(delta < 0, 0)
    
    for period in periods:
        avg_gain = gain.rolling(window=period, min_periods=1).mean()
        avg_loss = loss.rolling(window=period, min_periods=1).mean()
        
        rs = avg_gain / avg_loss
        df[f'RSI{period}'] = 100 - (100 / (1 + rs))
        df[f'RSI{period}'] = df[f'RSI{period}'].fillna(50)
    
    return df


def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """
    计算 MACD 指标
    
    参数:
        df: K线数据，需包含 close 列
        fast: 快线周期，默认 12
        slow: 慢线周期，默认 26
        signal: 信号线周期，默认 9
    
    返回: 添加了 DIF, DEA, MACD 列的 DataFrame
    """
    df = df.copy()
    
    # 计算 EMA
    ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
    
    # 计算 DIF、DEA、MACD
    df['DIF'] = ema_fast - ema_slow
    df['DEA'] = df['DIF'].ewm(span=signal, adjust=False).mean()
    df['MACD'] = 2 * (df['DIF'] - df['DEA'])
    
    return df


def calculate_bollinger(df: pd.DataFrame, n: int = 20, k: float = 2) -> pd.DataFrame:
    """
    计算布林线指标
    
    参数:
        df: K线数据，需包含 close 列
        n: 移动平均周期，默认 20
        k: 标准差倍数，默认 2
    
    返回: 添加了 BOLL_MID, BOLL_UP, BOLL_DOWN 列的 DataFrame
    """
    df = df.copy()
    
    df['BOLL_MID'] = df['close'].rolling(window=n, min_periods=1).mean()
    std = df['close'].rolling(window=n, min_periods=1).std()
    
    df['BOLL_UP'] = df['BOLL_MID'] + k * std
    df['BOLL_DOWN'] = df['BOLL_MID'] - k * std
    
    return df


def calculate_bias(df: pd.DataFrame, periods: list = [6, 12, 24]) -> pd.DataFrame:
    """
    计算乖离率 BIAS 指标
    
    参数:
        df: K线数据，需包含 close 列
        periods: 乖离率周期列表，默认 [6, 12, 24]
    
    返回: 添加了 BIAS6, BIAS12, BIAS24 列的 DataFrame
    """
    df = df.copy()
    
    for period in periods:
        ma = df['close'].rolling(window=period, min_periods=1).mean()
        df[f'BIAS{period}'] = (df['close'] - ma) / ma * 100
    
    return df


def calculate_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    计算所有技术指标
    
    参数:
        df: K线数据，需包含 date, open, high, low, close, volume 列
    
    返回: 添加了所有技术指标的 DataFrame
    """
    df = calculate_kdj(df)
    df = calculate_rsi(df)
    df = calculate_macd(df)
    df = calculate_bollinger(df)
    df = calculate_bias(df)
    
    return df


def get_latest_indicators(df: pd.DataFrame) -> dict:
    """
    获取最新一期的技术指标值
    
    参数:
        df: 包含技术指标的 K 线数据
    
    返回: 包含最新指标值的字典
    """
    if df.empty:
        return {}
    
    df = calculate_all_indicators(df)
    latest = df.iloc[-1]
    
    return {
        'K': round(latest.get('K', 0), 2),
        'D': round(latest.get('D', 0), 2),
        'J': round(latest.get('J', 0), 2),
        'RSI6': round(latest.get('RSI6', 0), 2),
        'RSI12': round(latest.get('RSI12', 0), 2),
        'RSI24': round(latest.get('RSI24', 0), 2),
        'DIF': round(latest.get('DIF', 0), 4),
        'DEA': round(latest.get('DEA', 0), 4),
        'MACD': round(latest.get('MACD', 0), 4),
        'BOLL_MID': round(latest.get('BOLL_MID', 0), 2),
        'BOLL_UP': round(latest.get('BOLL_UP', 0), 2),
        'BOLL_DOWN': round(latest.get('BOLL_DOWN', 0), 2),
        'BIAS6': round(latest.get('BIAS6', 0), 2),
        'BIAS12': round(latest.get('BIAS12', 0), 2),
        'BIAS24': round(latest.get('BIAS24', 0), 2),
    }
