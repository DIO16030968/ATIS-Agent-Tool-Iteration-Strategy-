"""
ATIS策略加载器

支持YAML加载、热加载、缓存
"""

import os
import time
import yaml
from typing import Dict, List, Optional, Any
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import threading

from schemas.policy import PolicySchema


class PolicyLoader:
    """
    策略加载器
    
    功能：
    - 从YAML文件加载策略
    - 策略缓存
    - 热加载（文件变化自动重载）
    """
    
    def __init__(self, policies_dir: str = "policies"):
        self.policies_dir = Path(policies_dir)
        self._cache: Dict[str, Dict] = {}  # 策略缓存
        self._mtime_cache: Dict[str, float] = {}  # 文件修改时间缓存
        self._observer: Optional[Observer] = None
        self._lock = threading.RLock()
        
        # 确保目录存在
        self.policies_dir.mkdir(exist_ok=True)
    
    def load(self, policy_id: str, use_cache: bool = True) -> Optional[Dict]:
        """
        加载策略
        
        Args:
            policy_id: 策略ID（文件名，不含扩展名）
            use_cache: 是否使用缓存
            
        Returns:
            策略字典，如果不存在返回None
        """
        with self._lock:
            # 检查缓存
            if use_cache and policy_id in self._cache:
                # 检查文件是否修改
                file_path = self._get_policy_path(policy_id)
                if file_path and self._is_file_changed(file_path):
                    # 文件已修改，重新加载
                    return self._load_from_file(policy_id)
                
                return self._cache[policy_id]
            
            # 从文件加载
            return self._load_from_file(policy_id)
    
    def load_all(self) -> Dict[str, Dict]:
        """
        加载所有策略
        
        Returns:
            策略ID到策略字典的映射
        """
        policies = {}
        
        # 扫描目录中的所有yaml文件
        for yaml_file in self.policies_dir.glob("*.yaml"):
            policy_id = yaml_file.stem
            try:
                policy = self.load(policy_id)
                if policy:
                    policies[policy_id] = policy
            except Exception as e:
                print(f"Failed to load policy {policy_id}: {e}")
        
        return policies
    
    def reload(self, policy_id: str) -> Optional[Dict]:
        """强制重新加载策略"""
        with self._lock:
            # 清除缓存
            if policy_id in self._cache:
                del self._cache[policy_id]
            if policy_id in self._mtime_cache:
                del self._mtime_cache[policy_id]
            
            # 重新加载
            return self._load_from_file(policy_id)
    
    def reload_all(self) -> Dict[str, Dict]:
        """强制重新加载所有策略"""
        with self._lock:
            self._cache.clear()
            self._mtime_cache.clear()
        
        return self.load_all()
    
    def save(self, policy_id: str, policy: Dict) -> bool:
        """
        保存策略到文件
        
        Args:
            policy_id: 策略ID
            policy: 策略字典
            
        Returns:
            是否保存成功
        """
        try:
            file_path = self.policies_dir / f"{policy_id}.yaml"
            
            with open(file_path, "w", encoding="utf-8") as f:
                yaml.dump(policy, f, default_flow_style=False, allow_unicode=True)
            
            # 更新缓存
            with self._lock:
                self._cache[policy_id] = policy
                self._mtime_cache[str(file_path)] = file_path.stat().st_mtime
            
            return True
            
        except Exception as e:
            print(f"Failed to save policy {policy_id}: {e}")
            return False
    
    def delete(self, policy_id: str) -> bool:
        """删除策略"""
        try:
            file_path = self._get_policy_path(policy_id)
            if file_path and file_path.exists():
                file_path.unlink()
            
            # 清除缓存
            with self._lock:
                if policy_id in self._cache:
                    del self._cache[policy_id]
                if policy_id in self._mtime_cache:
                    del self._mtime_cache[policy_id]
            
            return True
            
        except Exception as e:
            print(f"Failed to delete policy {policy_id}: {e}")
            return False
    
    def list_policies(self) -> List[str]:
        """列出所有策略ID"""
        policies = []
        for yaml_file in self.policies_dir.glob("*.yaml"):
            policies.append(yaml_file.stem)
        return sorted(policies)
    
    def start_hot_reload(self):
        """启动热加载（文件变化自动重载）"""
        if self._observer:
            return  # 已经在运行
        
        class PolicyFileHandler(FileSystemEventHandler):
            def __init__(self, loader: PolicyLoader):
                self.loader = loader
            
            def on_modified(self, event):
                if event.is_directory:
                    return
                if event.src_path.endswith(".yaml"):
                    policy_id = Path(event.src_path).stem
                    print(f"Policy file modified: {policy_id}, reloading...")
                    self.loader.reload(policy_id)
            
            def on_created(self, event):
                if event.is_directory:
                    return
                if event.src_path.endswith(".yaml"):
                    policy_id = Path(event.src_path).stem
                    print(f"New policy file: {policy_id}, loading...")
                    self.loader.load(policy_id, use_cache=False)
        
        self._observer = Observer()
        handler = PolicyFileHandler(self)
        self._observer.schedule(handler, str(self.policies_dir), recursive=False)
        self._observer.start()
        
        print(f"Hot reload started, watching {self.policies_dir}")
    
    def stop_hot_reload(self):
        """停止热加载"""
        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None
            print("Hot reload stopped")
    
    def _get_policy_path(self, policy_id: str) -> Optional[Path]:
        """获取策略文件路径"""
        yaml_path = self.policies_dir / f"{policy_id}.yaml"
        yml_path = self.policies_dir / f"{policy_id}.yml"
        
        if yaml_path.exists():
            return yaml_path
        elif yml_path.exists():
            return yml_path
        
        return None
    
    def _load_from_file(self, policy_id: str) -> Optional[Dict]:
        """从文件加载策略"""
        file_path = self._get_policy_path(policy_id)
        if not file_path:
            return None
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                policy = yaml.safe_load(f)
            
            # 更新缓存
            with self._lock:
                self._cache[policy_id] = policy
                self._mtime_cache[str(file_path)] = file_path.stat().st_mtime
            
            return policy
            
        except Exception as e:
            print(f"Failed to load policy file {file_path}: {e}")
            return None
    
    def _is_file_changed(self, file_path: Path) -> bool:
        """检查文件是否修改"""
        try:
            current_mtime = file_path.stat().st_mtime
            cached_mtime = self._mtime_cache.get(str(file_path), 0)
            return current_mtime > cached_mtime
        except:
            return True
    
    def __del__(self):
        """析构时停止热加载"""
        self.stop_hot_reload()


# 便捷函数
def load_policy(policy_id: str, policies_dir: str = "policies") -> Optional[Dict]:
    """便捷函数：加载策略"""
    loader = PolicyLoader(policies_dir)
    return loader.load(policy_id)


def load_all_policies(policies_dir: str = "policies") -> Dict[str, Dict]:
    """便捷函数：加载所有策略"""
    loader = PolicyLoader(policies_dir)
    return loader.load_all()


# 导出
__all__ = [
    "PolicyLoader",
    "load_policy",
    "load_all_policies",
]
