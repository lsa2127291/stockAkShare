#!/bin/bash
# 启动 A 股股票筛选系统

cd "$(dirname "$0")"

# 检查是否已在运行
if pgrep -f "streamlit run app.py" > /dev/null; then
    echo "⚠️  服务已在运行中"
    exit 1
fi

echo "🚀 启动 A 股股票筛选系统..."
nohup streamlit run app.py --server.port 8501 > streamlit.log 2>&1 &

sleep 2

if pgrep -f "streamlit run app.py" > /dev/null; then
    echo "✅ 服务已启动"
    echo "📍 访问地址: http://localhost:8501"
    echo "📄 日志文件: streamlit.log"
else
    echo "❌ 启动失败，请查看 streamlit.log"
fi
