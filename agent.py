"""
智能数据分析 Agent - Skill-based workflow
"""
import json
from typing import Dict, Any, Optional, List, Union
from models import BaseModel, Message, get_model_from_config
from database import DatabaseConnector
from skill import Skill, get_skill, list_skills
from sql_generator import SQLGenerator
from report_generator import ReportGenerator
from dataclasses import dataclass

@dataclass
class AgentConfig:
    max_tool_calls: int = 20
    debug: bool = True

class Agent:
    def __init__(self, model: Union[str, BaseModel] = "minimax", db_config: Dict = None):
        self.config = AgentConfig()
        self.model = get_model_from_config(model) if isinstance(model, str) else model
        self.db = DatabaseConnector(db_config=db_config) if db_config else None
        self.sql_generator = SQLGenerator(self.db.get_schema() if self.db else None)
        self._current_skill: Optional[Skill] = None
        
        if self.config.debug:
            print(f"✅ Agent初始化完成, 模型: {self.model.model_id}, 数据库: {'MySQL' if self.db else '未配置'}")
    
    def _get_system_prompt(self) -> str:
        skill_objects = [get_skill(n) for n in list_skills() if get_skill(n)]
        skill_list = "\n".join([f"- {s.name}: {s.description}" for s in skill_objects])
        
        return f"""你是一个专业的数据分析助手，根据用户查询执行完整的数据分析工作流。
                可用工具:
                1. list_skills - 列出所有可用的分析技能
                2. get_schema - 获取数据库表结构
                3. execute_query - 执行SQL查询
                4. generate_sql - 根据技能生成SQL
                5. analyze_data - 分析数据
                6. export_report - 导出分析报告

                工作流程:
                1. 首先匹配用户查询对应的Skill
                2. 获取数据表结构
                3. 生成SQL并执行查询
                4. 使用analyze_data分析数据
                5. 使用export_report生成HTML报告

                可用 Skills:
                {skill_list}
                请用中文回复用户。"""

    TOOL_DEFINITIONS = [
        {"name": "list_skills", "description": "列出所有可用的分析技能", "parameters": {}},
        {"name": "get_schema", "description": "获取数据库表结构", "parameters": {"type": "object", "properties": {"table_name": {"type": "string"}}}},
        {"name": "execute_query", "description": "执行SQL查询并返回结果", "parameters": {"type": "object", "properties": {"sql": {"type": "string", "description": "SQL语句"}}, "required": ["sql"]}},
        {"name": "generate_sql", "description": "根据技能和参数生成SQL查询", "parameters": {"type": "object", "properties": {"skill_name": {"type": "string"}, "params": {"type": "object"}}, "required": ["skill_name"]}},
        {"name": "export_report", "description": "导出分析报告", "parameters": {"type": "object", "properties": {"title": {"type": "string"}, "analysis_results": {"type": "object", "description": "分析结果"}, "query": {"type": "string"}, "format": {"type": "string"}}, "required": ["title", "analysis_results"]}},
    ]

    def _get_tool_schemas(self) -> List[Dict[str, Any]]:
        return [{"name": t["name"], "description": t["description"], "parameters": t["parameters"]} for t in self.TOOL_DEFINITIONS]

    def _match_skill(self, prompt: str) -> Optional[Skill]:
        skill_names = list_skills()
        if self.config.debug:
            print("可用技能列表:", skill_names)
        if not skill_names:
            return None

        skills_info = []
        for n in skill_names:
            s = get_skill(n)
            if s:
                skills_info.append({"name": s.name, "description": s.description})
        if not skills_info:
            return None

        system_prompt = f"""你是一个智能技能匹配助手。请根据用户的查询，选择最适合的技能。

可用技能列表:
{json.dumps(skills_info, ensure_ascii=False)}

请仅返回最匹配的技能名称，如果没有合适的技能，请返回"none"。"""

        try:
            response = self.model.invoke(messages=[Message(role="system", content=system_prompt), Message(role="user", content=f"用户查询: {prompt}")])
            skill_name = response.content.strip()
            if skill_name and skill_name.lower() != "none":
                skill = get_skill(skill_name)
                if skill:
                    return skill
        except Exception as e:
            if self.config.debug:
                print(f"⚠️ Skill匹配失败: {e}")
        return None

    def _execute_tool(self, tool_call: Dict) -> Dict[str, Any]:
        func_name = tool_call.get("function", {}).get("name")
        func_args = tool_call.get("function", {}).get("arguments", {})
        if isinstance(func_args, str):
            try:
                func_args = json.loads(func_args)
            except json.JSONDecodeError:
                return {"error": f"参数解析失败: {func_args}"}
        if not func_args:
            func_args = {}

        if self.config.debug:
            print(f"\n🔧 调用工具: {func_name}({json.dumps(func_args, ensure_ascii=False)})")

        tool_method = getattr(self, f"_tool_{func_name}", None)
        if tool_method:
            result = tool_method(**func_args)
            if self.config.debug:
                result_str = str(result)
                print(f"   结果: {result_str[:200]}..." if len(result_str) > 200 else f"   结果: {result_str}")
            return {"result": result}
        return {"error": f"未知工具: {func_name}"}

    def _tool_list_skills(self, **kwargs) -> str:
        skills = list_skills()
        result = []
        for n in skills:
            s = get_skill(n)
            if s:
                result.append({"name": s.name, "description": s.description})
        return json.dumps(result, ensure_ascii=False)

    def _tool_get_schema(self, table_name: str = None, **kwargs) -> str:
        if not self.db:
            return json.dumps({"error": "数据库未配置"}, ensure_ascii=False)
        schema = self.db.get_table_schema(table_name) if table_name else self.db.get_all_tables()
        return json.dumps(schema, ensure_ascii=False)

    def _tool_execute_query(self, sql: str, **kwargs) -> str:
        if not self.db:
            return json.dumps({"error": "数据库未配置"}, ensure_ascii=False)
        try:
            df = self.db.query(sql)
            from report_generator import log_sql_execution
            log_sql_execution(sql=sql, result={"row_count": len(df)})
            
            def convert_value(x):
                import datetime
                from decimal import Decimal
                if isinstance(x, Decimal):
                    return float(x)
                if isinstance(x, (datetime.datetime, datetime.date)):
                    return x.isoformat()
                return x
            
            data_list = []
            for _, row in df.iterrows():
                converted = {}
                for col, val in row.items():
                    converted[col] = convert_value(val)
                data_list.append(converted)
            
            result = {"row_count": len(df), "columns": df.columns.tolist(), "data": data_list}
            if self.config.debug:
                print(f"   ✅ 查询成功: {len(df)} 条记录")
            return json.dumps(result, ensure_ascii=False)
        except Exception as e:
            from report_generator import log_sql_execution
            log_sql_execution(sql=sql, error=str(e))
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    def _tool_generate_sql(self, skill_name: str = None, params: Dict = None, **kwargs) -> str:
        if not skill_name:
            return json.dumps({"error": "缺少skill_name参数"}, ensure_ascii=False)
        skill = get_skill(skill_name)
        if not skill:
            return json.dumps({"error": f"未找到Skill: {skill_name}"}, ensure_ascii=False)
        try:
            sql = self.sql_generator.generate_sql(skill, params or {})
            return json.dumps({"status": "success", "sql": sql, "skill": skill.name}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    def _tool_export_report(self, title: str = None, analysis_results: Any = None, query: str = "", format: str = "html", **kwargs) -> str:
        if not analysis_results:
            return json.dumps({"error": "缺少analysis_results参数"}, ensure_ascii=False)
        try:
            if isinstance(analysis_results, str):
                analysis_results = analysis_results.strip()
                try:
                    analysis_results = json.loads(analysis_results)
                except json.JSONDecodeError:
                    try:
                        from ast import literal_eval
                        analysis_results = literal_eval(analysis_results)
                    except:
                        pass
            generator = ReportGenerator(model=self.model)
            filename = generator.export_report(
                title=title or "分析报告",
                analysis_results=analysis_results,
                query=query,
                format=format
            )
            return json.dumps({"status": "success", "filename": filename, "format": format, "message": f"报告已导出到 {filename}"}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    def run(self, prompt: str) -> Dict[str, Any]:
        from report_generator import clear_sql_log
        clear_sql_log()
        
        messages = [Message(role="system", content=self._get_system_prompt()), Message(role="user", content=prompt)]
        final_response, analysis_results, html_report_file = None, None, None

        if self.config.debug:
            print(f"\n📝 用户查询: {prompt}")
        
        self._current_skill = self._match_skill(prompt)
        if self._current_skill and self.config.debug:
            print(f"🎯 匹配到技能: {self._current_skill.name}")

        tool_calls_count = 0
        while tool_calls_count < self.config.max_tool_calls:
            response = self.model.invoke(messages=messages, tools=self._get_tool_schemas())
            
            if not response.tool_calls:
                if response.content:
                    final_response = response.content
                    messages.append(Message(role="assistant", content=response.content))
                break

            tool_calls_count += 1
            messages.append(Message(role="assistant", content=response.content, tool_calls=response.tool_calls))

            for tool_call in response.tool_calls:
                result = self._execute_tool(tool_call)
                result_content = result.get("result", "")
                result_str = str(result_content)
                if len(result_str) > 2000:
                    result_content = result_str[:2000] + "... (结果已截断)"
                
                messages.append(Message(role="tool", content=result_str, tool_call_id=tool_call.get("id")))
                
                func_name = tool_call.get("function", {}).get("name")
                if func_name == "export_report":
                    try:
                        report_result = json.loads(result["result"])
                        if report_result.get("status") == "success":
                            html_report_file = report_result.get("filename")
                    except:
                        pass
                if func_name == "analyze_data":
                    try:
                        analyze_result = json.loads(result["result"])
                        if analyze_result.get("status") == "success":
                            analysis_results = analyze_result.get("result")
                    except:
                        pass

        if not html_report_file and analysis_results:
            try:
                generator = ReportGenerator(model=self.model)
                title = f"{prompt[:30]}...分析报告" if len(prompt) > 30 else f"{prompt}分析报告"
                html_report_file = generator.export_report(title=title, analysis_results=analysis_results, query=prompt, format="html")
            except Exception as e:
                if self.config.debug:
                    print(f"⚠️ 自动生成报告失败: {str(e)}")

        return {"response": final_response, "html_report": html_report_file, "analysis_results": analysis_results, "skill": self._current_skill.name if self._current_skill else None}

def create_agent(model: Union[str, BaseModel] = "minimax", db_config: Dict = None) -> Agent:
    return Agent(model=model, db_config=db_config)
