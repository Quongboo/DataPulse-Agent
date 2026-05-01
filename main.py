"""
智能问数系统 - 主入口
"""
import json
from agent import create_agent


def run_query(user_q: str, system_prompt: str = None):
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)

    search_prompt = f"{system_prompt or '请分析用户查询'}\n用户查询：{user_q}"

    agent = create_agent(
        model=config.get('default_model', 'minimax'),
        db_config=config.get('database')
    )

    result = agent.run(search_prompt)
    print(f"回复: {result['response'] if result['response'] else '无'}")
    if result.get('html_report'):
        print(f"\nHTML报告已生成: {result['html_report']}")
    return result


def main():
    import time
    s_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    
    user_q = "查询公司名称为：XXXX公司，分析其2025年全年的营收情况，包括同比环比数据，并使用echarts绘制图表，并据此预测2026年的营收情况"
    system_prompt = """用户输入的公司名称不一定准确，你需要结合表中结果匹配准确的公司名称，不需要用户二次确认，之后都基于准确的公司名称进行查询和生成。如果公司不存在，请提示用户输入正确的公司名称。注意用户需要你分析的时间，不允许偏离。生成的报告需要用echarts进行图表数据的绘制。你需要在报告中最后一部分说清楚你的分析与计算思路"""

    run_query(user_q, system_prompt)
    e_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    print(f"\n时间：{s_time} -> {e_time}")


if __name__ == "__main__":
    main()