"""
ATIS Web监控面板

提供实时监控、统计图表、策略编辑功能
"""

from flask import Flask, jsonify, request, render_template_string
from flask_cors import CORS
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import threading
import time

from core.experience.library import ExperienceLibrary
from core.experiment.ab_testing import ABTestFramework
from core.meta.yaml_meta_policy import MetaPolicyLoader
from core.policy.versioning import PolicyVersionManager
from core.policy.loader import PolicyLoader
from core.base import ErrorType


app = Flask(__name__)
CORS(app)

# 全局组件
experience_lib = ExperienceLibrary()
ab_framework = ABTestFramework()
meta_loader = MetaPolicyLoader()
version_manager = PolicyVersionManager()
policy_loader = PolicyLoader()

# HTML模板
DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>ATIS 监控面板</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0f172a;
            color: #e2e8f0;
            line-height: 1.6;
        }
        .header {
            background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
            padding: 20px 40px;
            border-bottom: 1px solid #334155;
        }
        .header h1 {
            font-size: 28px;
            background: linear-gradient(90deg, #60a5fa, #a78bfa);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .header .subtitle {
            color: #64748b;
            margin-top: 5px;
        }
        .container {
            padding: 30px 40px;
            max-width: 1600px;
            margin: 0 auto;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .stat-card {
            background: #1e293b;
            border-radius: 12px;
            padding: 20px;
            border: 1px solid #334155;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .stat-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
        }
        .stat-card.success { border-left: 4px solid #22c55e; }
        .stat-card.warning { border-left: 4px solid #f59e0b; }
        .stat-card.error { border-left: 4px solid #ef4444; }
        .stat-card.info { border-left: 4px solid #3b82f6; }
        .stat-label {
            color: #64748b;
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .stat-value {
            font-size: 32px;
            font-weight: 700;
            margin-top: 10px;
        }
        .stat-value.success { color: #22c55e; }
        .stat-value.warning { color: #f59e0b; }
        .stat-value.error { color: #ef4444; }
        .stat-value.info { color: #3b82f6; }
        .stat-change {
            font-size: 12px;
            margin-top: 5px;
            color: #64748b;
        }
        .section {
            background: #1e293b;
            border-radius: 12px;
            padding: 25px;
            margin-bottom: 25px;
            border: 1px solid #334155;
        }
        .section-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        .section-title {
            font-size: 18px;
            font-weight: 600;
        }
        .btn {
            background: #3b82f6;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            transition: background 0.2s;
        }
        .btn:hover { background: #2563eb; }
        .btn.secondary {
            background: #334155;
        }
        .btn.secondary:hover { background: #475569; }
        .table {
            width: 100%;
            border-collapse: collapse;
        }
        .table th,
        .table td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #334155;
        }
        .table th {
            color: #64748b;
            font-weight: 500;
            text-transform: uppercase;
            font-size: 12px;
            letter-spacing: 0.5px;
        }
        .table tr:hover {
            background: #252f47;
        }
        .badge {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: 500;
        }
        .badge.success {
            background: rgba(34, 197, 94, 0.2);
            color: #22c55e;
        }
        .badge.error {
            background: rgba(239, 68, 68, 0.2);
            color: #ef4444;
        }
        .badge.warning {
            background: rgba(245, 158, 11, 0.2);
            color: #f59e0b;
        }
        .badge.info {
            background: rgba(59, 130, 246, 0.2);
            color: #3b82f6;
        }
        .chart-container {
            height: 300px;
            background: #0f172a;
            border-radius: 8px;
            padding: 20px;
            position: relative;
        }
        .refresh-btn {
            position: fixed;
            bottom: 30px;
            right: 30px;
            width: 56px;
            height: 56px;
            border-radius: 50%;
            background: #3b82f6;
            color: white;
            border: none;
            font-size: 24px;
            cursor: pointer;
            box-shadow: 0 4px 20px rgba(59, 130, 246, 0.4);
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .refresh-btn:hover {
            transform: scale(1.1);
            box-shadow: 0 6px 30px rgba(59, 130, 246, 0.5);
        }
        .refresh-btn.spinning {
            animation: spin 1s linear infinite;
        }
        @keyframes spin {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
        }
        .tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }
        .tab {
            padding: 10px 20px;
            background: #334155;
            border: none;
            border-radius: 6px;
            color: #94a3b8;
            cursor: pointer;
            transition: all 0.2s;
        }
        .tab.active {
            background: #3b82f6;
            color: white;
        }
        .tab:hover:not(.active) {
            background: #475569;
        }
        .tab-content {
            display: none;
        }
        .tab-content.active {
            display: block;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🔧 ATIS 监控面板</h1>
        <div class="subtitle">Agent Tool Iteration Strategy - 实时监控与策略管理</div>
    </div>

    <div class="container">
        <!-- 概览统计 -->
        <div class="stats-grid">
            <div class="stat-card success">
                <div class="stat-label">总执行次数</div>
                <div class="stat-value success" id="total-executions">-</div>
                <div class="stat-change">过去7天</div>
            </div>
            <div class="stat-card info">
                <div class="stat-label">成功率</div>
                <div class="stat-value info" id="success-rate">-</div>
                <div class="stat-change">平均值</div>
            </div>
            <div class="stat-card warning">
                <div class="stat-label">平均耗时</div>
                <div class="stat-value warning" id="avg-duration">-</div>
                <div class="stat-change">毫秒</div>
            </div>
            <div class="stat-card error">
                <div class="stat-label">活跃策略</div>
                <div class="stat-value error" id="active-policies">-</div>
                <div class="stat-change">已加载</div>
            </div>
        </div>

        <!-- 标签页 -->
        <div class="tabs">
            <button class="tab active" onclick="showTab('executions')">执行历史</button>
            <button class="tab" onclick="showTab('policies')">策略管理</button>
            <button class="tab" onclick="showTab('abtests')">A/B测试</button>
            <button class="tab" onclick="showTab('versions')">版本控制</button>
            <button class="tab" onclick="showTab('meta')">元策略</button>
        </div>

        <!-- 执行历史 -->
        <div id="executions" class="tab-content active">
            <div class="section">
                <div class="section-header">
                    <h3 class="section-title">最近执行记录</h3>
                    <button class="btn" onclick="loadExecutions()">刷新</button>
                </div>
                <table class="table">
                    <thead>
                        <tr>
                            <th>时间</th>
                            <th>策略</th>
                            <th>执行器</th>
                            <th>状态</th>
                            <th>耗时</th>
                            <th>错误类型</th>
                        </tr>
                    </thead>
                    <tbody id="executions-table">
                        <!-- 动态加载 -->
                    </tbody>
                </table>
            </div>
        </div>

        <!-- 策略管理 -->
        <div id="policies" class="tab-content">
            <div class="section">
                <div class="section-header">
                    <h3 class="section-title">已加载策略</h3>
                    <button class="btn" onclick="reloadPolicies()">重新加载</button>
                </div>
                <table class="table">
                    <thead>
                        <tr>
                            <th>策略ID</th>
                            <th>名称</th>
                            <th>版本</th>
                            <th>网站</th>
                            <th>状态</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody id="policies-table">
                        <!-- 动态加载 -->
                    </tbody>
                </table>
            </div>
        </div>

        <!-- A/B测试 -->
        <div id="abtests" class="tab-content">
            <div class="section">
                <div class="section-header">
                    <h3 class="section-title">A/B测试列表</h3>
                    <button class="btn" onclick="createTest()">新建测试</button>
                </div>
                <table class="table">
                    <thead>
                        <tr>
                            <th>测试ID</th>
                            <th>名称</th>
                            <th>状态</th>
                            <th>样本A/B</th>
                            <th>成功率A/B</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody id="abtests-table">
                        <!-- 动态加载 -->
                    </tbody>
                </table>
            </div>
        </div>

        <!-- 版本控制 -->
        <div id="versions" class="tab-content">
            <div class="section">
                <div class="section-header">
                    <h3 class="section-title">策略版本历史</h3>
                </div>
                <table class="table">
                    <thead>
                        <tr>
                            <th>版本ID</th>
                            <th>策略</th>
                            <th>时间</th>
                            <th>作者</th>
                            <th>说明</th>
                            <th>标签</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody id="versions-table">
                        <!-- 动态加载 -->
                    </tbody>
                </table>
            </div>
        </div>

        <!-- 元策略 -->
        <div id="meta" class="tab-content">
            <div class="section">
                <div class="section-header">
                    <h3 class="section-title">元策略规则</h3>
                    <button class="btn" onclick="reloadMeta()">重新加载</button>
                </div>
                <table class="table">
                    <thead>
                        <tr>
                            <th>错误类型</th>
                            <th>规则名称</th>
                            <th>优先级</th>
                            <th>最大应用</th>
                            <th>状态</th>
                        </tr>
                    </thead>
                    <tbody id="meta-table">
                        <!-- 动态加载 -->
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <button class="refresh-btn" id="refresh-btn" onclick="refreshAll()">↻</button>

    <script>
        // 显示标签页
        function showTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById(tabName).classList.add('active');
            
            // 加载对应数据
            if (tabName === 'executions') loadExecutions();
            if (tabName === 'policies') loadPolicies();
            if (tabName === 'abtests') loadABTests();
            if (tabName === 'versions') loadVersions();
            if (tabName === 'meta') loadMeta();
        }

        // 刷新所有数据
        async function refreshAll() {
            const btn = document.getElementById('refresh-btn');
            btn.classList.add('spinning');
            
            await loadStats();
            
            // 刷新当前标签页
            const activeTab = document.querySelector('.tab-content.active').id;
            if (activeTab === 'executions') await loadExecutions();
            if (activeTab === 'policies') await loadPolicies();
            if (activeTab === 'abtests') await loadABTests();
            if (activeTab === 'versions') await loadVersions();
            if (activeTab === 'meta') await loadMeta();
            
            setTimeout(() => btn.classList.remove('spinning'), 500);
        }

        // 加载统计数据
        async function loadStats() {
            try {
                const response = await fetch('/api/stats');
                const data = await response.json();
                
                document.getElementById('total-executions').textContent = data.total_executions || 0;
                document.getElementById('success-rate').textContent = (data.success_rate * 100).toFixed(1) + '%';
                document.getElementById('avg-duration').textContent = Math.round(data.avg_duration_ms || 0);
                document.getElementById('active-policies').textContent = data.active_policies || 0;
            } catch (e) {
                console.error('加载统计失败:', e);
            }
        }

        // 加载执行历史
        async function loadExecutions() {
            try {
                const response = await fetch('/api/executions?limit=20');
                const data = await response.json();
                
                const tbody = document.getElementById('executions-table');
                tbody.innerHTML = data.executions.map(e => `
                    <tr>
                        <td>${new Date(e.timestamp).toLocaleString()}</td>
                        <td>${e.policy_id}</td>
                        <td>${e.executor_name}</td>
                        <td><span class="badge ${e.success ? 'success' : 'error'}">${e.success ? '成功' : '失败'}</span></td>
                        <td>${e.duration_ms}ms</td>
                        <td>${e.error_type || '-'}</td>
                    </tr>
                `).join('');
            } catch (e) {
                console.error('加载执行历史失败:', e);
            }
        }

        // 加载策略
        async function loadPolicies() {
            try {
                const response = await fetch('/api/policies');
                const data = await response.json();
                
                const tbody = document.getElementById('policies-table');
                tbody.innerHTML = data.policies.map(p => `
                    <tr>
                        <td>${p.id}</td>
                        <td>${p.name}</td>
                        <td>${p.version}</td>
                        <td>${p.target_site}</td>
                        <td><span class="badge success">已加载</span></td>
                        <td><button class="btn secondary" onclick="viewPolicy('${p.id}')">查看</button></td>
                    </tr>
                `).join('');
            } catch (e) {
                console.error('加载策略失败:', e);
            }
        }

        // 加载A/B测试
        async function loadABTests() {
            try {
                const response = await fetch('/api/abtests');
                const data = await response.json();
                
                const tbody = document.getElementById('abtests-table');
                tbody.innerHTML = data.tests.map(t => `
                    <tr>
                        <td>${t.id.substring(0, 8)}</td>
                        <td>${t.name}</td>
                        <td><span class="badge ${t.status === 'running' ? 'info' : 'warning'}">${t.status}</span></td>
                        <td>${t.samples_a} / ${t.samples_b}</td>
                        <td>${(t.success_rate_a * 100).toFixed(1)}% / ${(t.success_rate_b * 100).toFixed(1)}%</td>
                        <td><button class="btn secondary" onclick="viewTest('${t.id}')">详情</button></td>
                    </tr>
                `).join('');
            } catch (e) {
                console.error('加载A/B测试失败:', e);
            }
        }

        // 加载版本历史
        async function loadVersions() {
            try {
                const response = await fetch('/api/versions');
                const data = await response.json();
                
                const tbody = document.getElementById('versions-table');
                tbody.innerHTML = data.versions.map(v => `
                    <tr>
                        <td>${v.version_id}</td>
                        <td>${v.policy_id}</td>
                        <td>${new Date(v.timestamp).toLocaleString()}</td>
                        <td>${v.author}</td>
                        <td>${v.message}</td>
                        <td>${v.tags.map(t => `<span class="badge info">${t}</span>`).join(' ')}</td>
                        <td><button class="btn secondary" onclick="rollback('${v.policy_id}', '${v.version_id}')">回滚</button></td>
                    </tr>
                `).join('');
            } catch (e) {
                console.error('加载版本历史失败:', e);
            }
        }

        // 加载元策略
        async function loadMeta() {
            try {
                const response = await fetch('/api/meta-rules');
                const data = await response.json();
                
                const tbody = document.getElementById('meta-table');
                tbody.innerHTML = data.rules.map(r => `
                    <tr>
                        <td>${r.error_type}</td>
                        <td>${r.name}</td>
                        <td>${r.priority}</td>
                        <td>${r.max_applications}</td>
                        <td><span class="badge ${r.enabled ? 'success' : 'error'}">${r.enabled ? '启用' : '禁用'}</span></td>
                    </tr>
                `).join('');
            } catch (e) {
                console.error('加载元策略失败:', e);
            }
        }        // 查看策略详情
        async function viewPolicy(policyId) {
            try {
                const response = await fetch(`/api/policy/${policyId}`);
                const data = await response.json();
                
                if (data.error) {
                    alert('获取策略详情失败: ' + data.error);
                    return;
                }
                
                // 格式化显示策略详情
                const details = JSON.stringify(data.policy, null, 2);
                const modal = document.createElement('div');
                modal.style.cssText = `
                    position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                    background: rgba(0,0,0,0.8); z-index: 1000; display: flex;
                    align-items: center; justify-content: center;
                `;
                modal.innerHTML = `
                    <div style="background: #1e293b; padding: 20px; border-radius: 8px; max-width: 80%; max-height: 80%; overflow: auto;">
                        <h3 style="margin-top: 0; color: #60a5fa;">策略详情: ${data.policy.id}</h3>
                        <pre style="background: #0f172a; padding: 15px; border-radius: 4px; overflow: auto; color: #e2e8f0;">${details}</pre>
                        <button class="btn" onclick="this.parentElement.parentElement.remove()" style="margin-top: 10px;">关闭</button>
                    </div>
                `;
                document.body.appendChild(modal);
                modal.onclick = (e) => {
                    if (e.target === modal) modal.remove();
                };
            } catch (e) {
                console.error('查看策略详情失败:', e);
                alert('查看策略详情失败');
            }
        }



        // 页面加载时初始化
        document.addEventListener('DOMContentLoaded', () => {
            loadStats();
            loadExecutions();
        });
    </script>
</body>
</html>
"""


@app.route('/')
def dashboard():
    """监控面板首页"""
    return render_template_string(DASHBOARD_HTML)


@app.route('/api/stats')
def get_stats():
    """获取统计数据"""
    try:
        # 从经验库获取统计
        all_experiences = experience_lib.get_experiences(limit=1000)
        
        total = len(all_experiences)
        success_count = sum(1 for e in all_experiences if e.success)
        success_rate = success_count / total if total > 0 else 0
        
        avg_duration = sum(e.duration_ms for e in all_experiences) / total if total > 0 else 0
        
        # 获取策略数量
        policies = list(policy_loader.cache.keys()) if hasattr(policy_loader, 'cache') else []
        
        return jsonify({
            "total_executions": total,
            "success_rate": success_rate,
            "avg_duration_ms": avg_duration,
            "active_policies": len(policies),
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/executions')
def get_executions():
    """获取执行历史"""
    try:
        limit = request.args.get('limit', 20, type=int)
        experiences = experience_lib.get_experiences(limit=limit)
        
        return jsonify({
            "executions": [
                {
                    "id": e.id,
                    "timestamp": e.timestamp,
                    "url": e.url,
                    "policy_id": e.policy_id,
                    "executor_name": e.executor_name,
                    "success": e.success,
                    "duration_ms": e.duration_ms,
                    "error_type": e.error_type,
                    "error_message": e.error_message
                }
                for e in experiences
            ]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/policies')
def get_policies():
    """获取策略列表"""
    try:
        policies_dir = Path("~/.openclaw/atis-project/policies").expanduser()
        policies = []
        
        if policies_dir.exists():
            for yaml_file in policies_dir.glob("*.yaml"):
                try:
                    import yaml
                    with open(yaml_file, 'r', encoding='utf-8') as f:
                        data = yaml.safe_load(f)
                    
                    policies.append({
                        "id": data.get('id', yaml_file.stem),
                        "name": data.get('name', 'Unknown'),
                        "version": data.get('version', '1.0.0'),
                        "target_site": data.get('target_site', 'unknown')
                    })
                except:
                    pass
        
        return jsonify({"policies": policies})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/abtests')
def get_ab_tests():
    """获取A/B测试列表"""
    try:
        # 从AB测试框架获取测试
        tests = ab_framework.get_all_tests()
        
        return jsonify({
            "tests": [
                {
                    "id": t.id,
                    "name": t.name,
                    "status": t.status,
                    "samples_a": t.results_a.total_count,
                    "samples_b": t.results_b.total_count,
                    "success_rate_a": t.results_a.success_rate,
                    "success_rate_b": t.results_b.success_rate,
                    "created_at": t.created_at,
                    "started_at": t.started_at
                }
                for t in tests
            ]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/versions')
def get_versions():
    """获取版本历史"""
    try:
        # 获取所有策略的版本
        all_versions = []
        
        # 从版本管理器获取
        policies_dir = Path("~/.openclaw/atis-project/policies").expanduser()
        if policies_dir.exists():
            for yaml_file in policies_dir.glob("*.yaml"):
                try:
                    import yaml
                    with open(yaml_file, 'r', encoding='utf-8') as f:
                        data = yaml.safe_load(f)
                    
                    policy_id = data.get('id', yaml_file.stem)
                    versions = version_manager.get_versions(policy_id, limit=5)
                    all_versions.extend([v.to_dict() for v in versions])
                except:
                    pass
        
        # 按时间排序
        all_versions.sort(key=lambda x: x['timestamp'], reverse=True)
        
        return jsonify({"versions": all_versions[:20]})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/meta-rules')
def get_meta_rules():
    """获取元策略规则"""
    try:
        rules = meta_loader.get_all_rules()
        
        return jsonify({
            "rules": [
                {
                    "error_type": r.error_type,
                    "name": r.name,
                    "description": r.description,
                    "priority": r.priority,
                    "max_applications": r.max_applications,
                    "enabled": r.enabled,
                    "adjustment_count": len(r.adjustments)
                }
                for r in rules
            ]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/reload-policies', methods=['POST'])
def reload_policies():
    """重新加载策略"""
    try:
        policy_loader.load_all_policies()
        return jsonify({"status": "success", "message": "策略已重新加载"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/reload-meta', methods=['POST'])
def reload_meta():
    """重新加载元策略"""
    try:
        meta_loader.check_hot_reload()
        return jsonify({"status": "success", "message": "元策略已重新加载"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def run_dashboard(host='0.0.0.0', port=8080, debug=False):
    """运行监控面板"""
    print(f"🚀 ATIS 监控面板启动")
    print(f"   访问地址: http://{host}:{port}")
    print(f"   按 Ctrl+C 停止")
    app.run(host=host, port=port, debug=debug)




@app.route('/api/policy/<policy_id>')
def get_policy_detail(policy_id):
    """获取策略详情"""
    try:
        import yaml
        policies_dir = Path("~/.openclaw/atis-project/policies").expanduser()
        
        # 查找对应的策略文件
        for yaml_file in policies_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                
                if data.get('id') == policy_id or yaml_file.stem == policy_id:
                    return jsonify({"policy": data})
            except:
                continue
        
        return jsonify({"error": "策略未找到"}), 404
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    run_dashboard()
# 追加到dashboard.py的API端点

@app.route('/api/policy/<policy_id>')
def get_policy_detail(policy_id):
    """获取策略详情"""
    try:
        import yaml
        policies_dir = Path("~/.openclaw/atis-project/policies").expanduser()
        
        # 查找对应的策略文件
        for yaml_file in policies_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                
                if data.get('id') == policy_id or yaml_file.stem == policy_id:
                    return jsonify({"policy": data})
            except:
                continue
        
        return jsonify({"error": "策略未找到"}), 404
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500
