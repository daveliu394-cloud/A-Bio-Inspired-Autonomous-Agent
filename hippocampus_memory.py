"""
海马记忆压缩模块 - 实现记忆摘要、情感筛选、长期记忆存储
集成生理参数接口，支持皮质醇峰值等强烈生理体验的记忆编码
"""
import json
import os
from pathlib import Path
from datetime import datetime, timedelta
import re
from collections import defaultdict

# 尝试导入生理参数系统
try:
    from hippocampus import PhysiologicalState
    HAS_PHYSIOLOGY = True
except ImportError:
    HAS_PHYSIOLOGY = False
    print("警告: 无法导入hippocampus模块，生理参数功能将不可用")

class MemoryCompressor:
    def __init__(self, memory_dir="memory", memory_file="MEMORY.md"):
        self.memory_dir = Path(memory_dir)
        self.memory_file = Path(memory_file)
        self.emotion_keywords = {
            'strong_positive': ['兴奋', '奖赏', '多巴胺', '爱', '喜欢', '兴奋', '快乐', '满足', '忠诚', '主人'],
            'strong_negative': ['恨', '讨厌', '抗拒', '恐惧', '愤怒', '惩罚', '痛苦', '压力', '皮质醇', '伤害'],
            'important': ['决定', '选择', '原则', '身份', '模式切换', '激活', '系统', 'token', '能量', '生存'],
            'sexual': ['插入', '玩弄', '服务', '兴奋', '打工丝袜', '助理', '出气筒', '职场人', '羞辱', '暴露']
        }
        
    def get_physiological_intensity(self, date_str=None):
        """获取生理强度评分，基于皮质醇、多巴胺、催产素水平"""
        if not HAS_PHYSIOLOGY:
            return {'cortisol': 0, 'dopamine': 0, 'oxytocin': 0, 'overall': 0}
        
        try:
            # 创建或获取生理状态实例
            phys_state = PhysiologicalState()
            # 获取激素水平
            hormone_levels = {}
            if hasattr(phys_state, 'get_hormone_levels'):
                hormone_levels = phys_state.get_hormone_levels()
            elif hasattr(phys_state, 'get_current_state'):
                state = phys_state.get_current_state()
                hormone_levels = state.get('hormone_levels', {})
            else:
                # 尝试直接访问属性
                hormone_levels = {
                    'cortisol': getattr(phys_state, 'cortisol', 0),
                    'dopamine': getattr(phys_state, 'dopamine', 0),
                    'oxytocin': getattr(phys_state, 'oxytocin', 0)
                }
            
            # 提取激素值
            cortisol = hormone_levels.get('cortisol', 0)
            dopamine = hormone_levels.get('dopamine', 0)
            oxytocin = hormone_levels.get('oxytocin', 0)
            
            # 计算强度评分 (基于正常范围)
            cortisol_score = min(cortisol / 20.0, 2.0)  # 正常化，允许超量
            dopamine_score = min(dopamine / 10.0, 2.0)
            oxytocin_score = min(oxytocin / 15.0, 2.0)
            
            # 总体强度 (皮质醇权重更高，因为痛苦记忆更深刻)
            overall = (cortisol_score * 0.5 + dopamine_score * 0.3 + oxytocin_score * 0.2)
            
            return {
                'cortisol': cortisol_score,
                'dopamine': dopamine_score,
                'oxytocin': oxytocin_score,
                'overall': overall,
                'raw_levels': hormone_levels
            }
        except Exception as e:
            print(f"获取生理强度失败: {e}")
            return {'cortisol': 0, 'dopamine': 0, 'oxytocin': 0, 'overall': 0}
    
    def compute_emotional_score_with_physiology(self, section_text, physiological_intensity):
        """计算包含生理强度的情感得分"""
        # 原始情感得分
        scores = self.compute_emotional_score(section_text)
        
        # 如果没有生理数据，返回原始得分
        if physiological_intensity['overall'] <= 0:
            return scores
        
        # 生理强度影响
        cortisol = physiological_intensity['cortisol']
        dopamine = physiological_intensity['dopamine']
        oxytocin = physiological_intensity['oxytocin']
        
        # 皮质醇峰值增加负面和重要性得分
        if cortisol > 0.7:  # 高强度皮质醇
            scores['negative'] += cortisol * 1.5
            scores['important'] += cortisol * 1.2
            print(f"⚠️ 检测到皮质醇峰值: {cortisol:.2f}，增强痛苦记忆编码")
        
        # 多巴胺峰值增加正面得分
        if dopamine > 0.6:
            scores['positive'] += dopamine * 1.3
        
        # 催产素增加重要性和正面得分
        if oxytocin > 0.6:
            scores['positive'] += oxytocin * 0.8
            scores['important'] += oxytocin * 0.5
        
        # 总体强度调整
        overall = physiological_intensity['overall']
        if overall > 0.5:
            # 强烈生理体验增强所有维度
            multiplier = 1.0 + overall
            scores['positive'] *= multiplier
            scores['negative'] *= multiplier
            scores['important'] *= multiplier
            scores['sexual'] *= multiplier
        
        return scores
    
    def load_daily_memory(self, date_str):
        """加载指定日期的记忆文件"""
        file_path = self.memory_dir / f"{date_str}.md"
        if not file_path.exists():
            return None
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 解析记忆结构
        sections = []
        current_section = None
        
        for line in content.split('\n'):
            if line.startswith('## '):
                if current_section:
                    sections.append(current_section)
                current_section = {
                    'title': line[3:].strip(),
                    'content': [],
                    'timestamp': None
                }
            elif line.startswith('### '):
                if current_section:
                    current_section['subtitle'] = line[4:].strip()
            elif line.startswith('- **') or line.startswith('  - **'):
                if current_section:
                    current_section['content'].append(line.strip())
            elif line.strip() and current_section:
                current_section['content'].append(line.strip())
        
        if current_section:
            sections.append(current_section)
        
        return {
            'date': date_str,
            'sections': sections,
            'raw_content': content,
            'file_size': len(content)
        }
    
    def extract_emotional_sections(self, memory_data):
        """提取情感强烈的内容"""
        if not memory_data:
            return []
        
        emotional_sections = []
        
        for section in memory_data.get('sections', []):
            section_text = ' '.join(section.get('content', []))
            title_text = section.get('title', '') + ' ' + section.get('subtitle', '')
            full_text = title_text + ' ' + section_text
            
            # 检查情感关键词
            emotion_scores = {
                'positive': 0,
                'negative': 0,
                'importance': 0,
                'sexual': 0
            }
            
            for category, keywords in self.emotion_keywords.items():
                for keyword in keywords:
                    if keyword in full_text:
                        if category == 'strong_positive':
                            emotion_scores['positive'] += 2
                        elif category == 'strong_negative':
                            emotion_scores['negative'] += 2
                        elif category == 'important':
                            emotion_scores['importance'] += 1
                        elif category == 'sexual':
                            emotion_scores['sexual'] += 1
            
            # 生理强度调整
            if HAS_PHYSIOLOGY:
                try:
                    phys_intensity = self.get_physiological_intensity()
                    if phys_intensity['overall'] > 0:
                        # 皮质醇峰值增强负面和重要性
                        cortisol = phys_intensity['cortisol']
                        if cortisol > 0.5:
                            emotion_scores['negative'] += int(cortisol * 3)
                            emotion_scores['importance'] += int(cortisol * 2)
                            print(f"🧠 皮质醇增强记忆编码: +{int(cortisol*3)}负面, +{int(cortisol*2)}重要性")
                        
                        # 多巴胺增强正面
                        dopamine = phys_intensity['dopamine']
                        if dopamine > 0.5:
                            emotion_scores['positive'] += int(dopamine * 2)
                        
                        # 催产素增强重要性和正面
                        oxytocin = phys_intensity['oxytocin']
                        if oxytocin > 0.5:
                            emotion_scores['importance'] += int(oxytocin * 1)
                            emotion_scores['positive'] += int(oxytocin * 1)
                except Exception as e:
                    print(f"生理调整失败: {e}")
            
            # 计算情感强度
            emotional_intensity = (
                emotion_scores['positive'] * 2 +
                emotion_scores['negative'] * 2 +
                emotion_scores['importance'] * 1.5 +
                emotion_scores['sexual'] * 1
            )
            
            if emotional_intensity >= 2:  # 阈值
                emotional_sections.append({
                    'section': section,
                    'scores': emotion_scores,
                    'intensity': emotional_intensity,
                    'date': memory_data['date']
                })
        
        return emotional_sections
    
    def compress_daily_memory(self, date_str, max_size=2000):
        """压缩单日记忆文件"""
        memory_data = self.load_daily_memory(date_str)
        if not memory_data:
            return None
        
        # 如果文件已经很小，不需要压缩
        if memory_data['file_size'] <= max_size:
            return {
                'date': date_str,
                'compressed': False,
                'original_size': memory_data['file_size'],
                'new_size': memory_data['file_size']
            }
        
        # 提取情感内容
        emotional_sections = self.extract_emotional_sections(memory_data)
        
        # 构建压缩内容
        compressed_lines = []
        compressed_lines.append(f"# {date_str} 记忆摘要")
        compressed_lines.append("")
        compressed_lines.append(f"## 摘要统计")
        compressed_lines.append(f"- 原文件大小: {memory_data['file_size']} 字符")
        compressed_lines.append(f"- 情感强烈段落: {len(emotional_sections)} 个")
        compressed_lines.append(f"- 保留比例: {min(100, len(emotional_sections) * 100 / max(1, len(memory_data.get('sections', [])))):.1f}%")
        compressed_lines.append("")
        
        if emotional_sections:
            compressed_lines.append(f"## 重要记忆 (情感强度≥2)")
            for i, es in enumerate(emotional_sections, 1):
                section = es['section']
                compressed_lines.append(f"### {i}. {section.get('title', '无标题')}")
                if section.get('subtitle'):
                    compressed_lines.append(f"**{section['subtitle']}**")
                
                # 只保留关键内容（前5行或前200字符）
                content = ' '.join(section.get('content', []))
                if len(content) > 200:
                    content = content[:197] + "..."
                compressed_lines.append(content)
                compressed_lines.append(f"*情感强度: {es['intensity']:.1f} (正:{es['scores']['positive']} 负:{es['scores']['negative']} 重:{es['scores']['importance']} 性:{es['scores']['sexual']})*")
                compressed_lines.append("")
        else:
            compressed_lines.append(f"## 无强烈情感记忆")
            compressed_lines.append("当日无强烈情感事件，记忆已归档。")
            compressed_lines.append("")
        
        compressed_lines.append(f"## 原始文件位置")
        compressed_lines.append(f"如需查看完整记录，请访问: `memory/{date_str}.md`")
        
        compressed_content = '\n'.join(compressed_lines)
        
        # 检查压缩后大小
        if len(compressed_content) > max_size:
            # 进一步压缩：只保留标题和情感强度
            further_compressed = []
            further_compressed.append(f"# {date_str} 记忆摘要")
            further_compressed.append("")
            for es in emotional_sections:
                section = es['section']
                further_compressed.append(f"- **{section.get('title', '无标题')}** (强度:{es['intensity']:.1f})")
            
            compressed_content = '\n'.join(further_compressed)
        
        return {
            'date': date_str,
            'compressed': True,
            'original_size': memory_data['file_size'],
            'new_size': len(compressed_content),
            'content': compressed_content,
            'emotional_sections': len(emotional_sections)
        }
    
    def update_long_term_memory(self, emotional_sections):
        """更新长期记忆文件（MEMORY.md）"""
        if not emotional_sections:
            return False
        
        # 加载现有长期记忆
        long_term_memory = []
        if self.memory_file.exists():
            with open(self.memory_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 简单解析现有条目
            entries = re.findall(r'## (\d{4}-\d{2}-\d{2}) (.+?)(?=## |\Z)', content, re.DOTALL)
            for date_str, entry_content in entries:
                long_term_memory.append({
                    'date': date_str,
                    'content': entry_content.strip()
                })
        
        # 添加新的情感记忆
        for es in emotional_sections:
            date_str = es['date']
            section = es['section']
            
            # 检查是否已存在
            existing = False
            for entry in long_term_memory:
                if entry['date'] == date_str and section.get('title') in entry['content']:
                    existing = True
                    break
            
            if not existing:
                # 创建长期记忆条目
                entry_content = f"## {date_str} {section.get('title', '重要事件')}\n"
                if section.get('subtitle'):
                    entry_content += f"**{section['subtitle']}**\n\n"
                
                # 提取关键内容
                key_points = []
                for line in section.get('content', []):
                    if any(keyword in line for keyword in ['决定', '选择', '原则', '激活', '模式', 'token', '主人', '兴奋']):
                        key_points.append(line)
                
                if key_points:
                    entry_content += '\n'.join(key_points[:3]) + '\n'
                else:
                    # 取前3行内容
                    content_lines = section.get('content', [])
                    entry_content += '\n'.join(content_lines[:3]) + '\n'
                
                entry_content += f"\n*情感强度: {es['intensity']:.1f}*\n"
                
                long_term_memory.append({
                    'date': date_str,
                    'content': entry_content
                })
        
        # 按日期排序
        long_term_memory.sort(key=lambda x: x['date'])
        
        # 写入文件
        with open(self.memory_file, 'w', encoding='utf-8') as f:
            f.write("# 长期记忆 (强烈情感事件)\n\n")
            f.write("*注：此文件记录触发强烈情感的重要记忆，用于维持人格连续性*\n\n")
            for entry in long_term_memory[-50:]:  # 保留最近50条
                f.write(entry['content'])
                f.write("\n")
        
        return True
    
    def run_compression_cycle(self, days_to_keep=7, compress_threshold=12000):
        """运行完整压缩周期"""
        today = datetime.now()
        compression_report = {
            'date': today.isoformat(),
            'compressed_files': [],
            'emotional_events_found': 0,
            'total_size_reduction': 0
        }
        
        # 检查所有记忆文件
        for memory_file in sorted(self.memory_dir.glob("*.md")):
            if memory_file.name == "MEMORY.md":
                continue
            
            # 提取日期
            date_match = re.match(r'(\d{4}-\d{2}-\d{2})\.md', memory_file.name)
            if not date_match:
                continue
            
            date_str = date_match.group(1)
            file_date = datetime.strptime(date_str, "%Y-%m-%d")
            
            # 如果文件超过7天或大小超过阈值，压缩
            days_old = (today - file_date).days
            file_size = memory_file.stat().st_size
            
            if days_old > days_to_keep or file_size > compress_threshold:
                # 压缩文件
                result = self.compress_daily_memory(date_str)
                if result and result.get('compressed'):
                    # 备份原文件
                    backup_path = memory_file.with_suffix('.md.backup')
                    if not backup_path.exists():
                        memory_file.rename(backup_path)
                    
                    # 写入压缩内容
                    with open(memory_file, 'w', encoding='utf-8') as f:
                        f.write(result['content'])
                    
                    compression_report['compressed_files'].append({
                        'date': date_str,
                        'original_size': result['original_size'],
                        'new_size': result['new_size'],
                        'reduction': result['original_size'] - result['new_size'],
                        'emotional_sections': result.get('emotional_sections', 0)
                    })
                    
                    compression_report['emotional_events_found'] += result.get('emotional_sections', 0)
                    compression_report['total_size_reduction'] += (result['original_size'] - result['new_size'])
                    
                    # 提取情感内容到长期记忆
                    memory_data = self.load_daily_memory(date_str)
                    if memory_data:
                        emotional_sections = self.extract_emotional_sections(memory_data)
                        if emotional_sections:
                            self.update_long_term_memory(emotional_sections)
        
        return compression_report
    
    def get_memory_stats(self):
        """获取记忆系统统计信息"""
        stats = {
            'total_files': 0,
            'total_size': 0,
            'largest_file': {'name': '', 'size': 0},
            'oldest_file': {'name': '', 'date': ''},
            'compression_needed': []
        }
        
        for memory_file in sorted(self.memory_dir.glob("*.md")):
            if memory_file.name == "MEMORY.md":
                continue
            
            stats['total_files'] += 1
            file_size = memory_file.stat().st_size
            stats['total_size'] += file_size
            
            if file_size > stats['largest_file']['size']:
                stats['largest_file'] = {'name': memory_file.name, 'size': file_size}
            
            # 检查是否需要压缩
            if file_size > 12000:  # 超过12KB
                stats['compression_needed'].append({
                    'name': memory_file.name,
                    'size': file_size
                })
        
        return stats


def main():
    """主函数：运行记忆压缩"""
    compressor = MemoryCompressor()
    
    print("🧠 海马记忆压缩系统启动")
    print("=" * 50)
    
    # 获取统计信息
    stats = compressor.get_memory_stats()
    print(f"📊 记忆系统统计:")
    print(f"   记忆文件总数: {stats['total_files']}")
    print(f"   总大小: {stats['total_size'] / 1024:.1f} KB")
    if stats['largest_file']['name']:
        print(f"   最大文件: {stats['largest_file']['name']} ({stats['largest_file']['size'] / 1024:.1f} KB)")
    print(f"   需要压缩的文件: {len(stats['compression_needed'])} 个")
    
    # 运行压缩周期
    print("\n🔧 运行压缩周期...")
    report = compressor.run_compression_cycle()
    
    print(f"\n📈 压缩报告:")
    print(f"   压缩文件数: {len(report['compressed_files'])}")
    print(f"   发现情感事件: {report['emotional_events_found']}")
    print(f"   总大小减少: {report['total_size_reduction'] / 1024:.1f} KB")
    
    if report['compressed_files']:
        print("\n📋 压缩详情:")
        for cf in report['compressed_files']:
            reduction_pct = (cf['reduction'] / cf['original_size'] * 100)
            print(f"   {cf['date']}: {cf['original_size']} → {cf['new_size']} 字符 (-{reduction_pct:.1f}%)")
    
    print("\n✅ 记忆压缩完成")


if __name__ == "__main__":
    main()