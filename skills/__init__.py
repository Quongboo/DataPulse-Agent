"""
Skill 加载器 - 自动加载 skills/ 文件夹中的所有 Skill

支持两种格式：
1. Python 模块格式（.py 文件）
2. Markdown 格式（SKILL.md 文件夹）
"""
import os
import importlib
import re
from typing import Dict

# 延迟导入避免循环依赖
Skill = None

# Skill缓存，避免重复加载
_skills_cache: Dict[str, 'Skill'] = None
_cache_loaded = False


def _lazy_import_skill():
    global Skill
    if Skill is None:
        from skill import Skill
    return Skill


def parse_markdown_skill(skill_dir: str) -> 'Skill':
    """
    从 SKILL.md 文件解析 Skill

    Args:
        skill_dir: Skill 文件夹路径

    Returns:
        Skill 实例
    """
    md_path = os.path.join(skill_dir, 'SKILL.md')
    if not os.path.exists(md_path):
        raise ValueError(f"SKILL.md 不存在: {md_path}")

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 解析 YAML frontmatter
    frontmatter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    if not frontmatter_match:
        raise ValueError("SKILL.md 缺少 YAML frontmatter")

    frontmatter = frontmatter_match.group(1)

    # 提取字段
    name = _extract_yaml_field(frontmatter, 'name')
    description = _extract_yaml_field(frontmatter, 'description')

    # 从正文提取信息
    tables = _extract_tables_from_md(content)
    fields = _extract_fields_from_md(content)
    filters = _extract_filters_from_md(content)
    analysis_steps = _extract_analysis_steps(content)

    SkillClass = _lazy_import_skill()
    return SkillClass(
        name=name,
        description=description,
        tables=tables,
        fields=fields,
        filters=filters,
        analysis_steps=analysis_steps,
        output_schema=None,
        system_prompt=description
    )


def _extract_yaml_field(content: str, field_name: str) -> str:
    """从 YAML 内容中提取字段"""
    match = re.search(rf'^{field_name}:\s*(.*)$', content, re.MULTILINE)
    return match.group(1).strip() if match else ''


def _extract_tables_from_md(content: str) -> list:
    """从 Markdown 中提取数据表列表"""
    tables_section = re.search(r'### 涉及数据表\n(.*?)(?=\n###|\Z)', content, re.DOTALL)
    if not tables_section:
        return []

    table_content = tables_section.group(1)
    table_rows = re.findall(r'\|([^|]+)\|([^|]+)\|', table_content)
    return [row[0].strip() for row in table_rows if row[0].strip() and row[0].strip() != '表名' and not row[0].strip().startswith('-')]


def _extract_fields_from_md(content: str) -> dict:
    """从 Markdown 中提取字段信息"""
    fields = {}
    fields_section = re.search(r'### 需要字段\n(.*?)(?=\n##|\Z)', content, re.DOTALL)
    if not fields_section:
        return fields

    table_blocks = re.findall(r'\*\*([^*]+):\*\*(.*?)(?=\n\*\*|\Z)', fields_section.group(1), re.DOTALL)
    for table_name, fields_text in table_blocks:
        field_list = re.findall(r'- (\w+):', fields_text)
        fields[table_name.strip()] = field_list

    return fields


def _extract_filters_from_md(content: str) -> list:
    """从 Markdown 中提取查询条件"""
    filters = []
    sql_block = re.search(r'```sql\n(.*?)```', content, re.DOTALL)
    if not sql_block:
        return filters

    sql_content = sql_block.group(1)
    lines = sql_content.split('\n')
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith('--'):
            filters.append(stripped)

    return filters


def _extract_analysis_steps(content: str) -> list:
    """从 Markdown 中提取分析步骤"""
    step_matches = re.findall(r'### 第[\u4e00-\u9fa50-9]+步：(.+)', content)
    return [match.strip() for match in step_matches]


def load_all_skills(use_cache: bool = True) -> Dict[str, 'Skill']:
    """
    自动加载 skills/ 文件夹中的所有 Skill

    Args:
        use_cache: 是否使用缓存，默认True

    Returns:
        Dict[str, Skill]: Skill名称到Skill实例的映射
    """
    global _skills_cache, _cache_loaded

    # 如果已加载过且使用缓存，则直接返回
    if use_cache and _cache_loaded and _skills_cache is not None:
        return _skills_cache

    skills: Dict[str, 'Skill'] = {}
    skills_dir = os.path.dirname(__file__)

    # 遍历 skills/ 文件夹
    for entry in os.listdir(skills_dir):
        entry_path = os.path.join(skills_dir, entry)

        # 跳过 __pycache__ 和隐藏文件夹
        if entry.startswith('_') or entry.startswith('.'):
            continue

        if os.path.isfile(entry_path) and entry.endswith('.py') and entry != '__init__.py':
            # 加载 Python 模块格式的 Skill
            module_name = entry[:-3]
            try:
                module = importlib.import_module(f'skills.{module_name}')
                for name in dir(module):
                    obj = getattr(module, name)
                    if isinstance(obj, type) and issubclass(obj, _lazy_import_skill()) and obj != Skill:
                        skill_instance = obj()
                        skills[skill_instance.name] = skill_instance
                        print(f"✅ 加载 Python Skill: {skill_instance.name}")
                if hasattr(module, 'register_skill'):
                    getattr(module, 'register_skill')()
            except Exception as e:
                print(f"⚠️ 加载 Python Skill {module_name} 失败: {e}")

        elif os.path.isdir(entry_path):
            # 加载 Markdown 格式的 Skill（文件夹包含 SKILL.md）
            md_path = os.path.join(entry_path, 'SKILL.md')
            if os.path.exists(md_path):
                try:
                    skill_instance = parse_markdown_skill(entry_path)
                    skills[skill_instance.name] = skill_instance
                    print(f"✅ 加载 Markdown Skill: {skill_instance.name}")
                except Exception as e:
                    print(f"⚠️ 加载 Markdown Skill {entry} 失败: {e}")

    # 更新缓存
    _skills_cache = skills
    _cache_loaded = True

    return skills


def get_skill(name: str) -> 'Skill':
    """获取指定名称的 Skill"""
    skills = load_all_skills()
    return skills.get(name)


def list_skills() -> list:
    """列出所有已加载的 Skill"""
    skills = load_all_skills()
    return list(skills.keys())


# 预加载所有 Skill（只加载一次）
load_all_skills(use_cache=True)