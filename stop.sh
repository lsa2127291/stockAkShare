#!/bin/bash
# 停止 A 股股票筛选系统

echo "🛑 停止 A 股股票筛选系统..."

# 查找并终止进程
PID=$(pgrep -f "streamlit run app.py")

if [ -z "$PID" ]; then
    echo "⚠️  服务未在运行"
    exit 0
fi

kill $PID 2>/dev/null

sleep 1

if pgrep -f "streamlit run app.py" > /dev/null; then
    echo "⚠️  正常终止失败，强制终止..."
    kill -9 $PID 2>/dev/null
fi

echo "✅ 服务已停止"
