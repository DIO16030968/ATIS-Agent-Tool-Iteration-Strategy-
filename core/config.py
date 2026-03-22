"""
ATIS配置管理

统一的配置管理和清理机制
"""

import os
import time
import json
from dataclasses import dataclass, field
from typing import Optional, List
from pathlib import Path


@dataclass
class LoggingConfig:
    """日志配置"""
    enabled: bool = True
    log_dir: str = "/tmp/atis_logs"
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    max_days: int = 7  # 保留7天
    max_entries: int = 10000  # 单文件最多条目数
    compress_old: bool = False  # 是否压缩旧日志


@dataclass
class HistoryConfig:
    """历史记录配置"""
    max_in_memory: int = 100  # 内存中最多保留条数
    persist_to_disk: bool = False  # 是否持久化到磁盘
    persist_dir: str = "/tmp/atis_history"
    auto_cleanup_on_start: bool = True  # 启动时自动清理


@dataclass
class StatsConfig:
    """统计配置"""
    enabled: bool = True
    window_size: int = 1000  # 滑动窗口大小（最近N次）
    save_interval: int = 100  # 每N次保存一次


@dataclass
class CleanupConfig:
    """清理配置"""
    enabled: bool = True
    cleanup_on_start: bool = True
    cleanup_interval_hours: int = 24  # 每24小时清理一次
    max_log_files: int = 10  # 最多保留日志文件数
    max_temp_files: int = 50  # 最多保留临时文件数


@dataclass
class ATISConfig:
    """
    ATIS全局配置
    
    统一管理所有配置项，避免垃圾文件和代码膨胀
    """
    
    # 日志配置
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    
    # 历史记录配置
    history: HistoryConfig = field(default_factory=HistoryConfig)
    
    # 统计配置
    stats: StatsConfig = field(default_factory=StatsConfig)
    
    # 清理配置
    cleanup: CleanupConfig = field(default_factory=CleanupConfig)
    
    # 执行配置
    executor_name: str = "playwright"
    auto_adjust: bool = True
    max_retries: int = 3
    max_adjustments: int = 2
    
    def __post_init__(self):
        """初始化后自动创建目录"""
        if self.logging.enabled:
            Path(self.logging.log_dir).mkdir(parents=True, exist_ok=True)
        
        if self.history.persist_to_disk:
            Path(self.history.persist_dir).mkdir(parents=True, exist_ok=True)
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'logging': {
                'enabled': self.logging.enabled,
                'log_dir': self.logging.log_dir,
                'max_file_size_mb': self.logging.max_file_size / 1024 / 1024,
                'max_days': self.logging.max_days,
            },
            'history': {
                'max_in_memory': self.history.max_in_memory,
                'persist_to_disk': self.history.persist_to_disk,
            },
            'cleanup': {
                'enabled': self.cleanup.enabled,
                'cleanup_on_start': self.cleanup.cleanup_on_start,
            }
        }
    
    @classmethod
    def from_file(cls, config_path: str) -> "ATISConfig":
        """从文件加载配置"""
        if not os.path.exists(config_path):
            return cls()  # 返回默认配置
        
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return cls(
            logging=LoggingConfig(**data.get('logging', {})),
            history=HistoryConfig(**data.get('history', {})),
            stats=StatsConfig(**data.get('stats', {})),
            cleanup=CleanupConfig(**data.get('cleanup', {})),
        )
    
    def save_to_file(self, config_path: str):
        """保存配置到文件"""
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)


class CleanupManager:
    """
    清理管理器
    
    自动清理旧日志、临时文件，防止磁盘膨胀
    """
    
    def __init__(self, config: CleanupConfig):
        self.config = config
        self._last_cleanup_time: Optional[float] = None
    
    def cleanup_if_needed(self, force: bool = False):
        """
        如果需要，执行清理
        
        Args:
            force: 强制清理，忽略时间间隔
        """
        if not self.config.enabled:
            return
        
        now = time.time()
        
        # 检查是否需要清理
        if not force and self._last_cleanup_time:
            hours_since_last = (now - self._last_cleanup_time) / 3600
            if hours_since_last < self.config.cleanup_interval_hours:
                return  # 还未到清理时间
        
        self._perform_cleanup()
        self._last_cleanup_time = now
    
    def cleanup_on_start(self):
        """启动时清理"""
        if self.config.enabled and self.config.cleanup_on_start:
            self._perform_cleanup()
    
    def _perform_cleanup(self):
        """执行清理操作"""
        print("🧹 ATIS 自动清理开始...")
        
        cleaned_count = 0
        cleaned_size = 0
        
        # 1. 清理旧日志文件
        count, size = self._cleanup_old_logs()
        cleaned_count += count
        cleaned_size += size
        
        # 2. 清理临时文件
        count, size = self._cleanup_temp_files()
        cleaned_count += count
        cleaned_size += size
        
        # 3. 清理过期历史记录
        count = self._cleanup_old_history()
        cleaned_count += count
        
        if cleaned_count > 0:
            print(f"✅ 清理完成: {cleaned_count} 个文件, {cleaned_size / 1024 / 1024:.1f} MB")
        else:
            print("✅ 无需清理")
    
    def _cleanup_old_logs(self) -> tuple:
        """清理旧日志文件"""
        log_dir = Path("/tmp/atis_logs")
        if not log_dir.exists():
            return 0, 0
        
        now = time.time()
        max_age = 7 * 24 * 3600  # 7天
        
        cleaned_count = 0
        cleaned_size = 0
        
        for log_file in log_dir.glob("*.jsonl"):
            try:
                file_age = now - log_file.stat().st_mtime
                if file_age > max_age:
                    size = log_file.stat().st_size
                    log_file.unlink()
                    cleaned_count += 1
                    cleaned_size += size
            except Exception as e:
                print(f"⚠️  清理日志失败 {log_file}: {e}")
        
        return cleaned_count, cleaned_size
    
    def _cleanup_temp_files(self) -> tuple:
        """清理临时文件"""
        temp_patterns = [
            "/tmp/atis_*.html",
            "/tmp/atis_*.png",
            "/tmp/atis_*.json",
        ]
        
        now = time.time()
        max_age = 24 * 3600  # 1天
        
        cleaned_count = 0
        cleaned_size = 0
        
        import glob
        for pattern in temp_patterns:
            for temp_file in glob.glob(pattern):
                try:
                    file_age = now - os.path.getmtime(temp_file)
                    if file_age > max_age:
                        size = os.path.getsize(temp_file)
                        os.remove(temp_file)
                        cleaned_count += 1
                        cleaned_size += size
                except Exception as e:
                    print(f"⚠️  清理临时文件失败 {temp_file}: {e}")
        
        return cleaned_count, cleaned_size
    
    def _cleanup_old_history(self) -> int:
        """清理过期历史记录文件"""
        history_dir = Path("/tmp/atis_history")
        if not history_dir.exists():
            return 0
        
        now = time.time()
        max_age = 30 * 24 * 3600  # 30天
        
        cleaned_count = 0
        
        for history_file in history_dir.glob("*.json"):
            try:
                file_age = now - history_file.stat().st_mtime
                if file_age > max_age:
                    history_file.unlink()
                    cleaned_count += 1
            except Exception as e:
                print(f"⚠️  清理历史记录失败 {history_file}: {e}")
        
        return cleaned_count
    
    def get_disk_usage(self) -> dict:
        """获取磁盘使用情况"""
        usage = {
            'logs': self._get_dir_size("/tmp/atis_logs"),
            'history': self._get_dir_size("/tmp/atis_history"),
            'temp': self._get_temp_files_size(),
        }
        usage['total'] = sum(usage.values())
        return usage
    
    def _get_dir_size(self, path: str) -> int:
        """获取目录大小"""
        total = 0
        try:
            for entry in Path(path).rglob('*'):
                if entry.is_file():
                    total += entry.stat().st_size
        except:
            pass
        return total
    
    def _get_temp_files_size(self) -> int:
        """获取临时文件总大小"""
        total = 0
        import glob
        for pattern in ["/tmp/atis_*.html", "/tmp/atis_*.png", "/tmp/atis_*.json"]:
            for f in glob.glob(pattern):
                try:
                    total += os.path.getsize(f)
                except:
                    pass
        return total


def get_default_config() -> ATISConfig:
    """获取默认配置"""
    return ATISConfig()


def load_config(config_path: Optional[str] = None) -> ATISConfig:
    """
    加载配置
    
    优先级:
    1. 指定路径
    2. ~/.atis/config.json
    3. 默认配置
    """
    if config_path and os.path.exists(config_path):
        return ATISConfig.from_file(config_path)
    
    default_path = os.path.expanduser("~/.atis/config.json")
    if os.path.exists(default_path):
        return ATISConfig.from_file(default_path)
    
    return get_default_config()


# 导出
__all__ = [
    'ATISConfig',
    'LoggingConfig',
    'HistoryConfig',
    'StatsConfig',
    'CleanupConfig',
    'CleanupManager',
    'get_default_config',
    'load_config',
]
