# 多指标股票筛选工作流系统

一个强大、灵活的多指标股票筛选工作流系统，支持动态添加和组合多个筛选指标，提供清晰的指标筛选逻辑，输出格式规范且易于后续处理。

## 🚀 快速开始

### 基本使用

```python
from cli.commands.workflow import (
    create_multi_indicator_workflow,
    create_workflow_engine,
    WorkflowParameters,
    IndicatorConfig,
    IndicatorWeight,
    FilterLogic
)
from indicators.ma.price_below_ma import PriceBelowMAIndicator
from indicators.breakout import BreakoutIndicator

# 1. 创建指标
ma_indicator = PriceBelowMAIndicator(period=20, timeframe='D')
breakout_indicator = BreakoutIndicator(period=20, threshold=0.05)

# 2. 配置指标
indicator_configs = [
    IndicatorConfig(
        indicator=ma_indicator,
        weight=IndicatorWeight.HIGH,
        required=True
    ),
    IndicatorConfig(
        indicator=breakout_indicator,
        weight=IndicatorWeight.MEDIUM,
        required=False
    )
]

# 3. 创建工作流参数
parameters = WorkflowParameters(
    indicator_configs=indicator_configs,
    scan_scope='all',
    filter_logic=FilterLogic.AND,
    min_score_threshold=0.6,
    refresh_data=True
)

# 4. 执行工作流
engine = create_workflow_engine()
workflow = create_multi_indicator_workflow("我的筛选策略")

result = engine.execute_workflow(
    workflow=workflow,
    parameters=parameters,
    show_progress=True,
    save_result=True
)

# 5. 查看结果
engine.formatter.print_console_summary(result, show_details=True)
print(f"找到 {result.total_qualified} 只符合条件的股票")
```

## 📋 核心组件

### 1. 工作流类 (Workflow Classes)

#### BaseWorkflow
所有工作流的基础抽象类，定义了工作流的核心接口和执行流程。

#### MultiIndicatorWorkflow
多指标筛选工作流的具体实现，支持：
- 动态添加和组合多个指标
- 灵活的筛选逻辑（AND/OR）
- 指标权重和评分机制
- 性能分析和优化建议

#### SmartMultiIndicatorWorkflow
智能工作流，在基础功能上增加：
- 自适应权重调整
- 动态阈值优化
- 机器学习能力
- 执行历史分析

### 2. 工作流引擎 (WorkflowEngine)

负责协调和执行工作流，提供：
- 工作流注册和管理
- 顺序和并行执行
- 结果保存和格式化
- 批量执行支持
- 执行统计和监控

### 3. 配置管理 (Configuration Management)

#### WorkflowConfigManager
- 配置的保存和加载（JSON/YAML格式）
- 配置验证和元数据管理
- 配置模板和预设

### 4. 结果处理 (Result Processing)

#### WorkflowResultFormatter
- 控制台输出格式化
- JSON/CSV导出
- 自动文件命名
- 摘要报告生成

#### WorkflowResultAnalyzer
- 指标相关性分析
- 最佳指标组合推荐
- 性能统计分析

## 🔧 详细使用指南

### 指标配置

#### 指标权重 (IndicatorWeight)
```python
from cli.commands.workflow import IndicatorWeight

# 权重级别
IndicatorWeight.LOW     # 0.3 - 低权重
IndicatorWeight.MEDIUM  # 0.6 - 中等权重  
IndicatorWeight.HIGH    # 0.9 - 高权重

# 自定义权重
custom_weight = 0.75
```

#### 筛选逻辑 (FilterLogic)
```python
from cli.commands.workflow import FilterLogic

# AND逻辑：所有必需指标都要通过
FilterLogic.AND

# OR逻辑：任一指标通过即可
FilterLogic.OR

# WEIGHTED：基于权重的综合评分
FilterLogic.WEIGHTED
```

#### 扫描范围 (Scan Scope)
```python
# 扫描全部股票
scan_scope = 'all'

# 扫描自选股
scan_scope = 'watchlist'

# 扫描特定市场
scan_scope = 'market'
market = 'A股'  # 或 '港股', '美股'

# 扫描特定股票列表
scan_scope = 'custom'
stock_list = ['000001', '000002', '600000']
```

### 使用构建器模式

```python
from cli.commands.workflow import create_workflow_builder

builder = create_workflow_builder()

parameters = (builder
    .set_name("技术分析策略")
    .add_indicator(PriceBelowMAIndicator(period=20), weight='high', required=True)
    .add_indicator(BreakoutIndicator(period=15), weight='medium', required=False)
    .set_scan_scope('watchlist')
    .set_filter_logic('and')
    .set_min_score_threshold(0.7)
    .add_custom_param('max_results', 50)
    .build_parameters()
)
```

### 配置管理

#### 保存配置
```python
from cli.commands.workflow import WorkflowConfigManager

config_manager = WorkflowConfigManager()

# 保存为JSON格式
config_path = config_manager.save_config(
    config_name="conservative_strategy",
    parameters=parameters,
    format_type='json'
)

# 保存为YAML格式
config_path = config_manager.save_config(
    config_name="aggressive_strategy", 
    parameters=parameters,
    format_type='yaml'
)
```

#### 加载配置
```python
# 加载配置
config = config_manager.load_config("conservative_strategy")

# 转换为工作流参数
parameters = config_manager.config_to_parameters(config)

# 列出所有配置
configs = config_manager.list_configs()
for config in configs:
    print(f"{config['name']}: {config['indicator_count']}个指标")
```

### 批量执行

```python
# 定义多个工作流配置
workflow_configs = [
    {
        'name': '短期策略',
        'workflow_type': 'multi_indicator',
        'parameters': {
            'indicator_configs': [...],
            'scan_scope': 'all',
            'filter_logic': FilterLogic.AND,
            'min_score_threshold': 0.6
        }
    },
    {
        'name': '长期策略',
        'workflow_type': 'multi_indicator', 
        'parameters': {
            'indicator_configs': [...],
            'scan_scope': 'watchlist',
            'filter_logic': FilterLogic.OR,
            'min_score_threshold': 0.5
        }
    }
]

# 批量执行
results = engine.batch_execute(
    workflow_configs=workflow_configs,
    show_progress=True,
    save_results=True
)
```

### 智能工作流

```python
from cli.commands.workflow.multi_indicator_workflow import SmartMultiIndicatorWorkflow

# 创建智能工作流
smart_workflow = SmartMultiIndicatorWorkflow(
    name="智能技术分析",
    enable_adaptive_weights=True,
    enable_dynamic_thresholds=True
)

# 执行多次以积累学习数据
for i in range(5):
    result = engine.execute_workflow(
        workflow=smart_workflow,
        parameters=parameters
    )
    # 让工作流从结果中学习
    smart_workflow.learn_from_execution(result)

# 获取学习洞察
insights = smart_workflow.get_learning_insights()
print(f"平均符合条件股票数: {insights['avg_qualified_stocks']:.1f}")
print(f"最有效指标: {insights['most_effective_indicators'][0]['indicator']}")
```

## 📊 结果处理

### 控制台输出
```python
# 简单摘要
engine.formatter.print_console_summary(result)

# 详细信息
engine.formatter.print_console_summary(result, show_details=True)

# 自定义显示数量
engine.formatter.print_console_summary(result, max_display=20)
```

### 导出结果
```python
# 导出为JSON
json_path = engine.formatter.save_json(result, "my_results.json")

# 导出为CSV
csv_path = engine.formatter.save_csv(result, "my_results.csv")

# 自动生成文件名
auto_path = engine.formatter.save_json(result)  # 自动命名

# 生成摘要报告
report_path = engine.formatter.generate_summary_report(result)
```

### 结果分析
```python
from cli.commands.workflow import WorkflowResultAnalyzer

analyzer = WorkflowResultAnalyzer()

# 分析指标相关性
correlations = analyzer.analyze_indicator_correlations(result)
print(f"指标相关性: {correlations}")

# 获取最佳指标组合
best_combo = analyzer.get_best_indicator_combination(result, top_n=3)
print(f"最佳指标组合: {best_combo}")
```

## 🎯 最佳实践

### 1. 指标选择
- **多样化**: 选择不同类型的指标（技术、基本面、量价）
- **互补性**: 避免选择高度相关的指标
- **权重平衡**: 合理分配指标权重，避免某个指标权重过高

### 2. 筛选逻辑
- **AND逻辑**: 适用于保守策略，要求所有条件都满足
- **OR逻辑**: 适用于宽松策略，满足任一条件即可
- **WEIGHTED逻辑**: 适用于复杂策略，基于综合评分

### 3. 性能优化
- **缓存机制**: 启用数据缓存，避免重复计算
- **并行处理**: 对于大量股票，使用并行处理
- **数据刷新**: 根据需要决定是否刷新数据

### 4. 配置管理
- **版本控制**: 为配置文件添加版本信息
- **命名规范**: 使用有意义的配置名称
- **文档记录**: 为每个配置添加说明文档

### 5. 结果验证
- **回测验证**: 对筛选结果进行历史回测
- **定期评估**: 定期评估指标的有效性
- **动态调整**: 根据市场变化调整参数

## 🔍 故障排除

### 常见问题

#### 1. 指标导入失败
```python
# 检查指标路径是否正确
try:
    from indicators.ma.price_below_ma import PriceBelowMAIndicator
except ImportError as e:
    print(f"指标导入失败: {e}")
    # 检查指标文件是否存在
```

#### 2. 数据获取失败
```python
# 检查数据源连接
parameters.refresh_data = True  # 强制刷新数据
parameters.timeout = 30  # 增加超时时间
```

#### 3. 内存不足
```python
# 减少并行处理数量
parameters.max_workers = 2

# 启用数据分批处理
parameters.batch_size = 100
```

#### 4. 结果为空
```python
# 检查筛选条件是否过于严格
parameters.min_score_threshold = 0.3  # 降低阈值
parameters.filter_logic = FilterLogic.OR  # 改为OR逻辑
```

### 调试模式
```python
import logging

# 启用调试日志
logging.basicConfig(level=logging.DEBUG)

# 显示详细执行信息
result = engine.execute_workflow(
    workflow=workflow,
    parameters=parameters,
    show_progress=True,
    debug=True
)
```

## 📚 示例集合

查看 `examples/example_workflows.py` 文件，包含以下示例：

1. **基础多指标工作流** - 展示基本使用方法
2. **工作流构建器模式** - 使用构建器创建复杂配置
3. **配置管理** - 保存、加载和管理配置
4. **批量执行工作流** - 同时执行多个策略
5. **智能工作流** - 使用机器学习优化

运行示例：
```bash
cd /path/to/workflow/examples
python example_workflows.py
```

## 🚀 扩展开发

### 自定义指标
```python
from indicators.base_indicator import BaseIndicator

class MyCustomIndicator(BaseIndicator):
    def __init__(self, param1, param2):
        super().__init__()
        self.name = "我的自定义指标"
        self.params = {'param1': param1, 'param2': param2}
    
    def calculate(self, stock):
        # 实现指标计算逻辑
        return {
            'passed': True,
            'score': 0.8,
            'custom_data': {...}
        }
```

### 自定义工作流
```python
from cli.commands.workflow.base_workflow import BaseWorkflow

class MyCustomWorkflow(BaseWorkflow):
    def filter_single_stock(self, stock, parameters):
        # 实现自定义筛选逻辑
        pass
    
    def post_process_results(self, results, parameters):
        # 实现自定义后处理逻辑
        pass
```

## 📄 许可证

本项目采用 MIT 许可证。详见 LICENSE 文件。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📞 支持

如有问题，请通过以下方式联系：
- 提交 GitHub Issue
- 发送邮件至项目维护者
- 查看项目文档和示例