"""
报告生成器 - 生成HTML报告
"""
import os
import json
from datetime import datetime
from typing import Dict, List, Any, Optional

HTML_TEMPLATE_HEADER = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts/dist/echarts.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; padding: 20px; max-width: 1200px; margin: 0 auto; }}
        h1 {{ color: #333; border-bottom: 2px solid #5470c6; padding-bottom: 10px; }}
        h2 {{ color: #5470c6; margin-top: 30px; }}
        h3 {{ color: #666; }}
        table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f5f5f5; }}
        .info-box {{ background-color: #f8f9fa; padding: 15px; border-radius: 8px; margin: 10px 0; }}
    </style>
</head>
<body>
    <h1>{title}</h1>
"""

HTML_TEMPLATE_FOOTER = """
    <hr>
    <p style='text-align: center; color: #999; font-size: 12px;'>报告自动生成</p>
</body>
</html>"""


LLM_PROMPT = """你是一个专业的HTML报告生成助手。请根据提供的数据生成HTML报告内容。

要求：
1. 直接输出HTML代码，不需要任何解释
2. 包含关键指标汇总表格、月度数据表格
3. 使用ECharts生成趋势图表
4. 计算同比环比增长率
5. 提供分析结论
6. html代码中利用好echarts生成图表、利用好表格表达数据，整体美观、极简风格
数据：{data}

请生成完整的HTML内容（只包含body内的内容）。"""

SQL_LOG = []

def log_sql_execution(sql: str, result: Dict = None, error: str = None):
    SQL_LOG.append({"timestamp": datetime.now().isoformat(), "sql": sql, "result": result, "error": error})

def get_sql_log() -> List[Dict]:
    return SQL_LOG

def clear_sql_log():
    SQL_LOG.clear()


class ReportGenerator:
    def __init__(self, model=None):
        self.model = model

    def export_report(self, title: str, analysis_results: Dict, query: str = "", format: str = "md") -> str:
        result_dir = os.path.join(os.getcwd(), "result")
        os.makedirs(result_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        timestamp_dir = os.path.join(result_dir, timestamp)
        os.makedirs(timestamp_dir, exist_ok=True)

        content = self.generate_html_report(title, analysis_results, query)
        filename = f"{title.replace(' ', '_')}_report.html"
        filepath = os.path.join(timestamp_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        log_content = self._generate_log(title, analysis_results, query, timestamp_dir)
        with open(os.path.join(timestamp_dir, f"{title.replace(' ', '_')}_report.log"), "w", encoding="utf-8") as f:
            f.write(log_content)

        return filepath

    def generate_html_report(self, title: str, analysis_results: Dict, query: str = "") -> str:
        html = HTML_TEMPLATE_HEADER.format(title=title)
        if query:
            html += f"<div class='info-box'><strong>查询:</strong> {query}</div>"

        if self.model:
            print("🔄 使用大模型生成报告内容...")
            html += self.generate_html_content_with_llm(analysis_results)

        html += HTML_TEMPLATE_FOOTER
        return html

    def generate_html_content_with_llm(self, analysis_results: Dict) -> str:
        if not self.model: return "<p>无模型可用</p>"
        try:
            from models import Message
            normalized = self._normalize_analysis_results(analysis_results)
            prompt = LLM_PROMPT.format(data=json.dumps(normalized, ensure_ascii=False, indent=2))
            response = self.model.invoke([Message(role="user", content=prompt)])

            if response.content:
                content = response.content
                if "<think>" in content:
                    parts = content.split("</think>")
                    if len(parts) > 1: content = parts[1]
                content = content.replace('```html', '').replace('```', '').strip()
                return content
            return "<p>大模型返回为空</p>"
        except Exception as e:
            return f"<p>大模型调用失败：{str(e)}</p>"

    def _normalize_analysis_results(self, data: Dict) -> Dict:
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except:
                return {"raw_data": data}
        
        if not isinstance(data, dict):
            return {"raw_data": str(data)}
        
        if "steps_results" in data: 
            return data
        
        return data

    def _generate_log(self, title: str, analysis_results: Dict, query: str, output_dir: str) -> str:
        log_lines = ["=" * 80, "报告生成日志", "=" * 80]
        log_lines.extend([f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", f"报告标题: {title}", f"用户查询: {query}", f"输出目录: {output_dir}", "-" * 80])
        log_lines.append("完整分析结果(JSON格式):")
        log_lines.append("-" * 80)
        log_lines.append(json.dumps(analysis_results, ensure_ascii=False, indent=2))
        log_lines.append("")
        log_lines.append("-" * 80)
        log_lines.append("SQL执行记录:")
        log_lines.append("-" * 80)
        sql_log = get_sql_log()
        if sql_log:
            log_lines.append(f"共执行 {len(sql_log)} 条SQL语句:")
            for i, rec in enumerate(sql_log, 1):
                log_lines.append(f"【SQL #{i}】")
                log_lines.append(f"  执行时间: {rec.get('timestamp', 'N/A')}")
                log_lines.append(f"  SQL语句: {rec.get('sql', '')}")
                if rec.get('error'):
                    log_lines.append(f"  执行结果: 错误 - {rec.get('error')}")
                else:
                    log_lines.append(f"  执行结果: 成功, 返回行数: {rec.get('result', {}).get('row_count', 0)}")
                log_lines.append("")
        else:
            log_lines.append("(无SQL执行记录)")
        log_lines.extend(["", "=" * 80, "日志结束", "=" * 80])
        return "\n".join(log_lines)