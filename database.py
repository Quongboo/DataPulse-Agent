"""
数据库连接和查询模块
"""
import os
import json
import pandas as pd
from typing import Dict, Any
from sqlalchemy import create_engine, text


def load_db_config():
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f).get("database", {})
    return {}


class DatabaseConnector:
    def __init__(self, connection_string: str = None, db_config: Dict[str, Any] = None):
        if connection_string:
            self.engine = create_engine(connection_string)
        else:
            default_config = load_db_config()
            if db_config: default_config.update(db_config)
            db_config = {
                "user": os.getenv("DB_USER", default_config.get("user", "root")),
                "password": os.getenv("DB_PASSWORD", default_config.get("password", "")),
                "host": os.getenv("DB_HOST", default_config.get("host", "localhost")),
                "port": os.getenv("DB_PORT", default_config.get("port", 3306)),
                "database": os.getenv("DB_NAME", default_config.get("database", "test_db"))
            }
            conn_str = f"mysql+pymysql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['database']}"
            self.engine = create_engine(conn_str)

    def query(self, sql: str) -> pd.DataFrame:
        with self.engine.connect() as conn:
            result = conn.execute(text(sql))
            return pd.DataFrame(result.fetchall(), columns=result.keys())

    def test_connection(self) -> bool:
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            print(f"数据库连接失败: {e}")
            return False

    def get_schema(self) -> Dict[str, list]:
        schema = {}
        try:
            with self.engine.connect() as conn:
                tables = conn.execute(text("SHOW TABLES")).fetchall()
                for (table_name,) in tables:
                    columns = conn.execute(text(f"SHOW COLUMNS FROM {table_name}")).fetchall()
                    schema[table_name] = [col[0] for col in columns]
        except Exception as e:
            print(f"获取schema失败: {e}")
        return schema

    def get_table_schema(self, table_name: str) -> list:
        try:
            with self.engine.connect() as conn:
                columns = conn.execute(text(f"SHOW COLUMNS FROM {table_name}")).fetchall()
                return [col[0] for col in columns]
        except Exception as e:
            return []

    def get_all_tables(self) -> list:
        try:
            with self.engine.connect() as conn:
                tables = conn.execute(text("SHOW TABLES")).fetchall()
                return [t[0] for t in tables]
        except Exception:
            return []

    def get_table_data(self, table_name: str, limit: int = 10) -> pd.DataFrame:
        return self.query(f"SELECT * FROM {table_name} LIMIT {limit}")
