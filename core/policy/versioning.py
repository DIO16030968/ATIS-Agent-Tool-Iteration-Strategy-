"""
ATIS策略版本管理系统

支持策略的版本控制、历史记录、回滚
"""

import json
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path
import shutil


@dataclass
class PolicyVersion:
    """策略版本"""
    version_id: str           # 版本ID (hash)
    policy_id: str            # 策略ID
    timestamp: str            # 创建时间
    author: str               # 作者
    message: str              # 版本说明
    policy_data: Dict         # 策略数据
    parent_version: Optional[str] = None  # 父版本
    tags: List[str] = None    # 标签
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'version_id': self.version_id,
            'policy_id': self.policy_id,
            'timestamp': self.timestamp,
            'author': self.author,
            'message': self.message,
            'policy_data': self.policy_data,
            'parent_version': self.parent_version,
            'tags': self.tags
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "PolicyVersion":
        """从字典创建"""
        return cls(
            version_id=data['version_id'],
            policy_id=data['policy_id'],
            timestamp=data['timestamp'],
            author=data['author'],
            message=data['message'],
            policy_data=data['policy_data'],
            parent_version=data.get('parent_version'),
            tags=data.get('tags', [])
        )


class PolicyVersionManager:
    """
    策略版本管理器
    
    管理策略的版本历史、回滚、对比
    """
    
    def __init__(self, versions_dir: str = ".atis_versions"):
        self.versions_dir = Path(versions_dir)
        self.versions_dir.mkdir(parents=True, exist_ok=True)
        
        # 版本索引文件
        self.index_file = self.versions_dir / "version_index.json"
        self._index: Dict[str, List[str]] = {}  # policy_id -> [version_ids]
        self._load_index()
    
    def _load_index(self):
        """加载版本索引"""
        if self.index_file.exists():
            with open(self.index_file, 'r', encoding='utf-8') as f:
                self._index = json.load(f)
        else:
            self._index = {}
    
    def _save_index(self):
        """保存版本索引"""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self._index, f, ensure_ascii=False, indent=2)
    
    def _compute_version_id(self, policy_data: Dict) -> str:
        """计算策略的版本ID"""
        content = json.dumps(policy_data, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def _get_version_path(self, version_id: str) -> Path:
        """获取版本文件路径"""
        # 按前2个字符分目录，避免单目录文件过多
        subdir = version_id[:2]
        version_dir = self.versions_dir / subdir
        version_dir.mkdir(exist_ok=True)
        return version_dir / f"{version_id}.json"
    
    def commit(
        self,
        policy_data: Dict,
        message: str,
        author: str = "system",
        tags: Optional[List[str]] = None
    ) -> PolicyVersion:
        """
        提交新版本
        
        Args:
            policy_data: 策略数据
            message: 版本说明
            author: 作者
            tags: 标签
            
        Returns:
            PolicyVersion: 创建的版本
        """
        policy_id = policy_data.get('id', 'unknown')
        version_id = self._compute_version_id(policy_data)
        
        # 检查是否已存在相同版本
        if policy_id in self._index and version_id in self._index[policy_id]:
            print(f"⚠️  版本已存在: {version_id[:8]}")
            return self.get_version(version_id)
        
        # 查找父版本
        parent_version = None
        if policy_id in self._index and self._index[policy_id]:
            parent_version = self._index[policy_id][-1]
        
        # 创建版本对象
        version = PolicyVersion(
            version_id=version_id,
            policy_id=policy_id,
            timestamp=datetime.now().isoformat(),
            author=author,
            message=message,
            policy_data=policy_data,
            parent_version=parent_version,
            tags=tags or []
        )
        
        # 保存版本文件
        version_path = self._get_version_path(version_id)
        with open(version_path, 'w', encoding='utf-8') as f:
            json.dump(version.to_dict(), f, ensure_ascii=False, indent=2)
        
        # 更新索引
        if policy_id not in self._index:
            self._index[policy_id] = []
        self._index[policy_id].append(version_id)
        self._save_index()
        
        print(f"✅ 创建版本: {version_id[:8]} - {message}")
        return version
    
    def get_version(self, version_id: str) -> Optional[PolicyVersion]:
        """获取指定版本"""
        version_path = self._get_version_path(version_id)
        
        if not version_path.exists():
            return None
        
        with open(version_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return PolicyVersion.from_dict(data)
    
    def get_versions(self, policy_id: str, limit: int = 10) -> List[PolicyVersion]:
        """获取策略的所有版本"""
        if policy_id not in self._index:
            return []
        
        versions = []
        for version_id in reversed(self._index[policy_id][-limit:]):
            version = self.get_version(version_id)
            if version:
                versions.append(version)
        
        return versions
    
    def get_latest_version(self, policy_id: str) -> Optional[PolicyVersion]:
        """获取最新版本"""
        if policy_id not in self._index or not self._index[policy_id]:
            return None
        
        latest_id = self._index[policy_id][-1]
        return self.get_version(latest_id)
    
    def rollback(self, policy_id: str, version_id: str) -> Optional[Dict]:
        """
        回滚到指定版本
        
        Args:
            policy_id: 策略ID
            version_id: 目标版本ID
            
        Returns:
            策略数据，如果版本不存在则返回None
        """
        version = self.get_version(version_id)
        if not version:
            print(f"❌ 版本不存在: {version_id[:8]}")
            return None
        
        # 创建新的回滚版本
        rollback_version = self.commit(
            policy_data=version.policy_data,
            message=f"回滚到版本 {version_id[:8]}: {version.message}",
            author="rollback",
            tags=["rollback", f"from_{version_id[:8]}"]
        )
        
        print(f"🔄 已回滚到版本: {version_id[:8]}")
        return rollback_version.policy_data
    
    def compare_versions(
        self,
        version_id_a: str,
        version_id_b: str
    ) -> Dict[str, Any]:
        """
        对比两个版本
        
        Returns:
            差异信息
        """
        version_a = self.get_version(version_id_a)
        version_b = self.get_version(version_id_b)
        
        if not version_a or not version_b:
            return {"error": "版本不存在"}
        
        # 简单对比（实际可使用深度对比）
        data_a = version_a.policy_data
        data_b = version_b.policy_data
        
        differences = []
        
        # 对比顶层键
        keys_a = set(data_a.keys())
        keys_b = set(data_b.keys())
        
        added = keys_b - keys_a
        removed = keys_a - keys_b
        common = keys_a & keys_b
        
        if added:
            differences.append(f"新增字段: {added}")
        if removed:
            differences.append(f"删除字段: {removed}")
        
        for key in common:
            if data_a[key] != data_b[key]:
                differences.append(f"修改: {key}")
        
        return {
            "version_a": version_id_a[:8],
            "version_b": version_id_b[:8],
            "differences": differences,
            "timestamp_a": version_a.timestamp,
            "timestamp_b": version_b.timestamp,
            "message_a": version_a.message,
            "message_b": version_b.message
        }
    
    def tag_version(
        self,
        version_id: str,
        tag: str
    ) -> bool:
        """为版本添加标签"""
        version = self.get_version(version_id)
        if not version:
            return False
        
        if tag not in version.tags:
            version.tags.append(tag)
            
            # 保存更新
            version_path = self._get_version_path(version_id)
            with open(version_path, 'w', encoding='utf-8') as f:
                json.dump(version.to_dict(), f, ensure_ascii=False, indent=2)
        
        return True
    
    def get_tagged_version(
        self,
        policy_id: str,
        tag: str
    ) -> Optional[PolicyVersion]:
        """获取带有指定标签的版本"""
        versions = self.get_versions(policy_id, limit=100)
        
        for version in versions:
            if tag in version.tags:
                return version
        
        return None
    
    def get_history(self, policy_id: str) -> List[Dict]:
        """获取策略历史（简化版）"""
        versions = self.get_versions(policy_id, limit=50)
        
        history = []
        for v in versions:
            history.append({
                'version_id': v.version_id[:8],
                'timestamp': v.timestamp,
                'author': v.author,
                'message': v.message,
                'tags': v.tags,
                'parent': v.parent_version[:8] if v.parent_version else None
            })
        
        return history
    
    def cleanup_old_versions(
        self,
        policy_id: str,
        keep_count: int = 20
    ) -> int:
        """清理旧版本"""
        if policy_id not in self._index:
            return 0
        
        all_versions = self._index[policy_id]
        if len(all_versions) <= keep_count:
            return 0
        
        to_remove = all_versions[:-keep_count]
        removed = 0
        
        for version_id in to_remove:
            version_path = self._get_version_path(version_id)
            if version_path.exists():
                version_path.unlink()
                removed += 1
        
        self._index[policy_id] = all_versions[-keep_count:]
        self._save_index()
        
        print(f"🧹 清理 {policy_id} 的旧版本: {removed}个")
        return removed
    
    def get_stats(self) -> Dict[str, Any]:
        """获取版本库统计"""
        total_policies = len(self._index)
        total_versions = sum(len(v) for v in self._index.values())
        
        # 计算磁盘使用
        total_size = 0
        for json_file in self.versions_dir.rglob("*.json"):
            total_size += json_file.stat().st_size
        
        return {
            "total_policies": total_policies,
            "total_versions": total_versions,
            "avg_versions_per_policy": total_versions / total_policies if total_policies > 0 else 0,
            "disk_size_bytes": total_size,
            "disk_size_mb": round(total_size / 1024 / 1024, 2),
            "versions_dir": str(self.versions_dir)
        }


# 便捷函数
def quick_commit(
    policy_data: Dict,
    message: str,
    author: str = "user"
) -> PolicyVersion:
    """快速提交版本"""
    manager = PolicyVersionManager()
    return manager.commit(policy_data, message, author)


# 导出
__all__ = [
    'PolicyVersionManager',
    'PolicyVersion',
    'quick_commit',
]
