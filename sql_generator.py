"""
SQL生成器 - 根据Skill生成SQL查询
"""
from typing import Dict, Any
from skill import Skill


class SQLGenerator:
    def __init__(self, schema: Dict[str, list] = None):
        self.schema = schema

    def generate_sql(self, skill: Skill, params: Dict[str, Any]) -> str:
        select_fields = []
        for table, fields in skill.fields.items():
            for field in fields:
                if field in self.schema.get(table, []):
                    select_fields.append(f"{table}.{field}")

        tables = skill.tables
        from_clause = tables[0]

        join_clauses, joined_tables = [], {tables[0]}
        for i in range(1, len(tables)):
            right = tables[i]
            for left in joined_tables:
                # 使用默认关联规则：{表名}_id
                join_col = f"{left[:-1]}_id" if left.endswith('s') else f"{left}_id"
                join_clauses.append(f"LEFT JOIN {right} ON {left}.{join_col} = {right}.{join_col}")
                joined_tables.add(right)
                break

        where_conditions = []
        for filter_template in skill.filters:
            try:
                where_conditions.append(filter_template.format(**params))
            except KeyError: pass

        sql_parts = [f"SELECT {', '.join(select_fields)}", f"FROM {from_clause}"]
        if join_clauses: sql_parts.extend(join_clauses)
        if where_conditions: sql_parts.append(f"WHERE {' AND '.join(where_conditions)}")

        if any(kw in str(skill.analysis_steps) for kw in ["热销", "统计", "占比", "TOP"]):
            group_field = next((f"{t}.product_id" for t in tables if "product" in t and "product_id" in self.schema.get(t, [])), None)
            if not group_field: group_field = next((f"{t}.customer_id" for t in tables if "customer" in t and "customer_id" in self.schema.get(t, [])), None)
            if group_field: sql_parts.append(f"GROUP BY {group_field}")

        return "\n".join(sql_parts)
    def generate_count_sql(self, skill: Skill, params: Dict[str, Any]) -> str:
        base_sql = self.generate_sql(skill, params)
        return base_sql.replace("SELECT", "SELECT COUNT(*)", 1).split("GROUP BY")[0]
