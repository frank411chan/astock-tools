# A股数据工具集 (AStock Tools)

基于 Python 的 A 股数据获取和分析工具集，集成 Tushare Pro 和 AKShare 数据源。

## 功能特性

- 📊 **股票数据获取**：日线、实时行情、基本面数据
- 🤖 **自动化报告**：生成 Markdown 格式财经分析报告
- 📰 **公众号发布**：自动发布到微信公众号
- 📈 **数据可视化**：生成图表和封面图

## 安装依赖

```bash
pip install tushare pandas requests markdown
```

## 配置

1. 获取 Tushare Pro Token：https://tushare.pro
2. 配置 Token：修改脚本中的 TOKEN 变量

## 使用示例

### 获取股票数据

```python
from stock_data_fetcher import StockDataFetcher

fetcher = StockDataFetcher("your_token")
data = fetcher.get_daily_data("000001.SZ", "20240301", "20240315")
print(data)
```

### 发布到公众号

```bash
python wechat_publisher.py publish \
  --title "A股日报" \
  --file article.md \
  --cover cover.jpg
```

## 文件说明

- `stock_data_fetcher.py` - 股票数据获取类
- `tushare_cli.py` - 命令行数据工具
- `wechat_publisher.py` - 公众号发布工具

## 免责声明

本工具仅供学习研究使用，不构成投资建议。股市有风险，投资需谨慎。

## License

MIT License
