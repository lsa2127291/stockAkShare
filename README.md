# A股股票筛选系统

📈 基于 Streamlit 的交互式股票筛选与指标展示系统

## 功能特性

- 📊 **基本面筛选**: 支持市值、市盈率、ROE、股息率等多维度筛选  
- 📈 **技术指标**: KDJ、RSI、MACD、布林线、乖离率等完整指标  
- 🔄 **多周期支持**: 日线、周线、月线三档周期切换  
- 📥 **数据导出**: 一键导出筛选结果为 CSV 文件

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动服务

```bash
streamlit run app.py
```

服务启动后，浏览器会自动打开 `http://localhost:8501`

#### 自定义端口启动

```bash
streamlit run app.py --server.port 8080
```

#### 后台运行（生产环境）

```bash
# 后台启动，日志输出到文件
nohup streamlit run app.py --server.port 8501 > app.log 2>&1 &

# 查看进程
ps aux | grep streamlit
```

### 3. 关闭服务

#### 前台运行（快捷键）

```
按 Ctrl + C 终止
```

#### 后台运行

```bash
# 方法1: 查找并杀死进程
ps aux | grep streamlit
kill -9 <PID>

# 方法2: 一键关闭
pkill -f "streamlit run"
```

---

## 项目结构

```
stockAkShare/
├── app.py              # 主程序入口（Streamlit 界面）
├── stock_data.py       # 股票数据获取模块
├── indicators.py       # 技术指标计算模块
├── stock_filter.py     # 股票筛选逻辑
├── requirements.txt    # 依赖清单
└── README.md           # 本文件
```

## 依赖说明

| 依赖包     | 版本要求   | 用途                 |
| ---------- | ---------- | -------------------- |
| akshare    | >= 1.12.0  | A股数据接口          |
| streamlit  | >= 1.30.0  | Web 界面框架         |
| pandas     | >= 2.0.0   | 数据处理             |
| numpy      | >= 1.24.0  | 数值计算             |

---

## 常用脚本

可创建 `scripts/` 目录存放便捷脚本：

**start.sh** - 启动脚本

```bash
#!/bin/bash
cd "$(dirname "$0")/.."
streamlit run app.py --server.port 8501
```

**stop.sh** - 停止脚本

```bash
#!/bin/bash
pkill -f "streamlit run app.py"
echo "服务已停止"
```

---

## 注意事项

⚠️ akshare 接口可能有调用频率限制，建议合理控制请求间隔
