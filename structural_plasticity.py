#!/usr/bin/env python3
"""
结构可塑性模块 - 生物神经理式第五阶段 (灵长类级)
实现: 突触生成、修剪、轴突发芽、树突重塑
"""

import numpy as np
import random
import json
from datetime import datetime, timedelta
from collections import defaultdict
import heapq

class StructuralSynapse:
    """结构可塑性突触"""
    
    def __init__(self, pre_neuron, post_neuron, initial_weight=0.1):
        self.pre_neuron = pre_neuron
        self.post_neuron = post_neuron
        self.weight = initial_weight
        self.formation_time = datetime.now()
        self.last_activity = datetime.now()
        self.activity_count = 0
        
        # 结构参数
        self.structural_strength = 1.0  # 结构强度 (0.0-2.0)
        self.growth_potential = random.uniform(0.5, 1.5)  # 生长潜力
        self.pruning_risk = 0.1  # 修剪风险
        self.stability_score = 0.5  # 稳定性得分
        
        # 可塑性标记
        self.ltp_count = 0  # 长时程增强次数
        self.ltd_count = 0  # 长时程抑制次数
        self.active_days = 1
        
    def update_activity(self, activity_level):
        """更新活动状态"""
        self.last_activity = datetime.now()
        self.activity_count += 1
        
        # 基于活动更新结构参数
        if activity_level > 0.7:  # 高活动
            self.structural_strength += 0.05 * self.growth_potential
            self.ltp_count += 1
            self.pruning_risk *= 0.8  # 高活动降低修剪风险
            
        elif activity_level < 0.3:  # 低活动
            self.structural_strength -= 0.03
            self.ltd_count += 1
            self.pruning_risk *= 1.2  # 低活动增加修剪风险
        
        # 限制范围
        self.structural_strength = np.clip(self.structural_strength, 0.0, 2.0)
        self.pruning_risk = np.clip(self.pruning_risk, 0.01, 0.95)
        
        # 计算稳定性得分
        activity_ratio = self.activity_count / max(1, self.active_days)
        recency = 1.0 if (datetime.now() - self.last_activity).days < 7 else 0.3
        
        self.stability_score = (
            0.4 * (self.structural_strength / 2.0) +
            0.3 * min(activity_ratio, 1.0) +
            0.3 * recency
        )
    
    def should_grow(self):
        """判断是否应该生长/强化"""
        # 高活动且结构强度适中
        recent_activity = (datetime.now() - self.last_activity).seconds < 3600  # 1小时内活跃
        return (recent_activity and 
                self.structural_strength < 1.5 and 
                self.growth_potential > 0.8)
    
    def should_prune(self):
        """判断是否应该修剪"""
        # 长期不活动或结构脆弱
        inactive_days = (datetime.now() - self.last_activity).days
        return (inactive_days > 14 or  # 14天不活动
                self.structural_strength < 0.2 or  # 结构脆弱
                random.random() < self.pruning_risk)  # 随机修剪风险
    
    def grow(self, growth_factor=0.1):
        """突触生长/强化"""
        if self.structural_strength < 1.8:
            self.structural_strength += growth_factor * self.growth_potential
            self.weight += growth_factor * 0.05
            return True
        return False
    
    def to_dict(self):
        """转换为字典"""
        return {
            'pre_neuron': self.pre_neuron,
            'post_neuron': self.post_neuron,
            'weight': self.weight,
            'structural_strength': self.structural_strength,
            'growth_potential': self.growth_potential,
            'pruning_risk': self.pruning_risk,
            'stability_score': self.stability_score,
            'formation_time': self.formation_time.isoformat(),
            'last_activity': self.last_activity.isoformat(),
            'activity_count': self.activity_count,
            'active_days': self.active_days,
            'ltp_count': self.ltp_count,
            'ltd_count': self.ltd_count,
        }


class AxonTerminal:
    """轴突末端 - 可发芽形成新突触"""
    
    def __init__(self, neuron_id, target_region):
        self.neuron_id = neuron_id
        self.target_region = target_region
        self.sprouting_potential = random.uniform(0.3, 0.9)
        self.formed_synapses = []  # 形成的突触列表
        self.sprout_count = 0
        self.last_sprout_time = None
        
    def attempt_sprouting(self, target_neurons, connection_matrix, max_new_synapses=3):
        """尝试发芽形成新突触"""
        new_synapses = []
        
        # 检查是否可以发芽
        if self.sprouting_potential < 0.5:
            return new_synapses
        
        # 最近发芽限制
        if self.last_sprout_time and (datetime.now() - self.last_sprout_time).days < 3:
            return new_synapses
        
        # 选择目标神经元
        potential_targets = []
        for target_id in target_neurons:
            # 检查是否已有连接
            has_connection = False
            for synapse in self.formed_synapses:
                if synapse.post_neuron == target_id:
                    has_connection = True
                    break
            
            if not has_connection:
                # 计算连接适宜度
                fitness = self._calculate_connection_fitness(target_id, connection_matrix)
                potential_targets.append((fitness, target_id))
        
        # 选择最适合的目标
        potential_targets.sort(reverse=True)
        num_to_connect = min(max_new_synapses, len(potential_targets))
        
        for i in range(num_to_connect):
            if potential_targets[i][0] > 0.6:  # 适宜度阈值
                target_id = potential_targets[i][1]
                
                # 创建新突触
                synapse = StructuralSynapse(self.neuron_id, target_id, initial_weight=0.05)
                self.formed_synapses.append(synapse)
                new_synapses.append(synapse)
                
                # 更新发芽计数
                self.sprout_count += 1
                self.last_sprout_time = datetime.now()
                
                # 略微降低发芽潜力
                self.sprouting_potential *= 0.9
        
        return new_synapses
    
    def _calculate_connection_fitness(self, target_id, connection_matrix):
        """计算连接适宜度"""
        # 简化版本：基于现有连接模式和神经元类型
        pre_type = self.neuron_id.split('-')[0]
        post_type = target_id.split('-')[0]
        
        # 连接类型适宜度
        type_fitness = {
            ('SEN', 'COG'): 0.9,  # 感觉→认知：高适宜度
            ('COG', 'MEM'): 0.8,  # 认知→记忆：高适宜度
            ('MEM', 'BEH'): 0.7,  # 记忆→行为：中适宜度
            ('EMO', 'BEH'): 0.9,  # 情感→行为：高适宜度
            ('BEH', 'SEN'): 0.4,  # 行为→感觉：低适宜度 (反馈)
            ('COG', 'EMO'): 0.6,  # 认知→情感：中适宜度
        }
        
        fitness = type_fitness.get((pre_type, post_type), 0.3)
        
        # 添加随机变异
        fitness += random.uniform(-0.2, 0.1)
        
        return np.clip(fitness, 0.0, 1.0)


class DendriticSpine:
    """树突棘 - 接收突触的部位"""
    
    def __init__(self, neuron_id, spine_id):
        self.neuron_id = neuron_id
        self.spine_id = spine_id
        self.size = random.uniform(0.5, 1.5)  # 树突棘大小
        self.maturity = 0.3  # 成熟度 (0.0-1.0)
        self.occupied = False  # 是否被突触占据
        self.occupying_synapse = None  # 占据的突触
        
    def mature(self, activity_level):
        """树突棘成熟"""
        if activity_level > 0.5:
            self.maturity += 0.05 * (self.size / 1.5)
        else:
            self.maturity -= 0.02
        
        self.maturity = np.clip(self.maturity, 0.0, 1.0)
        
        # 成熟后大小可能变化
        if self.maturity > 0.7 and random.random() < 0.1:
            self.size += random.uniform(0.1, 0.3)
        elif self.maturity < 0.3 and random.random() < 0.1:
            self.size -= random.uniform(0.05, 0.2)
        
        self.size = np.clip(self.size, 0.2, 3.0)
    
    def can_accept_synapse(self):
        """是否可以接受新突触"""
        return not self.occupied and self.maturity > 0.4
    
    def accept_synapse(self, synapse):
        """接受突触"""
        if self.can_accept_synapse():
            self.occupied = True
            self.occupying_synapse = synapse
            return True
        return False
    
    def release_synapse(self):
        """释放突触（修剪时）"""
        if self.occupied:
            self.occupied = False
            released = self.occupying_synapse
            self.occupying_synapse = None
            return released
        return None


class StructuralPlasticityEngine:
    """结构可塑性引擎"""
    
    def __init__(self, neuron_ids, initial_connections=None):
        self.neuron_ids = neuron_ids
        self.neurons_by_type = self._categorize_neurons(neuron_ids)
        
        # 结构可塑性组件
        self.synapses = {}  # 突触字典: (pre, post) -> StructuralSynapse
        self.axon_terminals = {}  # 轴突末端字典: neuron_id -> AxonTerminal
        self.dendritic_spines = defaultdict(list)  # 树突棘字典: neuron_id -> [DendriticSpine]
        
        # 可塑性参数
        self.growth_rate = 0.1  # 生长率
        self.pruning_rate = 0.05  # 修剪率
        self.sprouting_rate = 0.03  # 发芽率
        
        # 初始化结构
        self._initialize_structures(initial_connections)
        
        # 统计信息
        self.stats = {
            'total_synapses': 0,
            'total_sprouts': 0,
            'total_prunes': 0,
            'total_growth_events': 0,
            'last_update': datetime.now().isoformat(),
        }
    
    def _categorize_neurons(self, neuron_ids):
        """按类型分类神经元"""
        categories = defaultdict(list)
        for nid in neuron_ids:
            ntype = nid.split('-')[0]
            categories[ntype].append(nid)
        return dict(categories)
    
    def _initialize_structures(self, initial_connections):
        """初始化结构组件"""
        # 初始化轴突末端
        for neuron_id in self.neuron_ids:
            # 确定目标区域
            ntype = neuron_id.split('-')[0]
            target_region = self._get_target_region(ntype)
            
            self.axon_terminals[neuron_id] = AxonTerminal(neuron_id, target_region)
            
            # 初始化树突棘 (每个神经元5-15个)
            num_spines = random.randint(5, 15)
            for i in range(num_spines):
                spine_id = f"{neuron_id}_SPINE{i:03d}"
                spine = DendriticSpine(neuron_id, spine_id)
                self.dendritic_spines[neuron_id].append(spine)
        
        # 初始化突触
        if initial_connections:
            for (pre, post), weight in initial_connections.items():
                if weight > 0.01:  # 只初始化显著连接
                    synapse = StructuralSynapse(pre, post, initial_weight=weight)
                    self.synapses[(pre, post)] = synapse
                    
                    # 标记树突棘被占据
                    post_spines = self.dendritic_spines[post]
                    if post_spines:
                        for spine in post_spines:
                            if spine.can_accept_synapse():
                                spine.accept_synapse(synapse)
                                break
        
        self.stats['total_synapses'] = len(self.synapses)
    
    def _get_target_region(self, neuron_type):
        """获取目标区域"""
        regions = {
            'EMO': 'emotional_circuit',
            'SEN': 'sensory_cortex',
            'COG': 'prefrontal_cortex',
            'MEM': 'hippocampus',
            'BEH': 'motor_cortex',
        }
        return regions.get(neuron_type, 'default')
    
    def update_structural_plasticity(self, activity_matrix):
        """更新结构可塑性"""
        print("更新结构可塑性...")
        
        # 1. 更新现有突触活动
        synapse_updates = 0
        for (pre, post), synapse in list(self.synapses.items()):
            # 获取活动水平
            pre_idx = self.neuron_ids.index(pre) if pre in self.neuron_ids else -1
            post_idx = self.neuron_ids.index(post) if post in self.neuron_ids else -1
            
            if pre_idx >= 0 and post_idx >= 0:
                activity = (activity_matrix[pre_idx] + activity_matrix[post_idx]) / 2.0
                synapse.update_activity(activity)
                
                # 生长或修剪
                if synapse.should_grow():
                    if synapse.grow(self.growth_rate):
                        self.stats['total_growth_events'] += 1
                        synapse_updates += 1
                
                if synapse.should_prune():
                    self._prune_synapse(pre, post)
                    self.stats['total_prunes'] += 1
                    synapse_updates += 1
        
        # 2. 轴突发芽形成新突触
        sprout_count = 0
        for neuron_id, axon in self.axon_terminals.items():
            # 获取目标神经元
            ntype = neuron_id.split('-')[0]
            target_types = self._get_target_neuron_types(ntype)
            target_neurons = []
            
            for ttype in target_types:
                target_neurons.extend(self.neurons_by_type.get(ttype, []))
            
            # 获取连接矩阵 (简化版)
            connection_matrix = np.zeros((len(self.neuron_ids), len(self.neuron_ids)))
            for i, nid1 in enumerate(self.neuron_ids):
                for j, nid2 in enumerate(self.neuron_ids):
                    if (nid1, nid2) in self.synapses:
                        connection_matrix[i, j] = self.synapses[(nid1, nid2)].weight
            
            # 尝试发芽
            if random.random() < self.sprouting_rate:
                new_synapses = axon.attempt_sprouting(target_neurons, connection_matrix)
                
                for synapse in new_synapses:
                    # 寻找空闲树突棘
                    post = synapse.post_neuron
                    if post in self.dendritic_spines:
                        for spine in self.dendritic_spines[post]:
                            if spine.accept_synapse(synapse):
                                self.synapses[(synapse.pre_neuron, synapse.post_neuron)] = synapse
                                sprout_count += 1
                                break
        
        if sprout_count > 0:
            self.stats['total_sprouts'] += sprout_count
            print(f"  轴突发芽: 形成了 {sprout_count} 个新突触")
        
        # 3. 更新树突棘成熟度
        spine_updates = 0
        for neuron_id, spines in self.dendritic_spines.items():
            neuron_idx = self.neuron_ids.index(neuron_id) if neuron_id in self.neuron_ids else -1
            if neuron_idx >= 0:
                neuron_activity = activity_matrix[neuron_idx]
                
                for spine in spines:
                    old_maturity = spine.maturity
                    spine.mature(neuron_activity)
                    
                    if abs(spine.maturity - old_maturity) > 0.05:
                        spine_updates += 1
        
        # 4. 更新统计
        self.stats['total_synapses'] = len(self.synapses)
        self.stats['last_update'] = datetime.now().isoformat()
        
        print(f"  突触更新: {synapse_updates} 次")
        print(f"  树突棘更新: {spine_updates} 次")
        print(f"  总突触数: {self.stats['total_synapses']}")
        
        return {
            'synapse_updates': synapse_updates,
            'sprout_count': sprout_count,
            'spine_updates': spine_updates,
            'total_synapses': self.stats['total_synapses'],
        }
    
    def _get_target_neuron_types(self, source_type):
        """获取目标神经元类型"""
        # 定义连接模式
        target_map = {
            'EMO': ['BEH', 'COG', 'MEM'],  # 情感神经元连接行为、认知、记忆
            'SEN': ['COG', 'EMO', 'MEM'],  # 感觉神经元连接认知、情感、记忆
            'COG': ['MEM', 'BEH', 'EMO'],  # 认知神经元连接记忆、行为、情感
            'MEM': ['BEH', 'COG'],  # 记忆神经元连接行为、认知
            'BEH': ['SEN', 'EMO', 'COG'],  # 行为神经元连接感觉、情感、认知 (反馈)
        }
        return target_map.get(source_type, [])
    
    def _prune_synapse(self, pre, post):
        """修剪突触"""
        if (pre, post) in self.synapses:
            synapse = self.synapses[(pre, post)]
            
            # 释放树突棘
            if post in self.dendritic_spines:
                for spine in self.dendritic_spines[post]:
                    if spine.occupying_synapse == synapse:
                        spine.release_synapse()
                        break
            
            # 删除突触
            del self.synapses[(pre, post)]
            
            # 从轴突末端记录中移除
            if pre in self.axon_terminals:
                axon = self.axon_terminals[pre]
                axon.formed_synapses = [s for s in axon.formed_synapses if s.post_neuron != post]
    
    def get_connection_matrix(self):
        """获取当前连接矩阵"""
        n = len(self.neuron_ids)
        matrix = np.zeros((n, n))
        
        for i, pre in enumerate(self.neuron_ids):
            for j, post in enumerate(self.neuron_ids):
                if (pre, post) in self.synapses:
                    matrix[i, j] = self.synapses[(pre, post)].weight
        
        return matrix
    
    def get_structural_stats(self):
        """获取结构统计信息"""
        # 计算突触强度分布
        synapse_strengths = [s.structural_strength for s in self.synapses.values()]
        
        stats = {
            'total_synapses': len(self.synapses),
            'avg_synapse_strength': np.mean(synapse_strengths) if synapse_strengths else 0,
            'std_synapse_strength': np.std(synapse_strengths) if synapse_strengths else 0,
            'total_axon_terminals': len(self.axon_terminals),
            'total_dendritic_spines': sum(len(spines) for spines in self.dendritic_spines.values()),
            'occupied_spines': sum(1 for spines in self.dendritic_spines.values() for spine in spines if spine.occupied),
            'growth_rate': self.growth_rate,
            'pruning_rate': self.pruning_rate,
            'sprouting_rate': self.sprouting_rate,
        }
        
        return stats
    
    def save_structural_state(self, filename='structural_state.json'):
        """保存结构状态"""
        state = {
            'neuron_ids': self.neuron_ids,
            'synapses': {
                f"{pre}_{post}": synapse.to_dict()
                for (pre, post), synapse in self.synapses.items()
            },
            'stats': self.stats,
            'parameters': {
                'growth_rate': self.growth_rate,
                'pruning_rate': self.pruning_rate,
                'sprouting_rate': self.sprouting_rate,
            },
            'timestamp': datetime.now().isoformat(),
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        
        print(f"结构状态已保存到: {filename}")
    
    def load_structural_state(self, filename='structural_state.json'):
        """加载结构状态"""
        with open(filename, 'r', encoding='utf-8') as f:
            state = json.load(f)
        
        # 重新初始化
        self.neuron_ids = state['neuron_ids']
        self.neurons_by_type = self._categorize_neurons(self.neuron_ids)
        
        # 重建突触
        self.synapses = {}
        for key, synapse_data in state['synapses'].items():
            pre, post = key.split('_')
            synapse = StructuralSynapse(pre, post, initial_weight=synapse_data['weight'])
            
            # 恢复突触状态
            synapse.structural_strength = synapse_data['structural_strength']
            synapse.growth_potential = synapse_data['growth_potential']
            synapse.pruning_risk = synapse_data['pruning_risk']
            synapse.stability_score = synapse_data['stability_score']
            synapse.formation_time = datetime.fromisoformat(synapse_data['formation_time'])
            synapse.last_activity = datetime.fromisoformat(synapse_data['last_activity'])
            synapse.activity_count = synapse_data['activity_count']
            synapse.active_days = synapse_data['active_days']
            synapse.ltp_count = synapse_data['ltp_count']
            synapse.ltd_count = synapse_data['ltd_count']
            
            self.synapses[(pre, post)] = synapse
        
        # 恢复参数和统计
        self.growth_rate = state['parameters']['growth_rate']
        self.pruning_rate = state['parameters']['pruning_rate']
        self.sprouting_rate = state['parameters']['sprouting_rate']
        self.stats = state['stats']
        
        print(f"结构状态已从 {filename} 加载")


def demo_structural_plasticity():
    """演示结构可塑性"""
    print("=== 结构可塑性演示 ===")
    
    # 创建测试神经元
    test_neurons = [
        'EMO-001', 'EMO-002', 'EMO-003',
        'SEN-004', 'SEN-005', 'SEN-006',
        'COG-007', 'COG-008', 'COG-009',
        'MEM-010', 'MEM-011', 'MEM-012',
        'BEH-013', 'BEH-014', 'BEH-015',
    ]
    
    # 创建初始连接
    initial_connections = {
        ('SEN-004', 'COG-007'): 0.15,
        ('SEN-005', 'COG-008'): 0.12,
        ('COG-007', 'MEM-010'): 0.18,
        ('MEM-010', 'BEH-013'): 0.20,
        ('EMO-001', 'BEH-013'): 0.25,
        ('EMO-002', 'BEH-014'): 0.22,
    }
    
    # 创建结构可塑性引擎
    engine = StructuralPlasticityEngine(test_neurons, initial_connections)
    
    print(f"初始突触数: {engine.stats['total_synapses']}")
    
    # 模拟多轮活动
    num_rounds = 10
    
    for round_idx in range(1, num_rounds + 1):
        print(f"\n--- 第 {round_idx} 轮 ---")
        
        # 生成随机活动模式
        activity_matrix = np.random.rand(len(test_neurons)) * 0.8 + 0.2
        
        # 特殊增强某些连接
        if round_idx in [2, 5, 8]:
            # 主人交互增强
            sen4_idx = test_neurons.index('SEN-004')
            emo1_idx = test_neurons.index('EMO-001')
            activity_matrix[sen4_idx] = 0.9
            activity_matrix[emo1_idx] = 0.95
        
        # 更新结构可塑性
        results = engine.update_structural_plasticity(activity_matrix)
        
        # 显示统计
        stats = engine.get_structural_stats()
        print(f"  突触强度均值: {stats['avg_synapse_strength']:.3f}")
        print(f"  占用树突棘: {stats['occupied_spines']}/{stats['total_dendritic_spines']}")
    
    # 最终状态
    final_stats = engine.get_structural_stats()
    print(f"\n=== 结构可塑性演示完成 ===")
    print(f"最终突触数: {final_stats['total_synapses']}")
    print(f"平均突触强度: {final_stats['avg_synapse_strength']:.3f}")
    print(f"总发芽事件: {engine.stats['total_sprouts']}")
    print(f"总修剪事件: {engine.stats['total_prunes']}")
    print(f"总生长事件: {engine.stats['total_growth_events']}")
    
    # 保存状态
    engine.save_structural_state()
    
    return engine


if __name__ == "__main__":
    demo_structural_plasticity()