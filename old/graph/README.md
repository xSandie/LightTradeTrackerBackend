# 底部抬升区域可交互图表绘制模块

这个模块提供了可视化股票底部抬升区域的交互式图表功能，基于 Plotly 库实现。

## 功能特性

- 🔍 **智能识别**: 自动识别股票的底部抬升区域
- 📊 **交互式图表**: 支持缩放、平移、悬停等交互操作
- 🎯 **精确标记**: 清晰标出抬升区域和关键低点
- 📈 **多种视图**: 支持K线图、折线图，可选显示成交量
- 💾 **导出功能**: 可保存为HTML文件，便于分享和查看
- ⚙️ **参数可调**: 支持自定义分析参数

## 安装依赖

```bash
pip install -r requirements.txt
```

主要依赖包：
- plotly >= 5.0.0
- pandas >= 1.3.0
- numpy >= 1.20.0

## 快速开始

### 基础使用

```python
from ashare.graph.lifting_chart import plot_lifting_zones_interactive, save_chart_html

# 生成图表
fig = plot_lifting_zones_interactive(
    symbol='600584',  # 股票代码
    market='cn',      # 市场代码
    start_date='2024-01-01',
    end_date='2025-07-31'
)

# 保存为HTML文件
save_chart_html(fig, "stock_analysis.html")
```

### 运行演示

```python
from ashare.graph.lifting_chart import demo_chart

# 运行演示（使用默认股票600584）
demo_chart()

# 或指定其他股票
demo_chart(symbol='000001', market='cn')
```

## 主要函数

### plot_lifting_zones_interactive()

生成底部抬升区域的交互式图表。

**参数说明：**

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| symbol | str | 必填 | 股票代码 |
| market | str | 'cn' | 市场代码 ('cn', 'us', 'hk') |
| min_points | int | 3 | 最少抬升点数 |
| window | int | 20 | 分析窗口大小 |
| min_gap | int | 2 | 最小间隔 |
| max_range | float | 0.3 | 最大振幅 (30%) |
| span | int | 2 | 局部低点识别跨度 |
| start_date | str | None | 开始日期 (YYYY-MM-DD) |
| end_date | str | None | 结束日期 (YYYY-MM-DD) |
| show_volume | bool | True | 是否显示成交量 |
| chart_height | int | 800 | 图表高度 |

**返回值：**
- plotly.graph_objects.Figure: 可交互的图表对象

### save_chart_html()

保存图表为HTML文件。

**参数说明：**

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| fig | Figure | 必填 | plotly图表对象 |
| filename | str | None | 文件名（自动生成时间戳） |
| auto_open | bool | True | 是否自动打开浏览器 |

## 使用示例

### 1. 基础分析

```python
# 分析平安银行最近一年的数据
fig = plot_lifting_zones_interactive(
    symbol='000001',
    market='cn',
    start_date='2024-01-01',
    end_date='2024-12-31'
)
save_chart_html(fig, "ping_an_bank_analysis.html")
```

### 2. 自定义参数

```python
# 使用更严格的参数进行分析
fig = plot_lifting_zones_interactive(
    symbol='600584',
    market='cn',
    min_points=4,      # 要求至少4个抬升点
    window=30,         # 使用30天窗口
    min_gap=3,         # 最小间隔3天
    max_range=0.2,     # 最大振幅20%
    span=3,            # 局部低点识别跨度3天
    show_volume=True,
    chart_height=1000
)
```

### 3. 不显示成交量

```python
# 只显示价格走势，不显示成交量
fig = plot_lifting_zones_interactive(
    symbol='600584',
    market='cn',
    show_volume=False,
    chart_height=600
)
```

### 4. 批量分析

```python
stocks = ['600584', '000001', '000002']

for stock in stocks:
    fig = plot_lifting_zones_interactive(
        symbol=stock,
        market='cn',
        start_date='2024-01-01'
    )
    save_chart_html(fig, f"{stock}_analysis.html", auto_open=False)
```

## 图表功能

### 交互操作

- **缩放**: 鼠标滚轮或工具栏缩放按钮
- **平移**: 拖拽图表进行平移
- **悬停**: 鼠标悬停查看详细数据
- **选择**: 框选或套索选择数据点
- **重置**: 双击重置视图

### 图表元素

- **K线/折线**: 股票价格走势
- **抬升区域**: 彩色背景标识的抬升区域
- **关键低点**: 红色三角形标记的抬升低点
- **区域标签**: 显示抬升区域编号和增幅
- **成交量**: 底部柱状图（可选）

### 图例说明

- 🔺 红色三角形：抬升序列中的关键低点
- 🟦 彩色背景：识别出的抬升区域
- 📊 柱状图：成交量（红涨绿跌）

## 文件结构

```
ashare/graph/
├── lifting_chart.py      # 主要绘图模块
├── example_usage.py      # 使用示例
├── requirements.txt      # 依赖包列表
└── README.md            # 说明文档
```

## 注意事项

1. **数据依赖**: 需要确保股票数据获取模块正常工作
2. **浏览器兼容**: 推荐使用现代浏览器查看HTML图表
3. **性能考虑**: 大数据量时可能影响图表渲染速度
4. **参数调优**: 根据不同股票特性调整分析参数

## 故障排除

### 常见问题

**Q: 图表无法显示？**
A: 检查是否安装了plotly，确保浏览器支持JavaScript

**Q: 没有找到抬升区域？**
A: 尝试调整参数，如减少min_points、增加max_range等

**Q: 图表加载缓慢？**
A: 减少数据范围或降低图表高度

**Q: 导入模块失败？**
A: 检查Python路径设置和依赖包安装

## 扩展功能

可以基于此模块进一步开发：

- 添加更多技术指标
- 支持多股票对比
- 集成预警功能
- 导出静态图片
- 集成到Web应用

## 更新日志

- v1.0.0: 初始版本，支持基础的抬升区域可视化