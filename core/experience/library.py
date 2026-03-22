"""
ATIS经验库

存储和管理采集执行的历史记录
为策略优化和机器学习提供数据基础
"""

import json
import sqlite3
import hashlib
from datetime import datetime
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class ExecutionExperience:
    """执行经验记录"""
    id: str
    timestamp: str
    url: str
    policy_id: str
    executor_name: str
    success: bool
    error_type: Optional[str]
    error_message: Optional[str]
    duration_ms: float
    data_extracted: Dict[str, Any]
    strategy_adjustments: List[Dict]
    retry_count: int
    metadata: Dict[str, Any]
    
    @classmethod
    def from_execution_result(
        cls,
        url: str,
        policy_id: str,
        executor_name: str,
        success: bool,
        duration_ms: float,
        error_type: Optional[str] = None,
        error_message: Optional[str] = None,
        data_extracted: Optional[Dict] = None,
        adjustments: Optional[List[Dict]] = None,
        retry_count: int = 0,
        metadata: Optional[Dict] = None
    ) -> "ExecutionExperience":
        """从执行结果创建经验记录"""
        # 生成唯一ID
        content = f"{url}:{policy_id}:{datetime.now().isoformat()}"
        exp_id = hashlib.md5(content.encode()).hexdigest()[:16]
        
        return cls(
            id=exp_id,
            timestamp=datetime.now().isoformat(),
            url=url,
            policy_id=policy_id,
            executor_name=executor_name,
            success=success,
            error_type=error_type,
            error_message=error_message[:500] if error_message else None,
            duration_ms=duration_ms,
            data_extracted=data_extracted or {},
            strategy_adjustments=adjustments or [],
            retry_count=retry_count,
            metadata=metadata or {}
        )
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return asdict(self)


class ExperienceLibrary:
    """
    经验库
    
    使用SQLite存储执行经验，支持查询和分析
    """
    
    def __init__(self, db_path: str = "/tmp/atis_experience.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS experiences (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    url TEXT NOT NULL,
                    policy_id TEXT NOT NULL,
                    executor_name TEXT NOT NULL,
                    success INTEGER NOT NULL,
                    error_type TEXT,
                    error_message TEXT,
                    duration_ms REAL NOT NULL,
                    data_extracted TEXT,
                    strategy_adjustments TEXT,
                    retry_count INTEGER DEFAULT 0,
                    metadata TEXT
                )
            """)
            
            # 创建索引
            conn.execute("CREATE INDEX IF NOT EXISTS idx_policy ON experiences(policy_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_success ON experiences(success)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_error ON experiences(error_type)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON experiences(timestamp)")
            
            conn.commit()
    
    def add_experience(self, exp: ExecutionExperience) -> bool:
        """添加经验记录"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO experiences VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                """, (
                    exp.id,
                    exp.timestamp,
                    exp.url,
                    exp.policy_id,
                    exp.executor_name,
                    1 if exp.success else 0,
                    exp.error_type,
                    exp.error_message,
                    exp.duration_ms,
                    json.dumps(exp.data_extracted, ensure_ascii=False),
                    json.dumps(exp.strategy_adjustments, ensure_ascii=False),
                    exp.retry_count,
                    json.dumps(exp.metadata, ensure_ascii=False)
                ))
                conn.commit()
                return True
        except Exception as e:
            print(f"⚠️  添加经验记录失败: {e}")
            return False
    
    def get_experiences(
        self,
        policy_id: Optional[str] = None,
        success: Optional[bool] = None,
        error_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[ExecutionExperience]:
        """查询经验记录"""
        query = "SELECT * FROM experiences WHERE 1=1"
        params = []
        
        if policy_id:
            query += " AND policy_id = ?"
            params.append(policy_id)
        
        if success is not None:
            query += " AND success = ?"
            params.append(1 if success else 0)
        
        if error_type:
            query += " AND error_type = ?"
            params.append(error_type)
        
        query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(query, params).fetchall()
        
        experiences = []
        for row in rows:
            experiences.append(ExecutionExperience(
                id=row['id'],
                timestamp=row['timestamp'],
                url=row['url'],
                policy_id=row['policy_id'],
                executor_name=row['executor_name'],
                success=bool(row['success']),
                error_type=row['error_type'],
                error_message=row['error_message'],
                duration_ms=row['duration_ms'],
                data_extracted=json.loads(row['data_extracted'] or '{}'),
                strategy_adjustments=json.loads(row['strategy_adjustments'] or '[]'),
                retry_count=row['retry_count'],
                metadata=json.loads(row['metadata'] or '{}')
            ))
        
        return experiences
    
    def get_statistics(self, policy_id: Optional[str] = None) -> Dict[str, Any]:
        """获取统计数据"""
        with sqlite3.connect(self.db_path) as conn:
            # 基础统计
            query = """
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as success_count,
                    AVG(duration_ms) as avg_duration,
                    AVG(retry_count) as avg_retries
                FROM experiences
            """
            params = []
            
            if policy_id:
                query += " WHERE policy_id = ?"
                params.append(policy_id)
            
            row = conn.execute(query, params).fetchone()
            
            total = row[0] or 0
            success_count = row[1] or 0
            
            stats = {
                'total': total,
                'success_count': success_count,
                'failure_count': total - success_count,
                'success_rate': success_count / total if total > 0 else 0,
                'avg_duration_ms': row[2] or 0,
                'avg_retries': row[3] or 0
            }
            
            # 错误类型分布
            error_query = """
                SELECT error_type, COUNT(*) as count
                FROM experiences
                WHERE success = 0
            """
            if policy_id:
                error_query += " AND policy_id = ?"
            error_query += " GROUP BY error_type"
            
            error_rows = conn.execute(error_query, params).fetchall()
            stats['error_distribution'] = {
                row[0]: row[1] for row in error_rows if row[0]
            }
            
            return stats
    
    def get_similar_experiences(
        self,
        url: str,
        policy_id: str,
        limit: int = 5
    ) -> List[ExecutionExperience]:
        """获取相似的经验记录（用于策略推荐）"""
        # 简化实现：基于相同policy_id和最近时间
        return self.get_experiences(
            policy_id=policy_id,
            limit=limit
        )
    
    def cleanup_old_records(self, days: int = 90) -> int:
        """清理旧记录"""
        cutoff = datetime.now().timestamp() - days * 24 * 3600
        cutoff_iso = datetime.fromtimestamp(cutoff).isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM experiences WHERE timestamp < ?",
                (cutoff_iso,)
            )
            conn.commit()
            return cursor.rowcount
    
    def export_to_json(self, filepath: str):
        """导出到JSON文件"""
        experiences = self.get_experiences(limit=10000)
        data = [exp.to_dict() for exp in experiences]
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def get_disk_usage(self) -> Dict[str, int]:
        """获取磁盘使用统计"""
        db_size = Path(self.db_path).stat().st_size if Path(self.db_path).exists() else 0
        
        with sqlite3.connect(self.db_path) as conn:
            count = conn.execute("SELECT COUNT(*) FROM experiences").fetchone()[0]
        
        return {
            'db_size_bytes': db_size,
            'db_size_mb': round(db_size / 1024 / 1024, 2),
            'record_count': count
        }


# 便捷函数
def create_experience_from_result(
    url: str,
    policy_id: str,
    executor_name: str,
    result: Any,  # ExecutionResult
    adjustments: Optional[List[Dict]] = None
) -> ExecutionExperience:
    """从执行结果创建经验记录"""
    return ExecutionExperience.from_execution_result(
        url=url,
        policy_id=policy_id,
        executor_name=executor_name,
        success=result.success,
        duration_ms=result.duration_ms,
        error_type=result.error_type.value if result.error_type else None,
        error_message=result.error_message,
        data_extracted=result.data if result.success else {},
        adjustments=adjustments,
        retry_count=result.retries
    )


# 导出
__all__ = [
    'ExecutionExperience',
    'ExperienceLibrary',
    'create_experience_from_result',
]
