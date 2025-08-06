# 底部抬升扫描工具使用说明

## 功能描述

`scan_lifting.py` 是一个用于扫描自选股票底部抬升模式的命令行工具。它可以：

1. 自动刷新所有自选股票数据到最新日期
2. 对每只股票运行底部抬升算法
3. 识别最近1个月内有底部抬升模式的股票
4. 输出详细的分析结果和统计信息
5. 将结果保存为JSON格式文件

## 使用方法

### 基本用法

```bash
# 扫描中国市场自选股票（默认会刷新数据）
python cli/commands/scan_lifting.py --market cn

# 扫描时不刷新数据（使用现有数据）
python cli/commands/scan_lifting.py --market cn --no-refresh

# 指定输出文件名
python cli/commands/scan_lifting.py --market cn --output my_scan_result.json
```

### 参数说明

- `--market`: 指定市场（cn=中国市场，us=美国市场等）
- `--no-refresh`: 跳过数据刷新，直接使用现有数据
- `--output`: 指定输出文件名（可选，默认为时间戳命名）
- `--source`: 指定数据源（可选，默认为 'akshare'）

### 输出说明

扫描完成后会显示：
- 扫描统计信息（总股票数、发现底部抬升股票数、命中率）
- 发现底部抬升的股票列表，包括：
  - 股票代码和名称
  - 最后一个底部抬升区域的时间范围
  - 窗口涨幅和持续天数

结果文件保存在 `/Users/xiangshuhan/Documents/code/python/projects/investing/data/exports/` 目录下。

### JSON输出格式

```json
{
  "stocks_with_lifting": [
    {
      "symbol": "000938",
      "market": "cn",
      "name": "紫光股份",
      "display_name": "紫光股份(000938)",
      "last_lifting_region": {
        "start_date": "2025-07-07",
        "end_date": "2025-08-01",
        "window_gain": 4.79,
        "duration_days": 25,
        "minima_count": 4
      },
      "total_regions": 1,
      "statistics": {
        "total_regions": 1,
        "avg_duration": 25.0,
        "avg_gain": 4.79,
        "success_rate": 100.0,
        "max_gain": 4.79,
        "min_gain": 4.79
      }
    }
  ],
  "scan_info": {
    "scan_time": "2025-08-06 15:33:45",
    "total_stocks": 298,
    "stocks_with_lifting": 23,
    "hit_rate": 7.7,
    "scan_range": "最近1个月",
    "market": "cn"
  }
}
```

## 注意事项

1. 首次运行建议不使用 `--no-refresh` 参数，确保数据是最新的
2. 扫描过程可能需要几分钟时间，取决于自选股票数量
3. 确保网络连接正常，以便数据刷新功能正常工作
4. 输出文件会自动创建 exports 目录（如果不存在）