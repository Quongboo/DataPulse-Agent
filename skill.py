"""
Skill定义模块 - 标准Skill示例
吸取Sakuragent精华: 结构化配置、工具化、可扩展
"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional


@dataclass
class Skill:
    """
    标准Skill定义
    
    一个完整的Skill包含:
    - 业务场景描述
    - 数据需求 (表、字段、关联)
    - 查询条件模板
    - 分析流程步骤
    - 输出格式定义
    """
    name: str
    description: str
    tables: List[str]
    fields: Dict[str, List[str]]
    filters: List[str]
    analysis_steps: List[str]
    output_schema: Optional[Dict[str, Any]] = None
    system_prompt: Optional[str] = None
    
    def to_prompt(self) -> str:
        """转换为LLM提示词"""
        return f"""
业务场景: {self.description}
涉及数据表: {', '.join(self.tables)}
需要字段: {self.fields}
查询条件: {self.filters}
分析流程: {' -> '.join(self.analysis_steps)}
"""
    
    def to_tool_schema(self) -> Dict[str, Any]:
        """
        转换为LLM工具调用Schema (OpenAI Function Calling格式)
        让LLM可以直接调用此Skill
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "start_date": {
                            "type": "string",
                            "description": "开始日期，格式YYYY-MM-DD"
                        },
                        "end_date": {
                            "type": "string",
                            "description": "结束日期，格式YYYY-MM-DD"
                        },
                        "category": {
                            "type": "string",
                            "description": "商品类别筛选"
                        },
                        "region": {
                            "type": "string",
                            "description": "地区筛选"
                        }
                    }
                }
            }
        }


def get_all_skills() -> Dict[str, Skill]:
    """获取所有Skill（从外部skills文件夹加载）"""
    skills = {}
    try:
        from skills import load_all_skills as load_external_skills
        external_skills = load_external_skills()
        skills.update(external_skills)
    except ImportError:
        pass
    return skills


def get_skill(name: str) -> Skill:
    """获取Skill定义"""
    return get_all_skills().get(name)


def list_skills() -> List[str]:
    """列出所有可用Skill"""
    return list(get_all_skills().keys())
