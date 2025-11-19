"""
多环境配置加载器
"""
import yaml
import os
from pathlib import Path
from typing import Dict, Any
from app.core.config import Settings


class ConfigLoader:
    """配置加载器 - 支持 YAML 配置文件"""
    
    @staticmethod
    def load_from_yaml(config_path: str = None) -> Dict[str, Any]:
        """从 YAML 文件加载配置"""
        if config_path is None:
            # 根据环境变量确定配置文件路径
            env = os.getenv("ENVIRONMENT", "dev")
            config_path = f"config/config.{env}.yaml"
        
        config_file = Path(config_path)
        
        if not config_file.exists():
            # 尝试使用默认配置文件
            default_config = Path("config/config.yaml")
            if default_config.exists():
                config_file = default_config
            else:
                return {}
        
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        return config or {}
    
    @staticmethod
    def merge_with_env(config: Dict[str, Any]) -> Dict[str, Any]:
        """合并环境变量到配置"""
        # 环境变量优先级更高
        # 例如：DATABASE__POSTGRES__HOST 会覆盖 config['database']['postgres']['host']
        for key, value in os.environ.items():
            if '__' in key:
                parts = key.lower().split('__')
                current = config
                for part in parts[:-1]:
                    if part not in current:
                        current[part] = {}
                    current = current[part]
                current[parts[-1]] = value
        
        return config


def load_settings() -> Settings:
    """加载设置（优先使用环境变量，其次使用配置文件）"""
    # 先尝试从 YAML 加载
    yaml_config = ConfigLoader.load_from_yaml()
    
    # 合并环境变量
    config = ConfigLoader.merge_with_env(yaml_config)
    
    # 将配置转换为环境变量格式（扁平化）
    env_vars = {}
    
    def flatten_dict(d: Dict, parent_key: str = ''):
        for k, v in d.items():
            new_key = f"{parent_key}_{k}".upper() if parent_key else k.upper()
            if isinstance(v, dict):
                flatten_dict(v, new_key)
            else:
                env_vars[new_key] = str(v)
    
    flatten_dict(config)
    
    # 设置环境变量（如果尚未设置）
    for key, value in env_vars.items():
        if key not in os.environ:
            os.environ[key] = value
    
    # 返回 Settings 实例（会从环境变量读取）
    return Settings()

