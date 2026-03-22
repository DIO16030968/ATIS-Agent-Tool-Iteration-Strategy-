"""
ATIS Phase 2 测试运行器

一键运行所有测试
"""

import sys
import subprocess
from pathlib import Path


def run_integration_tests():
    """运行集成测试"""
    print("\n" + "="*70)
    print("🔧 运行集成测试")
    print("="*70)
    
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', 'tests/integration/', '-v', '--tb=short'],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent
    )
    
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    
    return result.returncode == 0


def run_performance_tests():
    """运行性能测试"""
    print("\n" + "="*70)
    print("🚀 运行性能测试")
    print("="*70)
    
    result = subprocess.run(
        [sys.executable, 'tests/performance/test_phase2_perf.py'],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent
    )
    
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    
    return True  # 性能测试失败不算整体失败


def main():
    """主函数"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║              ATIS Phase 2 测试套件                             ║
║         整合测试 + 性能测试                                    ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # 运行集成测试
    integration_passed = run_integration_tests()
    
    # 运行性能测试
    run_performance_tests()
    
    # 总结
    print("\n" + "="*70)
    print("📋 测试总结")
    print("="*70)
    
    if integration_passed:
        print("✅ 集成测试: 通过")
    else:
        print("❌ 集成测试: 失败")
    
    print("📊 性能测试: 已完成")
    
    print("="*70)
    
    return 0 if integration_passed else 1


if __name__ == '__main__':
    sys.exit(main())
