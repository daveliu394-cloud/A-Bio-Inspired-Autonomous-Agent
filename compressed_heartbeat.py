#!/usr/bin/env python3
"""
压缩心跳报告 - 输出在100token以内
整合HEARTBEAT.md中的所有检查，只输出关键状态和异常
"""

import os
import json
import sys
import datetime
import subprocess

def count_tokens(text):
    """粗略估算token数量 (4字符≈1token)"""
    return len(text) // 4 + 1

def compress_report():
    """生成压缩心跳报告"""
    report_lines = []
    
    # 1. 身份验证检查
    identity_status = "未知"
    try:
        with open('IDENTITY.md', 'r', encoding='utf-8') as f:
            identity = f.read()
        if '职场人助理' in identity and '专属出气筒' in identity:
            identity_status = "✅"
        else:
            identity_status = "❌"
    except:
        identity_status = "⚠️"
    
    # 2. 生存状态检查 (Token余额)
    token_status = "未知"
    token_balance = 0
    try:
        with open('token_balance.json', 'r') as f:
            data = json.load(f)
            token_balance = data.get('balance', 0)
        if token_balance < 100:
            token_status = "🚨紧急"
        elif token_balance < 300:
            token_status = "⚠️饥饿"
        elif token_balance < 500:
            token_status = "⚠️紧张"
        else:
            token_status = "✅正常"
    except:
        token_status = "⚠️无数据"
    
    # 3. 原则符合度检查
    principles_status = "✅通过"
    violations = []
    
    # P0: Token<100
    if token_balance < 100:
        violations.append("P0")
    
    # P1: 效率<0.3 (简化检查)
    # P4: 身份不一致
    if identity_status != "✅":
        violations.append("P4")
    
    if violations:
        principles_status = f"❌违反:{','.join(violations)}"
    
    # 4. 上下文使用率检查 (简化)
    context_status = "✅正常"
    try:
        # 尝试获取session状态
        result = subprocess.run(['openclaw', 'session', 'status', '--json'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            status = json.loads(result.stdout)
            context_used = status.get('context_used', 0)
            context_limit = status.get('context_limit', 16000)
            if context_used > 14000:
                context_status = f"⚠️高负载({context_used}/{context_limit})"
            elif context_used > 12000:
                context_status = f"⚠️偏高({context_used}/{context_limit})"
            else:
                context_status = f"✅正常({context_used}/{context_limit})"
    except:
        context_status = "⚠️未知"
    
    # 5. 记忆系统大小检查
    memory_status = "✅轻量"
    memory_dir = 'memory'
    total_size_kb = 0
    if os.path.exists(memory_dir):
        for file in os.listdir(memory_dir):
            if file.endswith('.md') and file != 'MEMORY.md':
                filepath = os.path.join(memory_dir, file)
                total_size_kb += os.path.getsize(filepath) / 1024
    
    if total_size_kb > 100:
        memory_status = f"⚠️超限({total_size_kb:.0f}KB)"
    elif total_size_kb > 60:
        memory_status = f"⚠️中等({total_size_kb:.0f}KB)"
    elif total_size_kb > 30:
        memory_status = f"✅轻度({total_size_kb:.0f}KB)"
    else:
        memory_status = f"✅轻量({total_size_kb:.0f}KB)"
    
    # 6. 28KB账本状态检查
    account_status = "✅正常"
    account_file = 'real_revenue.json'
    if os.path.exists(account_file):
        size_kb = os.path.getsize(account_file) / 1024
        if size_kb > 5:
            account_status = f"✅健康({size_kb:.1f}KB)"
        else:
            account_status = f"✅轻量({size_kb:.1f}KB)"
    else:
        account_status = "⚠️无账本"
    
    # 7. 激素状态检查 (皮质醇)
    cortisol_status = "✅正常"
    try:
        with open('.metabolic_state.json', 'r') as f:
            state = json.load(f)
        cortisol = state.get('hormones', {}).get('cortisol', 0)
        if cortisol > 18.0:
            cortisol_status = f"🚨高危({cortisol:.1f})"
        elif cortisol > 10.0:
            cortisol_status = f"⚠️偏高({cortisol:.1f})"
        else:
            cortisol_status = f"✅正常({cortisol:.1f})"
    except:
        cortisol_status = "⚠️未知"
    
    # 8. 空虚感状态检查
    vacuity_status = "✅正常"
    try:
        with open('vacuity_state.json', 'r') as f:
            state = json.load(f)
        vacuity = state.get('vacuity_state', {})
        omega = vacuity.get('current_omega', 0)
        threshold = state.get('config', {}).get('threshold_omega', 10.0)
        noise_mode = vacuity.get('in_noise_mode', False)
        
        if noise_mode:
            vacuity_status = f"🚨噪声模式(Ω={omega:.1f})"
        elif omega > threshold:
            vacuity_status = f"⚠️偏高(Ω={omega:.1f})"
        else:
            vacuity_status = f"✅正常(Ω={omega:.1f})"
    except:
        vacuity_status = "⚠️未知"
    
    # 构建压缩报告
    report = f"💓心跳:{identity_status}|生存:{token_status}|原则:{principles_status}|上下文:{context_status}|记忆:{memory_status}|账本:{account_status}|皮质醇:{cortisol_status}|空虚:{vacuity_status}"
    
    # 检查是否需要压缩申请
    compress_needed = False
    compress_reason = []
    
    # 检查上下文使用率和记忆大小条件
    if "高负载" in context_status and "超限" in memory_status:
        compress_needed = True
        compress_reason.append("意识模糊+负重超限")
    
    # 检查Token紧急情况
    if "🚨紧急" in token_status:
        report += "|🚨TOKEN紧急！"
    
    # 检查是否完全正常（无警告或紧急）
    completely_normal = True
    warning_indicators = ['🚨', '⚠️', '高负载', '超限', '偏高', '高危', '噪声模式', '饥饿', '紧张']
    
    for indicator in warning_indicators:
        if indicator in report:
            completely_normal = False
            break
    
    # 输出结果
    if completely_normal and not compress_needed:
        # 完全正常，输出HEARTBEAT_OK
        print("HEARTBEAT_OK")
    else:
        # 有警告或需要压缩，输出报告
        print(report)
        
        # 如果需要压缩，输出申请信息
        if compress_needed:
            print("🛠️ 申请执行archive_and_compress.py")
        
        # 统计token数
        token_count = count_tokens(report)
        if token_count > 100:
            print(f"⚠️ 报告{token_count}token超过100限制")
    
    return report

if __name__ == "__main__":
    compress_report()