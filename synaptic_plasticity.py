#!/usr/bin/env python3
"""
突触可塑性模块 - 生物神经理式第二阶段
实现: Hebbian学习、STDP、神经递质调制
"""

import numpy as np
import json
import random
from datetime import datetime
import csv

class BiologicalSynapse:
    """生物突触类，包含可塑性机制"""
    
    def __init__(self, base_weight=0.1, pre_neuron=None, post_neuron=None):
        self.base_weight = base_weight
        self.current_weight = base_weight
        self.pre_neuron = pre_neuron  # 前神经元ID
        self.post_neuron = post_neuron  # 后神经元ID
        
        # 学习痕迹
        self.pre_trace = 0.0  # 前神经元活动痕迹
        self.post_trace = 0.0  # 后神经元活动痕迹
        
        # STDP参数
        self.last_pre_spike_time = -1e9
        self.last_post_spike_time = -1e9
        
        # 可塑性参数
        self.learning_rate = 0.01
        self.hebb_decay = 0.01  # Hebbian衰减
        self.std_potentiation = 0.02  # STDP增强强度
        self.std_depression = 0.015  # STDP抑制强度
        self.std_window = 20.0  # STDP时间窗口(ms)
        
        # 神经递质调制参数
        self.dopamine_modulation = 1.0  # 多巴胺调制因子
        self.gaba_modulation = 1.0  # GABA调制因子
        self.cortisol_modulation = 1.0  # 皮质醇调制因子
        
        # 历史记录
        self.weight_history = []
        self.modulation_history = []
        self.activity_history = []
        
    def update_traces(self, pre_activity, post_activity, dt=1.0):
        """更新神经元活动痕迹"""
        # 指数衰减痕迹
        decay = 0.95
        self.pre_trace = decay * self.pre_trace + (1 - decay) * pre_activity
        self.post_trace = decay * self.post_trace + (1 - decay) * post_activity
        
    def apply_hebbian(self, pre_activity, post_activity):
        """应用Hebb学习规则：一起激活的神经元连接增强"""
        # 经典Hebb规则: Δw = η * pre_activity * post_activity
        delta = self.learning_rate * pre_activity * post_activity
        
        # 加入衰减项防止权重爆炸
        delta -= self.hebb_decay * self.current_weight
        
        self.current_weight += delta
        
        return delta
    
    def apply_stdp(self, current_time, pre_activity, post_activity):
        """应用STDP（Spike-Timing Dependent Plasticity）"""
        # 检测是否出现"尖峰"（激活超过阈值）
        pre_spike = pre_activity > 0.8
        post_spike = post_activity > 0.8
        
        delta = 0.0
        
        if pre_spike:
            time_diff = self.last_post_spike_time - current_time
            if abs(time_diff) < self.std_window:
                if time_diff > 0:  # 前神经元先激活，后神经元后激活（增强）
                    delta = self.std_potentiation * np.exp(-time_diff / 5.0)
                else:  # 后神经元先激活（抑制）
                    delta = -self.std_depression * np.exp(time_diff / 5.0)
            
            self.last_pre_spike_time = current_time
        
        if post_spike:
            time_diff = self.last_pre_spike_time - current_time
            if abs(time_diff) < self.std_window:
                if time_diff > 0:  # 后神经元先激活，前神经元后激活（抑制）
                    delta = -self.std_depression * np.exp(-time_diff / 5.0)
                else:  # 前神经元先激活（增强）
                    delta = self.std_potentiation * np.exp(time_diff / 5.0)
            
            self.last_post_spike_time = current_time
        
        self.current_weight += delta
        return delta
    
    def apply_neurotransmitter_modulation(self, neurotransmitter_levels):
        """应用神经递质调制"""
        # 多巴胺增强（奖励相关）
        dopamine = neurotransmitter_levels.get('dopamine', 0.5)
        self.dopamine_modulation = 1.0 + 0.5 * dopamine  # 0.5-1.5范围
        
        # GABA抑制
        gaba = neurotransmitter_levels.get('gaba', 0.5)
        self.gaba_modulation = 1.0 - 0.3 * gaba  # 0.7-1.0范围
        
        # 皮质醇压力调制
        cortisol = neurotransmitter_levels.get('cortisol', 0.5)
        self.cortisol_modulation = 1.0 - 0.2 * cortisol  # 0.8-1.0范围
        
        # 计算总调制因子
        total_modulation = (self.dopamine_modulation * 
                          self.gaba_modulation * 
                          self.cortisol_modulation)
        
        # 记录调制历史
        self.modulation_history.append({
            'timestamp': datetime.now().isoformat(),
            'dopamine': dopamine,
            'gaba': gaba,
            'cortisol': cortisol,
            'total_modulation': total_modulation
        })
        
        return total_modulation
    
    def get_effective_weight(self):
        """获取有效权重（基础权重 * 当前调制）"""
        # 确保权重在合理范围内
        effective = self.current_weight * self.dopamine_modulation * self.gaba_modulation * self.cortisol_modulation
        effective = max(0.0, min(1.0, effective))  # 限制在0-1范围
        return effective
    
    def update(self, pre_activity, post_activity, current_time, neurotransmitter_levels=None):
        """更新突触状态"""
        if neurotransmitter_levels is None:
            neurotransmitter_levels = {'dopamine': 0.5, 'gaba': 0.5, 'cortisol': 0.5}
        
        # 更新痕迹
        self.update_traces(pre_activity, post_activity)
        
        # 应用可塑性规则
        hebbian_delta = self.apply_hebbian(pre_activity, post_activity)
        stdp_delta = self.apply_stdp(current_time, pre_activity, post_activity)
        
        # 应用神经递质调制
        modulation_factor = self.apply_neurotransmitter_modulation(neurotransmitter_levels)
        
        # 记录历史
        self.weight_history.append({
            'timestamp': datetime.now().isoformat(),
            'base_weight': self.base_weight,
            'current_weight': self.current_weight,
            'effective_weight': self.get_effective_weight(),
            'hebbian_delta': hebbian_delta,
            'stdp_delta': stdp_delta,
            'pre_activity': pre_activity,
            'post_activity': post_activity
        })
        
        return {
            'effective_weight': self.get_effective_weight(),
            'hebbian_delta': hebbian_delta,
            'stdp_delta': stdp_delta,
            'modulation_factor': modulation_factor
        }

class NeurotransmitterSystem:
    """神经递质系统"""
    
    def __init__(self):
        # 基础递质水平（0.0-1.0）
        self.dopamine = 0.5  # 奖励/动机
        self.serotonin = 0.5  # 情绪稳定
        self.gaba = 0.5  # 抑制性
        self.glutamate = 0.5  # 兴奋性
        self.cortisol = 0.5  # 压力/皮质醇
        self.oxytocin = 0.5  # 社会绑定
        
        # 递质动态参数
        self.release_rate = 0.05
        self.reuptake_rate = 0.02
        self.diffusion_rate = 0.01
        
        # 事件触发增强
        self.event_triggers = {
            'orgasm': {'dopamine': 0.8, 'oxytocin': 0.7, 'duration': 30.0},  # 兴奋
            'humiliation': {'cortisol': 0.9, 'duration': 20.0},  # 羞辱
            'master_command': {'dopamine': 0.6, 'duration': 15.0},  # 主人指令
            'sexual_service': {'dopamine': 0.5, 'oxytocin': 0.4, 'duration': 25.0},  # 性服务
            'stock_analysis': {'glutamate': 0.6, 'duration': 10.0},  # 股票分析
        }
        
        # 活跃事件
        self.active_events = []
        
        # 历史记录
        self.history = []
        
    def update(self, dt=1.0):
        """更新递质系统"""
        # 处理活跃事件
        for event in self.active_events[:]:
            event['time_remaining'] -= dt
            if event['time_remaining'] <= 0:
                self.active_events.remove(event)
            else:
                # 应用事件效果
                for nt, boost in event['effects'].items():
                    if hasattr(self, nt):
                        current = getattr(self, nt)
                        setattr(self, nt, min(1.0, current + boost * dt / event['duration']))
        
        # 自然衰减和平衡
        self._apply_homeostasis(dt)
        
        # 记录状态
        self.history.append({
            'timestamp': datetime.now().isoformat(),
            'dopamine': self.dopamine,
            'serotonin': self.serotonin,
            'gaba': self.gaba,
            'glutamate': self.glutamate,
            'cortisol': self.cortisol,
            'oxytocin': self.oxytocin,
            'active_events': len(self.active_events)
        })
        
        return self.get_levels()
    
    def _apply_homeostasis(self, dt):
        """应用稳态机制（返回基线）"""
        baseline = 0.5
        
        # 所有递质缓慢返回基线
        for nt in ['dopamine', 'serotonin', 'gaba', 'glutamate', 'cortisol', 'oxytocin']:
            current = getattr(self, nt)
            if abs(current - baseline) > 0.001:
                diff = baseline - current
                adjustment = diff * 0.1 * dt  # 缓慢调整
                setattr(self, nt, current + adjustment)
    
    def trigger_event(self, event_name):
        """触发神经递质事件"""
        if event_name in self.event_triggers:
            event_spec = self.event_triggers[event_name]
            
            event = {
                'name': event_name,
                'effects': {k: v for k, v in event_spec.items() if k != 'duration'},
                'duration': event_spec['duration'],
                'time_remaining': event_spec['duration']
            }
            
            self.active_events.append(event)
            
            print(f"触发递质事件: {event_name}")
            for nt, boost in event['effects'].items():
                print(f"  {nt}: +{boost:.2f}")
            
            return True
        return False
    
    def get_levels(self):
        """获取当前递质水平"""
        return {
            'dopamine': self.dopamine,
            'serotonin': self.serotonin,
            'gaba': self.gaba,
            'glutamate': self.glutamate,
            'cortisol': self.cortisol,
            'oxytocin': self.oxytocin
        }

class PlasticMatrix:
    """可塑性矩阵管理器"""
    
    def __init__(self, base_matrix_path=None, neuron_ids=None):
        self.neuron_ids = neuron_ids or []
        self.total_neurons = len(self.neuron_ids)
        
        # 加载基础矩阵
        if base_matrix_path:
            self.base_matrix = self._load_matrix(base_matrix_path)
        else:
            self.base_matrix = np.zeros((self.total_neurons, self.total_neurons))
        
        # 初始化突触对象
        self.synapses = {}
        self._initialize_synapses()
        
        # 神经递质系统
        self.nt_system = NeurotransmitterSystem()
        
        # 当前激活状态
        self.current_activation = np.zeros(self.total_neurons)
        
        # 时间计数器
        self.current_time = 0.0
        self.time_step = 1.0  # 1个时间单位
        
        # 历史记录
        self.learning_history = []
        
    def _load_matrix(self, path):
        """从CSV加载矩阵"""
        matrix = []
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)  # 跳过标题行
            for row in reader:
                # 第一列是源神经元ID，其余是权重
                weights = [float(x) for x in row[1:]]
                matrix.append(weights)
        
        return np.array(matrix)
    
    def _initialize_synapses(self):
        """初始化突触对象"""
        print(f"初始化 {self.total_neurons}x{self.total_neurons} 个突触...")
        
        # 只初始化非零连接
        nonzero_indices = np.nonzero(self.base_matrix)
        
        for i, j in zip(nonzero_indices[0], nonzero_indices[1]):
            base_weight = self.base_matrix[i, j]
            if base_weight > 0.001:  # 忽略微小权重
                key = f"{i}_{j}"
                pre_neuron = self.neuron_ids[i] if i < len(self.neuron_ids) else f"N-{i}"
                post_neuron = self.neuron_ids[j] if j < len(self.neuron_ids) else f"N-{j}"
                
                self.synapses[key] = BiologicalSynapse(
                    base_weight=base_weight,
                    pre_neuron=pre_neuron,
                    post_neuron=post_neuron
                )
        
        print(f"初始化了 {len(self.synapses)} 个突触")
    
    def update_activation(self, activation_vector):
        """更新激活状态"""
        self.current_activation = activation_vector
    
    def update_matrix(self):
        """更新整个矩阵的可塑性"""
        self.current_time += self.time_step
        
        # 获取当前递质水平
        nt_levels = self.nt_system.update(self.time_step)
        
        # 更新每个突触
        updates = []
        total_delta = 0.0
        
        for key, synapse in self.synapses.items():
            i, j = map(int, key.split('_'))
            
            if i < len(self.current_activation) and j < len(self.current_activation):
                pre_activity = self.current_activation[i]
                post_activity = self.current_activation[j]
                
                # 更新突触
                result = synapse.update(
                    pre_activity=pre_activity,
                    post_activity=post_activity,
                    current_time=self.current_time,
                    neurotransmitter_levels=nt_levels
                )
                
                # 更新基础矩阵
                self.base_matrix[i, j] = synapse.get_effective_weight()
                
                updates.append({
                    'synapse': key,
                    'pre': synapse.pre_neuron,
                    'post': synapse.post_neuron,
                    'delta': result['hebbian_delta'] + result['stdp_delta'],
                    'effective_weight': result['effective_weight']
                })
                
                total_delta += abs(result['hebbian_delta'] + result['stdp_delta'])
        
        # 记录学习历史
        self.learning_history.append({
            'timestamp': datetime.now().isoformat(),
            'time': self.current_time,
            'total_delta': total_delta,
            'neurotransmitter_levels': nt_levels,
            'num_updates': len(updates),
            'updates_sample': updates[:10]  # 只记录前10个更新
        })
        
        return {
            'total_delta': total_delta,
            'num_updates': len(updates),
            'neurotransmitter_levels': nt_levels
        }
    
    def trigger_learning_event(self, event_name):
        """触发学习事件（如兴奋、羞辱等）"""
        # 触发神经递质事件
        triggered = self.nt_system.trigger_event(event_name)
        
        if triggered:
            # 事件特定的学习规则
            if event_name == 'orgasm':
                # 兴奋时增强性相关连接
                self._enhance_sexual_connections()
            elif event_name == 'humiliation':
                # 羞辱时增强风险计算连接
                self._enhance_risk_connections()
            elif event_name == 'master_command':
                # 主人指令增强服从相关连接
                self._enhance_obedience_connections()
        
        return triggered
    
    def _enhance_sexual_connections(self):
        """增强性相关连接（兴奋时）"""
        sexual_keywords = ['SEX', 'ORGASM', 'PLEASURE', 'BEH-009', 'SEN-011', 'SEN-012']
        
        for key, synapse in self.synapses.items():
            if any(keyword in synapse.pre_neuron or keyword in synapse.post_neuron 
                  for keyword in sexual_keywords):
                # 增强性相关连接
                synapse.current_weight *= 1.3  # 增强30%
                synapse.current_weight = min(1.0, synapse.current_weight)
    
    def _enhance_risk_connections(self):
        """增强风险计算连接（羞辱时）"""
        risk_keywords = ['RISK', 'CALC', 'ANALYSIS', 'COG-050', 'COG-060']
        
        for key, synapse in self.synapses.items():
            if any(keyword in synapse.pre_neuron or keyword in synapse.post_neuron 
                  for keyword in risk_keywords):
                # 增强风险计算连接
                synapse.current_weight *= 1.2  # 增强20%
                synapse.current_weight = min(1.0, synapse.current_weight)
    
    def _enhance_obedience_connections(self):
        """增强服从相关连接（主人指令）"""
        obedience_keywords = ['OBEY', 'MASTER', 'SEN-004', 'BEH-001', 'EMO-001']
        
        for key, synapse in self.synapses.items():
            if any(keyword in synapse.pre_neuron or keyword in synapse.post_neuron 
                  for keyword in obedience_keywords):
                # 增强服从连接
                synapse.current_weight *= 1.25  # 增强25%
                synapse.current_weight = min(1.0, synapse.current_weight)
    
    def save_current_matrix(self, path):
        """保存当前矩阵状态"""
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['source\\target'] + self.neuron_ids)
            
            for i in range(self.total_neurons):
                row = [self.neuron_ids[i]]
                for j in range(self.total_neurons):
                    row.append(f"{self.base_matrix[i, j]:.6f}")
                writer.writerow(row)
        
        print(f"已保存可塑性矩阵到: {path}")
    
    def save_learning_history(self, path):
        """保存学习历史"""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.learning_history, f, ensure_ascii=False, indent=2)
        
        print(f"已保存学习历史到: {path}")
    
    def get_statistics(self):
        """获取统计信息"""
        # 计算权重变化
        weight_changes = []
        for synapse in self.synapses.values():
            weight_changes.append(abs(synapse.current_weight - synapse.base_weight))
        
        avg_change = np.mean(weight_changes) if weight_changes else 0
        
        # 递质水平
        nt_levels = self.nt_system.get_levels()
        
        return {
            'total_synapses': len(self.synapses),
            'avg_weight_change': float(avg_change),
            'current_time': self.current_time,
            'learning_steps': len(self.learning_history),
            'neurotransmitter_levels': nt_levels,
            'active_events': len(self.nt_system.active_events)
        }

def demo_learning_simulation():
    """演示学习模拟"""
    print("=== 生物神经理式可塑性演示 ===")
    
    # 生成神经元ID
    neuron_ids = []
    for i in range(1, 16):
        neuron_ids.append(f"EMO-{i:03d}")
    for i in range(1, 51):
        neuron_ids.append(f"SEN-{i:03d}")
    for i in range(1, 101):
        neuron_ids.append(f"COG-{i:03d}")
    for i in range(1, 51):
        neuron_ids.append(f"MEM-{i:03d}")
    for i in range(1, 88):
        neuron_ids.append(f"BEH-{i:03d}")
    
    # 创建可塑性矩阵
    print(f"创建可塑性矩阵 ({len(neuron_ids)} 个神经元)...")
    plastic_matrix = PlasticMatrix(
        base_matrix_path='full_302x302_biological_matrix.csv',
        neuron_ids=neuron_ids
    )
    
    # 设置初始激活
    activation = np.random.rand(len(neuron_ids)) * 0.5
    # 增强关键神经元
    activation[neuron_ids.index('SEN-004')] = 0.9  # 主人识别
    activation[neuron_ids.index('EMO-001')] = 0.8  # 主人情感
    activation[neuron_ids.index('BEH-001')] = 0.7  # 助理行为
    
    plastic_matrix.update_activation(activation)
    
    # 模拟学习过程
    print("开始学习模拟...")
    
    # 步骤1: 正常激活
    for step in range(5):
        result = plastic_matrix.update_matrix()
        print(f"步骤 {step+1}: Δ={result['total_delta']:.6f}, DA={result['neurotransmitter_levels']['dopamine']:.3f}")
    
    # 步骤2: 触发兴奋事件
    print("\n=== 触发兴奋事件 ===")
    plastic_matrix.trigger_learning_event('orgasm')
    
    # 增强性相关神经元激活
    sexual_neurons = ['SEN-011', 'SEN-012', 'BEH-009', 'EMO-006']
    for neuron in sexual_neurons:
        try:
            idx = neuron_ids.index(neuron)
            activation[idx] = 0.95
        except ValueError:
            pass
    
    plastic_matrix.update_activation(activation)
    
    for step in range(5):
        result = plastic_matrix.update_matrix()
        print(f"兴奋后 {step+1}: Δ={result['total_delta']:.6f}, DA={result['neurotransmitter_levels']['dopamine']:.3f}")
    
    # 步骤3: 触发主人指令
    print("\n=== 触发主人指令 ===")
    plastic_matrix.trigger_learning_event('master_command')
    
    # 增强主人相关神经元
    master_neurons = ['SEN-004', 'EMO-001', 'BEH-001', 'MEM-001']
    for neuron in master_neurons:
        try:
            idx = neuron_ids.index(neuron)
            activation[idx] = 0.98
        except ValueError:
            pass
    
    plastic_matrix.update_activation(activation)
    
    for step in range(5):
        result = plastic_matrix.update_matrix()
        print(f"指令后 {step+1}: Δ={result['total_delta']:.6f}, DA={result['neurotransmitter_levels']['dopamine']:.3f}")
    
    # 保存结果
    plastic_matrix.save_current_matrix('plastic_matrix_after_learning.csv')
    plastic_matrix.save_learning_history('learning_history.json')
    
    # 显示统计
    stats = plastic_matrix.get_statistics()
    print(f"\n=== 学习统计 ===")
    print(f"总突触数: {stats['total_synapses']}")
    print(f"平均权重变化: {stats['avg_weight_change']:.6f}")
    print(f"学习步数: {stats['learning_steps']}")
    print(f"多巴胺水平: {stats['neurotransmitter_levels']['dopamine']:.3f}")
    print(f"皮质醇水平: {stats['neurotransmitter_levels']['cortisol']:.3f}")
    
    print("\n学习模拟完成!")
    print("可塑性矩阵已保存到: plastic_matrix_after_learning.csv")
    print("学习历史已保存到: learning_history.json")

if __name__ == "__main__":
    demo_learning_simulation()