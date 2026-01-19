"""
A股股票筛选系统
基于 Streamlit 的交互式股票筛选与指标展示界面
支持数据同步和分页查询
"""

import streamlit as st
import pandas as pd
import time
import database as db
from stock_data import (
    get_stocks, get_stock_indicators,
    filter_stocks_with_indicators
)
from stock_filter import filter_stocks
import sync_service

# 页面配置
st.set_page_config(
    page_title="A股股票筛选系统",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sync-info {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
        padding: 1rem;
        color: white;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# 初始化 session_state
if 'filtered_df' not in st.session_state:
    st.session_state.filtered_df = None
if 'current_page' not in st.session_state:
    st.session_state.current_page = 0

PAGE_SIZE = 20


def show_sync_status():
    """显示同步状态信息"""
    sync_status = sync_service.get_sync_progress()
    
    if sync_status['is_syncing']:
        # 正在同步中
        st.sidebar.info(f"🔄 {sync_status['message']}")
        st.sidebar.progress(sync_status['progress'] / 100)
        return True
    else:
        # 未在同步
        last_sync = db.get_last_sync_time()
        synced_count = db.get_stocks_count()
        
        if sync_status['error']:
            st.sidebar.error(f"❌ {sync_status['error']}")
        
        if last_sync:
            st.sidebar.success(f"✅ 已同步 {synced_count} 只股票")
            st.sidebar.caption(f"上次同步: {last_sync.strftime('%Y-%m-%d %H:%M')}")
        else:
            st.sidebar.warning("⚠️ 尚未同步数据，请点击「同步数据」")
        return False


def paginate_df(df: pd.DataFrame, page: int) -> pd.DataFrame:
    """分页获取数据"""
    start = page * PAGE_SIZE
    end = start + PAGE_SIZE
    return df.iloc[start:end]


def show_pagination(total_count: int):
    """显示分页控件"""
    total_pages = (total_count + PAGE_SIZE - 1) // PAGE_SIZE
    current = st.session_state.current_page
    
    col1, col2, col3, col4, col5 = st.columns([1, 1, 2, 1, 1])
    
    with col1:
        if st.button("⏮️ 首页", disabled=current == 0):
            st.session_state.current_page = 0
            st.rerun()
    
    with col2:
        if st.button("◀️ 上一页", disabled=current == 0):
            st.session_state.current_page = max(0, current - 1)
            st.rerun()
    
    with col3:
        st.markdown(f"<center>第 {current + 1} / {total_pages} 页 (共 {total_count} 只)</center>", 
                   unsafe_allow_html=True)
    
    with col4:
        if st.button("下一页 ▶️", disabled=current >= total_pages - 1):
            st.session_state.current_page = min(total_pages - 1, current + 1)
            st.rerun()
    
    with col5:
        if st.button("末页 ⏭️", disabled=current >= total_pages - 1):
            st.session_state.current_page = total_pages - 1
            st.rerun()


def format_display_df(df: pd.DataFrame, period: str) -> pd.DataFrame:
    """格式化显示数据"""
    display_df = df.copy()
    
    # 格式化市值
    if 'market_cap' in display_df.columns:
        display_df['market_cap_display'] = (display_df['market_cap'] / 1e8).round(2).astype(str) + '亿'
    
    # 获取技术指标
    indicators_df = db.get_all_indicators(period)
    if not indicators_df.empty:
        cols_to_merge = ['code', 'K', 'D', 'J', 'RSI6', 'RSI12', 'MACD', 'DIF', 'DEA',
                        'BOLL_MID', 'BOLL_UP', 'BOLL_DOWN', 'BIAS6', 'BIAS12']
        available_cols = [c for c in cols_to_merge if c in indicators_df.columns]
        display_df = display_df.merge(indicators_df[available_cols], on='code', how='left')
    
    # 选择显示列
    columns_to_show = ['code', 'name', 'price', 'market_cap_display', 'pe_ratio', 'pb_ratio',
                       'roe', 'dividend_yield', 'revenue_growth', 'profit_growth']
    
    tech_cols = ['K', 'D', 'J', 'RSI6', 'RSI12', 'MACD', 'DIF', 'DEA', 
                'BOLL_MID', 'BOLL_UP', 'BOLL_DOWN', 'BIAS6', 'BIAS12']
    
    for col in tech_cols:
        if col in display_df.columns:
            columns_to_show.append(col)
    
    available_cols = [c for c in columns_to_show if c in display_df.columns]
    result = display_df[available_cols]
    
    # 重命名列
    column_names = {
        'code': '代码', 'name': '名称', 'price': '价格',
        'market_cap_display': '市值', 'pe_ratio': '市盈率', 'pb_ratio': '市净率',
        'roe': 'ROE(%)', 'dividend_yield': '股息率(%)',
        'revenue_growth': '营收增长(%)', 'profit_growth': '净利增长(%)',
    }
    
    return result.rename(columns=column_names)


def main():
    # 标题
    st.markdown('<h1 class="main-header">📈 A股股票筛选系统</h1>', unsafe_allow_html=True)
    
    # 侧边栏
    with st.sidebar:
        st.header("🔄 数据管理")
        
        is_syncing = show_sync_status()
        
        sync_clicked = st.button(
            "📥 同步数据" if not is_syncing else "⏳ 同步中...", 
            type="primary", 
            use_container_width=True, 
            key="sync_btn",
            disabled=is_syncing
        )
        
        st.divider()
        
        # 周期选择
        st.header("🔍 筛选条件")
        
        st.subheader("📅 显示周期")
        display_period = st.selectbox(
            "技术指标周期",
            options=['weekly', 'daily', 'monthly'],
            format_func=lambda x: {'daily': '日线', 'weekly': '周线', 'monthly': '月线'}[x],
            index=0
        )
        
        st.divider()
        
        # 基本面筛选
        st.subheader("📊 基本面筛选")
        
        col1, col2 = st.columns(2)
        with col1:
            market_cap_min = st.number_input("市值下限(亿)", min_value=0.0, value=0.0, step=10.0)
        with col2:
            market_cap_max = st.number_input("市值上限(亿)", min_value=0.0, value=10000.0, step=100.0)
        
        col1, col2 = st.columns(2)
        with col1:
            pe_min = st.number_input("市盈率下限", value=0.0, step=1.0)
        with col2:
            pe_max = st.number_input("市盈率上限", value=100.0, step=10.0)
        
        col1, col2 = st.columns(2)
        with col1:
            roe_min = st.number_input("ROE下限(%)", value=0.0, step=1.0)
        with col2:
            roe_max = st.number_input("ROE上限(%)", value=100.0, step=5.0)
        
        st.divider()
        
        # KDJ 筛选
        st.subheader("📈 KDJ 指标筛选")
        
        enable_kdj_filter = st.checkbox("启用 KDJ 筛选", value=False)
        
        if enable_kdj_filter:
            col1, col2 = st.columns(2)
            with col1:
                k_min = st.slider("K值下限", 0, 100, 0)
            with col2:
                k_max = st.slider("K值上限", 0, 100, 100)
            
            col1, col2 = st.columns(2)
            with col1:
                d_min = st.slider("D值下限", 0, 100, 0)
            with col2:
                d_max = st.slider("D值上限", 0, 100, 100)
            
            col1, col2 = st.columns(2)
            with col1:
                j_min = st.slider("J值下限", -50, 150, -50)
            with col2:
                j_max = st.slider("J值上限", -50, 150, 150)
        else:
            k_min, k_max = None, None
            d_min, d_max = None, None
            j_min, j_max = None, None
        
        st.divider()
        
        # 筛选按钮
        filter_button = st.button("🚀 开始筛选", type="primary", use_container_width=True)
    
    # 主区域
    
    # 执行同步（启动后台任务）
    if sync_clicked and not is_syncing:
        if sync_service.start_sync():
            st.toast("🚀 同步任务已启动！", icon="✅")
            time.sleep(0.5)
            st.rerun()
    
    # 同步进行中时自动刷新页面
    if is_syncing:
        time.sleep(2)
        st.rerun()
    
    # 执行筛选
    if filter_button:
        with st.spinner("正在筛选..."):
            # 获取本地数据
            df = get_stocks(use_cache=True)
            
            if df.empty:
                st.error("本地无数据，请先点击「同步数据」")
                return
            
            st.info(f"数据库共 {len(df)} 只股票")
            
            # 基本面筛选
            filtered_df = filter_stocks(
                df,
                market_cap_min=market_cap_min if market_cap_min > 0 else None,
                market_cap_max=market_cap_max if market_cap_max < 10000 else None,
                pe_min=pe_min if pe_min > 0 else None,
                pe_max=pe_max if pe_max < 100 else None,
                roe_min=roe_min if roe_min > 0 else None,
                roe_max=roe_max if roe_max < 100 else None,
            )
            
            # KDJ 筛选（使用本地数据库）
            if enable_kdj_filter:
                filtered_df = filter_stocks_with_indicators(
                    filtered_df,
                    display_period,
                    k_range=(k_min, k_max),
                    d_range=(d_min, d_max),
                    j_range=(j_min, j_max),
                )
            
            st.session_state.filtered_df = filtered_df
            st.session_state.current_page = 0
            st.success(f"筛选完成，共 {len(filtered_df)} 只股票符合条件")
    
    # 显示结果
    if st.session_state.filtered_df is not None and not st.session_state.filtered_df.empty:
        filtered_df = st.session_state.filtered_df
        
        st.subheader(f"📋 筛选结果")
        
        # 分页
        show_pagination(len(filtered_df))
        
        # 获取当前页数据
        page_df = paginate_df(filtered_df, st.session_state.current_page)
        display_df = format_display_df(page_df, display_period)
        
        # 显示表格
        st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        # 导出功能
        csv = filtered_df.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 下载全部结果 (CSV)",
            data=csv,
            file_name="stock_filter_result.csv",
            mime="text/csv",
        )
    
    elif st.session_state.filtered_df is not None:
        st.warning("没有符合条件的股票")
    
    else:
        # 默认显示
        st.info('👈 请在左侧设置筛选条件后点击「开始筛选」')
        
        # 显示指标说明
        with st.expander("📖 指标说明"):
            st.markdown("""
            ### 基本面指标
            - **市值**: 总市值（亿元）
            - **市盈率(PE)**: 股价 / 每股收益
            - **市净率(PB)**: 股价 / 每股净资产
            - **ROE**: 净资产收益率
            - **股息率**: 分红 / 股价
            
            ### 技术指标
            - **KDJ**: 随机指标，K/D/J 三条线
            - **RSI**: 相对强弱指数
            - **MACD**: 异同移动平均线
            - **布林线**: 上轨/中轨/下轨
            - **乖离率(BIAS)**: 价格偏离均线程度
            """)


if __name__ == "__main__":
    main()
