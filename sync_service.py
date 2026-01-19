"""
后台同步服务模块
使用线程实现异步数据同步，支持进度跟踪和并发控制
"""

import threading
import time
from datetime import datetime
import database as db
from stock_data import get_all_stocks_from_api, get_stock_kline_from_api
from indicators import get_latest_indicators


# 线程锁，防止并发启动多个同步任务
_sync_lock = threading.Lock()


def is_syncing() -> bool:
    """检查是否正在同步"""
    status = db.get_sync_status('is_syncing')
    return status == 'true'


def get_sync_progress() -> dict:
    """获取同步进度信息"""
    return {
        'is_syncing': is_syncing(),
        'progress': int(db.get_sync_status('sync_progress') or 0),
        'message': db.get_sync_status('sync_message') or '',
        'error': db.get_sync_status('sync_error') or '',
    }


def _update_progress(progress: int, message: str):
    """更新同步进度"""
    db.set_sync_status('sync_progress', str(progress))
    db.set_sync_status('sync_message', message)


def _set_syncing(value: bool):
    """设置同步状态"""
    db.set_sync_status('is_syncing', 'true' if value else 'false')
    if value:
        db.set_sync_status('sync_error', '')
        db.set_sync_status('sync_progress', '0')
        db.set_sync_status('sync_message', '正在启动...')


def _sync_worker(periods: list):
    """
    后台同步工作线程
    """
    try:
        # 阶段1: 获取股票列表
        _update_progress(1, "正在获取股票列表...")
        stocks_df = get_all_stocks_from_api()
        db.save_stocks(stocks_df)
        
        _update_progress(5, f"获取到 {len(stocks_df)} 只股票，开始同步K线...")
        
        # 阶段2: 逐只获取K线并计算指标
        stock_codes = stocks_df['code'].tolist()
        total = len(stock_codes)
        klines_count = 0
        indicators_count = 0
        errors = []
        
        for i, code in enumerate(stock_codes):
            # 计算进度: 5% 已完成(阶段1) + 95% * (当前/总数)
            progress = 5 + int(95 * (i / total))
            _update_progress(progress, f"同步 {code} ({i+1}/{total})")
            
            try:
                for period in periods:
                    kline_df = get_stock_kline_from_api(code, period)
                    if not kline_df.empty:
                        db.save_klines(code, period, kline_df)
                        klines_count += 1
                        
                        indicators = get_latest_indicators(kline_df)
                        if indicators:
                            db.save_indicators(code, period, indicators)
                            indicators_count += 1
            except Exception as e:
                errors.append(f"{code}: {e}")
        
        # 同步完成
        _update_progress(100, f"同步完成！股票: {len(stocks_df)}, K线: {klines_count}, 指标: {indicators_count}")
        db.set_sync_status('last_full_sync', 'complete')
        
        if errors:
            db.set_sync_status('sync_error', f"有 {len(errors)} 个错误")
            
    except Exception as e:
        db.set_sync_status('sync_error', str(e))
        _update_progress(0, f"同步失败: {e}")
    finally:
        _set_syncing(False)


def start_sync(periods: list = None) -> bool:
    """
    启动后台同步任务
    
    参数:
        periods: K线周期列表，默认 ['daily', 'weekly', 'monthly']
    
    返回:
        bool: 是否成功启动（如果已在同步则返回 False）
    """
    if periods is None:
        periods = ['daily', 'weekly', 'monthly']
    
    # 尝试获取锁
    if not _sync_lock.acquire(blocking=False):
        return False
    
    try:
        # 再次检查是否正在同步
        if is_syncing():
            return False
        
        # 设置同步状态
        _set_syncing(True)
        
        # 启动后台线程
        thread = threading.Thread(target=_sync_worker, args=(periods,), daemon=True)
        thread.start()
        
        return True
    finally:
        _sync_lock.release()
