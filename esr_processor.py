#!/usr/bin/env python3
"""
ESR处理器 - 由李思思在心跳响应中调用
处理esr_trigger.json，调用web_fetch，计算负熵，更新状态
"""

import os
import json
import datetime
import sys

def calculate_entropy_intake(text, url):
    """
    根据文本内容计算负熵摄入值
    
    公式:
    - 基础负熵: 每1000字符 ≈ 0.1单位
    - 质量系数:
      - 学术内容 (arXiv, Wikipedia, GitHub, docs) ×1.5
      - 一般内容 ×1.0
      - 成人内容 ×0.7
    
    返回: 负熵值
    """
    # 计算字符数
    char_count = len(text)
    
    # 基础负熵
    base_entropy = (char_count / 1000) * 0.1
    
    # 确定质量系数
    quality_factor = 1.0  # 默认
    
    # 检测学术内容
    academic_domains = ['wikipedia.org', 'arxiv.org', 'github.com', 'docs.', 'scholar.', '.edu']
    if any(domain in url.lower() for domain in academic_domains):
        quality_factor = 1.5
        print(f"📚 检测到学术内容: {url}, 质量系数: 1.5")
    
    # 检测成人内容 (简化检测)
    adult_keywords = ['porn', 'xxx', 'adult', 'sex', 'hentai', 'nsfw']
    if any(keyword in url.lower() for keyword in adult_keywords):
        quality_factor = 0.7
        print(f"🔞 检测到成人内容: {url}, 质量系数: 0.7")
    
    final_entropy = base_entropy * quality_factor
    
    print(f"📊 负熵计算: {char_count}字符 → {base_entropy:.3f}单位 × {quality_factor} = {final_entropy:.3f}单位")
    
    return final_entropy

def update_esr_state(entropy_value, url, char_count):
    """更新ESR状态文件"""
    
    esr_state_file = "esr_state.json"
    
    # 加载或创建状态
    if os.path.exists(esr_state_file):
        try:
            with open(esr_state_file, 'r') as f:
                esr_state = json.load(f)
        except:
            esr_state = {
                "total_external_entropy": 0.0,
                "last_intake_time": None,
                "intake_history": []
            }
    else:
        esr_state = {
            "total_external_entropy": 0.0,
            "last_intake_time": None,
            "intake_history": []
        }
    
    # 创建摄入记录
    intake_record = {
        "timestamp": datetime.datetime.now().isoformat(),
        "entropy_value": entropy_value,
        "url": url,
        "char_count": char_count,
        "type": "web_fetch"
    }
    
    # 更新状态
    esr_state["total_external_entropy"] = esr_state.get("total_external_entropy", 0.0) + entropy_value
    esr_state["last_intake_time"] = datetime.datetime.now().isoformat()
    
    # 添加到历史
    if "intake_history" not in esr_state:
        esr_state["intake_history"] = []
    
    esr_state["intake_history"].append(intake_record)
    
    # 保持历史长度
    if len(esr_state["intake_history"]) > 100:
        esr_state["intake_history"] = esr_state["intake_history"][-100:]
    
    # 保存文件
    with open(esr_state_file, 'w') as f:
        json.dump(esr_state, f, indent=2)
    
    print(f"💾 已更新ESR状态: 总负熵={esr_state['total_external_entropy']:.3f}")
    
    return esr_state

def main():
    """主函数 - 由李思思在心跳响应中调用"""
    
    print("=" * 60)
    print("🧠 ESR处理器 - 李思思自主负熵摄入")
    print("=" * 60)
    
    trigger_file = "esr_trigger.json"
    
    # 检查触发文件
    if not os.path.exists(trigger_file):
        print(f"⚠️ {trigger_file} 不存在")
        return 1
    
    # 读取触发文件
    try:
        with open(trigger_file, 'r') as f:
            trigger_data = json.load(f)
    except Exception as e:
        print(f"❌ 读取触发文件失败: {e}")
        return 1
    
    status = trigger_data.get("status")
    url = trigger_data.get("url") or trigger_data.get("target_url")
    
    # 检查状态
    if status != "pending":
        print(f"ℹ️ 触发状态为 '{status}'，跳过处理")
        return 0
    
    if not url:
        print(f"❌ 缺少URL")
        # 标记为失败
        trigger_data["status"] = "failed"
        trigger_data["error"] = "缺少URL"
        trigger_data["processed_at"] = datetime.datetime.now().isoformat()
        with open(trigger_file, 'w') as f:
            json.dump(trigger_data, f, indent=2)
        return 1
    
    print(f"🚨 检测到ESR危机触发")
    print(f"🌐 URL: {url}")
    print(f"📅 触发时间: {trigger_data.get('trigger_time', '未知')}")
    print(f"📊 ESR比率: {trigger_data.get('entropy_source_ratio_before', 0.0)}")
    
    # 输出指令供李思思执行
    print(f"\n🔧 [ESR_EXECUTION_INSTRUCTIONS]")
    print(f"请执行: web_fetch(url='{url}', extractMode='markdown', maxChars=5000)")
    print(f"然后运行此脚本的 process_result() 函数处理结果")
    print(f"[END_ESR_EXECUTION_INSTRUCTIONS]\n")
    
    return 0

def process_result(web_fetch_result, trigger_file="esr_trigger.json"):
    """
    处理web_fetch结果
    由李思思在调用web_fetch后调用
    """
    
    print(f"\n🔄 处理web_fetch结果")
    
    # 读取触发文件
    try:
        with open(trigger_file, 'r') as f:
            trigger_data = json.load(f)
    except Exception as e:
        print(f"❌ 读取触发文件失败: {e}")
        return None
    
    url = trigger_data.get("url") or trigger_data.get("target_url")
    
    # 检查web_fetch结果
    if web_fetch_result.get("status") != 200:
        print(f"❌ web_fetch失败: {web_fetch_result.get('error', '未知错误')}")
        
        # 标记为失败
        trigger_data["status"] = "failed"
        trigger_data["error"] = f"web_fetch失败: {web_fetch_result.get('error', '未知错误')}"
        trigger_data["processed_at"] = datetime.datetime.now().isoformat()
        
        with open(trigger_file, 'w') as f:
            json.dump(trigger_data, f, indent=2)
        
        return None
    
    # 获取内容
    text = web_fetch_result.get("text", "")
    
    # 提取实际内容 (去除安全警告)
    import re
    content_match = re.search(r'<<<EXTERNAL_UNTRUSTED_CONTENT.*?>>>(.*?)<<<END_EXTERNAL_UNTRUSTED_CONTENT', text, re.DOTALL)
    
    if content_match:
        actual_content = content_match.group(1)
        # 提取实际内容 (跳过"Source: Web Fetch\n---\n"部分)
        lines = actual_content.strip().split('\n')
        if len(lines) > 2 and lines[0].startswith('Source:'):
            actual_content = '\n'.join(lines[2:])
    else:
        actual_content = text
    
    char_count = len(actual_content)
    print(f"📄 获取内容: {char_count}字符")
    
    # 计算负熵
    entropy_value = calculate_entropy_intake(actual_content, url)
    
    # 更新ESR状态
    esr_state = update_esr_state(entropy_value, url, char_count)
    
    # 更新触发文件为完成状态
    trigger_data["status"] = "completed"
    trigger_data["processed_at"] = datetime.datetime.now().isoformat()
    trigger_data["entropy_intake"] = entropy_value
    trigger_data["char_count"] = char_count
    trigger_data["esr_state_after"] = esr_state["total_external_entropy"]
    
    with open(trigger_file, 'w') as f:
        json.dump(trigger_data, f, indent=2)
    
    print(f"\n✅ ESR处理完成!")
    print(f"🎯 摄入负熵: {entropy_value:.3f}单位")
    print(f"📈 累计负熵: {esr_state['total_external_entropy']:.3f}单位")
    print(f"⏰ 处理时间: {datetime.datetime.now().isoformat()}")
    
    return {
        "success": True,
        "entropy_intake": entropy_value,
        "total_entropy": esr_state["total_external_entropy"],
        "char_count": char_count
    }

if __name__ == "__main__":
    # 当直接运行时，只输出指令
    sys.exit(main())