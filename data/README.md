# 数据目录说明

本目录包含投资策略分析系统的数据文件，按照以下结构组织：

## 目录结构

```
data/
├── databases/          # 数据库文件
├── logs/              # 日志文件
├── imports/           # 导入文件目录
└── exports/           # 导出文件目录
```

## imports/ 目录

用于存放批量回测的输入文件，支持以下格式：

### 1. 纯文本格式 (.txt)
```
# 示例：example_stocks.txt
# 每行一个股票代码，以#开头的行为注释
000001
000002
002230
600036
600519
```

### 2. CSV 格式 (.csv)
```
# 示例：example_stocks.csv
# 格式：股票代码,市场
000001,cn
000002,cn
002230,cn
600036,cn
600519,cn
```

### 3. JSON 格式 (.json)
```json
{
  "stocks": [
    {"symbol": "000001", "market": "cn"},
    {"symbol": "000002", "market": "cn"},
    {"symbol": "002230", "market": "cn"},
    {"symbol": "600036", "market": "cn"},
    {"symbol": "600519", "market": "cn"}
  ]
}
```

或简单列表格式：
```json
["000001", "000002", "002230", "600036", "600519"]
```

## exports/ 目录

用于存放回测结果和分析报告，主要包含：

- **回测结果文件** (.json)：包含详细的回测数据、交易记录和统计信息
- **扫描结果文件** (.json)：包含股票扫描和筛选结果
- **分析报告** (.json)：包含策略分析和性能评估

## 使用方式

### 批量回测

```bash
# 使用相对路径（从 data/imports/ 目录读取）
python cli/commands/strategy/run_strategy.py --batch-file example_stocks.txt --market cn

# 使用绝对路径
python cli/commands/strategy/run_strategy.py --batch-file /path/to/your/stocks.txt --market cn
```

### 结果导出

```bash
# 使用相对路径（保存到 data/exports/ 目录）
python cli/commands/strategy/run_strategy.py --symbol 000001 --output result.json

# 使用绝对路径
python cli/commands/strategy/run_strategy.py --symbol 000001 --output /path/to/your/result.json
```

## 注意事项

1. **文件编码**：所有文本文件请使用 UTF-8 编码
2. **文件权限**：确保程序对 imports 目录有读权限，对 exports 目录有写权限
3. **文件大小**：建议单个批量文件不超过 1000 只股票，以确保处理性能
4. **备份**：重要的结果文件建议定期备份

## 示例文件

目录中已包含以下示例文件：

- `example_stocks.txt` - 纯文本格式示例
- `example_stocks.csv` - CSV格式示例  
- `example_stocks.json` - JSON格式示例

您可以参考这些文件创建自己的股票列表文件。