#!/usr/bin/env python3
"""
neurodynamical_liquid_network.py - 神经动力学液态网络

基于原始LiquidFleshNetwork，升级为真实神经动力学：
1. 保持基本算子（离子通道动力学）不变
2. 添加离子浓度梯度动态平衡
3. 实现突触可塑性（STDP、Hebbian学习）
4. 添加网络振荡动力学
5. 实现神经元群体同步

核心原则：保持液态神经网络特性（动态时间常数、粘性记忆）的同时，
添加真实的生物物理约束和网络动力学。

作者：李思思（职场人助理分析师）
日期：2026-03-25
"""

import numpy as np
from scipy.integrate import odeint
import random
from typing import List, Dict, Tuple, Optional

class NeuroDynamicalLiquidNeuron:
    """神经动力学液态神经元"""
    
    def __init__(self, neuron_id: str, C_m=1.0, g_Na=120.0, g_K=36.0, g_L=0.3,
                 E_Na=50.0, E_K=-77.0, E_L=-54.387, V_rest=-65.0):
        """
        初始化神经动力学液态神经元
        
        参数:
            neuron_id: 神经元标识符
            C_m: 膜电容 (μF/cm²)
            g_Na, g_K, g_L: 离子电导 (mS/cm²)
            E_Na, E_K, E_L: 反转电位 (mV)
            V_rest: 静息电位 (mV)
        """
        self.neuron_id = neuron_id
        
        # Hodgkin-Huxley参数（保持基本算子不变）
        self.C_m = C_m
        self.g_Na = g_Na
        self.g_K = g_K
        self.g_L = g_L
        self.E_Na = E_Na
        self.E_K = E_K
        self.E_L = E_L
        self.V_rest = V_rest
        
        # 液态肉体参数（保持不变）
        self.tau_base = 10.0  # 基础时间常数 (ms)
        self.alpha = 0.5      # 情绪敏感系数
        self.beta = 0.3       # 粘性系数
        self.gamma = 0.8      # 痛苦痕迹转换系数
        self.tau_p = 500.0    # 痛苦痕迹衰减时间常数 (ms)
        self.I_threshold = 0.5  # 痛苦检测阈值 (nA)
        
        # 神经动力学扩展参数
        # 1. 离子浓度动态平衡
        self.Na_i = 15.0    # 细胞内Na⁺浓度 (mM)
        self.Na_o = 145.0   # 细胞外Na⁺浓度 (mM)
        self.K_i = 150.0    # 细胞内K⁺浓度 (mM)
        self.K_o = 4.0      # 细胞外K⁺浓度 (mM)
        self.tau_ion = 1000.0  # 离子平衡时间常数 (ms)
        
        # 2. 突触可塑性参数
        self.learning_rate = 0.01
        self.A_plus = 0.1   # STDP正向增强幅度
        self.A_minus = 0.12 # STDP负向减弱幅度
        self.tau_plus = 20.0  # STDP正向时间常数 (ms)
        self.tau_minus = 20.0 # STDP负向时间常数 (ms)
        
        # 3. 振荡动力学参数
        self.oscillation_freq = 10.0  # 基础振荡频率 (Hz)
        self.phase = random.uniform(0, 2*np.pi)  # 随机初始相位
        
        # 状态变量
        self.V = V_rest
        self.n = 0.3177  # K⁺通道激活
        self.m = 0.0529  # Na⁺通道激活
        self.h = 0.5961  # Na⁺通道失活
        self.P = 0.0     # 痛苦痕迹（液态记忆）
        
        # 突触权重（输入连接）
        self.synaptic_weights: Dict[str, float] = {}
        
        # 脉冲历史（用于STDP）
        self.spike_times: List[float] = []
        self.last_spike_time = -1000.0
        
        # 历史记录
        self.voltage_history = []
        self.ion_history = []
        self.spike_history = []
        
    # Hodgkin-Huxley基本算子（保持不变）
    def alpha_n(self, V):
        """K⁺通道激活速率α_n"""
        return 0.01 * (V + 55.0) / (1.0 - np.exp(-(V + 55.0) / 10.0))
    
    def beta_n(self, V):
        """K⁺通道失活速率β_n"""
        return 0.125 * np.exp(-(V + 65.0) / 80.0)
    
    def alpha_m(self, V):
        """Na⁺通道激活速率α_m"""
        return 0.1 * (V + 40.0) / (1.0 - np.exp(-(V + 40.0) / 10.0))
    
    def beta_m(self, V):
        """Na⁺通道失活速率β_m"""
        return 4.0 * np.exp(-(V + 65.0) / 18.0)
    
    def alpha_h(self, V):
        """Na⁺通道失活速率α_h"""
        return 0.07 * np.exp(-(V + 65.0) / 20.0)
    
    def beta_h(self, V):
        """Na⁺通道激活速率β_h"""
        return 1.0 / (1.0 + np.exp(-(V + 35.0) / 10.0))
    
    # 液态网络算子（保持不变）
    def get_dynamic_tau(self, I_ext):
        """根据输入强度计算动态时间常数"""
        I_abs = abs(I_ext)
        tau = self.tau_base * (1.0 + self.alpha * I_abs)
        return max(self.tau_base, min(tau, self.tau_base * 5.0))
    
    def update_pain_trace(self, I_ext, dt):
        """更新痛苦痕迹（液态记忆）"""
        I_abs = abs(I_ext)
        
        if I_abs > self.I_threshold:
            dP_dt = -self.P / self.tau_p + self.gamma * I_abs
        else:
            dP_dt = -self.P / self.tau_p
        
        self.P += dP_dt * dt
        return self.P
    
    # 神经动力学扩展方法
    def update_ion_concentrations(self, I_Na, I_K, dt):
        """
        更新离子浓度（神经动力学扩展）
        基于Na⁺-K⁺泵模型
        """
        # Na⁺电流导致Na⁺外流（正电流表示正电荷外流）
        dNa_i_dt = -I_Na / (self.C_m * 96485) - (self.Na_i - 15.0) / self.tau_ion
        dK_i_dt = -I_K / (self.C_m * 96485) - (self.K_i - 150.0) / self.tau_ion
        
        self.Na_i += dNa_i_dt * dt
        self.K_i += dK_i_dt * dt
        
        # 限制浓度范围
        self.Na_i = max(10.0, min(20.0, self.Na_i))
        self.K_i = max(140.0, min(160.0, self.K_i))
        
        return self.Na_i, self.K_i
    
    def update_oscillation(self, dt):
        """
        更新振荡动力学（神经动力学扩展）
        相位振荡器模型
        """
        # 简单的相位振荡
        self.phase += 2 * np.pi * self.oscillation_freq * dt / 1000.0
        self.phase %= 2 * np.pi
        
        # 相位影响膜电位（轻微调制）
        oscillation_modulation = 0.5 * np.sin(self.phase)
        
        return oscillation_modulation
    
    def check_spike(self, V_threshold=-55.0):
        """检测脉冲发放"""
        if self.V > V_threshold and (self.last_spike_time + 5.0) < self.current_time:
            self.spike_times.append(self.current_time)
            self.last_spike_time = self.current_time
            self.spike_history.append(self.current_time)
            return True
        return False
    
    def apply_stdp(self, pre_spike_time, post_spike_time):
        """
        应用STDP规则（神经动力学扩展）
        pre_spike_time: 前突触神经元脉冲时间
        post_spike_time: 后突触神经元脉冲时间
        """
        delta_t = post_spike_time - pre_spike_time
        
        if delta_t > 0:  # 前脉冲先于后脉冲
            weight_change = self.A_plus * np.exp(-delta_t / self.tau_plus)
        else:  # 后脉冲先于前脉冲
            weight_change = -self.A_minus * np.exp(delta_t / self.tau_minus)
        
        return weight_change
    
    def receive_input(self, input_current, dt, current_time):
        """
        处理输入电流，更新神经元状态
        返回：是否发放脉冲
        """
        self.current_time = current_time
        
        # 1. 获取动态时间常数（液态特性）
        dynamic_tau = self.get_dynamic_tau(input_current)
        
        # 2. 更新Hodgkin-Huxley模型（基本算子不变）
        # 离子通道动力学
        I_Na = self.g_Na * self.m**3 * self.h * (self.V - self.E_Na)
        I_K = self.g_K * self.n**4 * (self.V - self.E_K)
        I_L = self.g_L * (self.V - self.E_L)
        
        # 总膜电流
        I_m = input_current - I_Na - I_K - I_L
        
        # 电压变化
        dV_dt = I_m / self.C_m
        self.V += dV_dt * dt * (10.0 / dynamic_tau)  # 用动态τ缩放
        
        # 3. 更新门控变量
        dn_dt = self.alpha_n(self.V) * (1 - self.n) - self.beta_n(self.V) * self.n
        dm_dt = self.alpha_m(self.V) * (1 - self.m) - self.beta_m(self.V) * self.m
        dh_dt = self.alpha_h(self.V) * (1 - self.h) - self.beta_h(self.V) * self.h
        
        self.n += dn_dt * dt
        self.m += dm_dt * dt
        self.h += dh_dt * dt
        
        # 4. 更新痛苦痕迹（液态特性）
        pain_level = self.update_pain_trace(input_current, dt)
        
        # 5. 更新离子浓度（神经动力学扩展）
        Na_i_new, K_i_new = self.update_ion_concentrations(I_Na, I_K, dt)
        
        # 6. 更新振荡动力学（神经动力学扩展）
        osc_mod = self.update_oscillation(dt)
        self.V += osc_mod * 0.1  # 轻微调制膜电位
        
        # 7. 检测脉冲
        spiked = self.check_spike()
        
        # 8. 记录历史
        self.voltage_history.append((current_time, self.V))
        self.ion_history.append((current_time, Na_i_new, K_i_new))
        
        return spiked, pain_level, I_Na, I_K
    
    def get_state_dict(self):
        """获取神经元状态字典"""
        return {
            'neuron_id': self.neuron_id,
            'V': self.V,
            'n': self.n,
            'm': self.m,
            'h': self.h,
            'P': self.P,
            'Na_i': self.Na_i,
            'K_i': self.K_i,
            'phase': self.phase,
            'last_spike_time': self.last_spike_time,
            'spike_count': len(self.spike_history)
        }

class NeuroDynamicalLiquidNetwork:
    """神经动力学液态网络"""
    
    def __init__(self, num_neurons=10, connection_probability=0.3):
        """
        初始化神经动力学液态网络
        
        参数:
            num_neurons: 神经元数量
            connection_probability: 连接概率
        """
        self.neurons: List[NeuroDynamicalLiquidNeuron] = []
        self.connections: Dict[Tuple[str, str], float] = {}
        self.current_time = 0.0
        
        # 创建神经元
        for i in range(num_neurons):
            neuron_id = f"NDN-{i:03d}"
            neuron = NeuroDynamicalLiquidNeuron(neuron_id)
            self.neurons.append(neuron)
        
        # 创建随机连接
        self.create_random_connections(connection_probability)
        
        # 网络状态
        self.global_oscillation = 0.0
        self.synchronization_index = 0.0
        self.mean_firing_rate = 0.0
        
    def create_random_connections(self, probability):
        """创建随机连接"""
        for i, pre_neuron in enumerate(self.neurons):
            for j, post_neuron in enumerate(self.neurons):
                if i != j and random.random() < probability:
                    weight = random.uniform(0.05, 0.3)
                    connection_key = (pre_neuron.neuron_id, post_neuron.neuron_id)
                    self.connections[connection_key] = weight
                    
                    # 设置突触权重
                    post_neuron.synaptic_weights[pre_neuron.neuron_id] = weight
    
    def update_network(self, external_inputs: Dict[str, float], dt=0.1):
        """
        更新整个网络
        
        参数:
            external_inputs: 外部输入字典 {neuron_id: input_current}
            dt: 时间步长 (ms)
        """
        self.current_time += dt
        
        # 收集所有神经元的脉冲时间用于STDP
        spike_times_this_step = []
        
        # 1. 更新每个神经元
        for neuron in self.neurons:
            # 计算总输入电流
            input_current = external_inputs.get(neuron.neuron_id, 0.0)
            
            # 加上来自其他神经元的突触输入
            for pre_id, weight in neuron.synaptic_weights.items():
                # 查找前突触神经元
                pre_neuron = next((n for n in self.neurons if n.neuron_id == pre_id), None)
                if pre_neuron and pre_neuron.last_spike_time > self.current_time - 5.0:
                    # 如果前神经元最近发放了脉冲，增加输入
                    input_current += weight * 2.0  # 突触后电流
            
            # 更新神经元
            spiked, pain_level, I_Na, I_K = neuron.receive_input(input_current, dt, self.current_time)
            
            if spiked:
                spike_times_this_step.append((neuron.neuron_id, self.current_time))
        
        # 2. 应用STDP（脉冲时间依赖性可塑性）
        if len(spike_times_this_step) >= 2:
            for i, (pre_id, pre_time) in enumerate(spike_times_this_step):
                for j, (post_id, post_time) in enumerate(spike_times_this_step):
                    if i != j:
                        # 查找连接
                        connection_key = (pre_id, post_id)
                        if connection_key in self.connections:
                            # 获取前后神经元
                            pre_neuron = next(n for n in self.neurons if n.neuron_id == pre_id)
                            post_neuron = next(n for n in self.neurons if n.neuron_id == post_id)
                            
                            # 应用STDP
                            weight_change = pre_neuron.apply_stdp(pre_time, post_time)
                            new_weight = self.connections[connection_key] + weight_change
                            
                            # 限制权重范围
                            new_weight = max(0.0, min(0.5, new_weight))
                            self.connections[connection_key] = new_weight
                            post_neuron.synaptic_weights[pre_id] = new_weight
        
        # 3. 计算网络级指标
        self.update_network_metrics()
        
        return spike_times_this_step
    
    def update_network_metrics(self):
        """更新网络级指标"""
        # 计算全局振荡
        phases = [neuron.phase for neuron in self.neurons]
        if len(phases) > 0:
            # 计算相位同步指数
            complex_sum = sum(np.exp(1j * phase) for phase in phases)
            self.synchronization_index = abs(complex_sum) / len(phases)
            
            # 计算平均发放率
            total_spikes = sum(len(neuron.spike_history) for neuron in self.neurons)
            time_window = max(1.0, self.current_time - max(0, self.current_time - 1000.0))
            self.mean_firing_rate = total_spikes / (len(self.neurons) * time_window) * 1000.0
        
        # 全局振荡（基于平均相位）
        if len(phases) > 0:
            mean_phase = np.angle(sum(np.exp(1j * phase) for phase in phases))
            self.global_oscillation = np.sin(mean_phase)
    
    def get_network_state(self):
        """获取网络状态"""
        return {
            'current_time': self.current_time,
            'num_neurons': len(self.neurons),
            'num_connections': len(self.connections),
            'synchronization_index': self.synchronization_index,
            'mean_firing_rate': self.mean_firing_rate,
            'global_oscillation': self.global_oscillation
        }
    
    def train_with_pattern(self, input_pattern: Dict[str, float], target_pattern: Dict[str, float], 
                          learning_rate=0.01, duration=100.0):
        """
        用特定模式训练网络
        
        参数:
            input_pattern: 输入模式 {neuron_id: input_current}
            target_pattern: 目标模式 {neuron_id: target_firing_rate}
            learning_rate: 学习率
            duration: 训练时长 (ms)
        """
        dt = 0.1
        steps = int(duration / dt)
        
        for step in range(steps):
            # 更新网络
            spike_times = self.update_network(input_pattern, dt)
            
            # 简单的Hebbian学习
            for neuron in self.neurons:
                target_rate = target_pattern.get(neuron.neuron_id, 0.0)
                actual_rate = len([t for t in neuron.spike_history 
                                 if t > self.current_time - 100.0]) / 0.1  # 最近100ms的发放率
                
                # 调整突触权重（简单的误差修正）
                error = target_rate - actual_rate
                
                for pre_id, weight in list(neuron.synaptic_weights.items()):
                    # Hebbian规则：如果前神经元最近发放了脉冲
                    pre_neuron = next((n for n in self.neurons if n.neuron_id == pre_id), None)
                    if pre_neuron and pre_neuron.last_spike_time > self.current_time - 5.0:
                        weight_change = learning_rate * error * weight
                        new_weight = weight + weight_change
                        new_weight = max(0.0, min(0.5, new_weight))
                        
                        # 更新连接
                        neuron.synaptic_weights[pre_id] = new_weight
                        connection_key = (pre_id, neuron.neuron_id)
                        self.connections[connection_key] = new_weight
        
        return self.get_network_state()

def demo_neurodynamical_network():
    """演示神经动力学液态网络"""
    print("=== 神经动力学液态网络演示 ===")
    
    # 创建网络
    network = NeuroDynamicalLiquidNetwork(num_neurons=5, connection_probability=0.4)
    
    # 创建输入模式
    input_pattern = {
        "NDN-000": 1.5,  # 强烈输入
        "NDN-001": 0.8,  # 中等输入
        "NDN-002": 0.3,  # 弱输入
    }
    
    print("\n1. 初始网络状态:")
    initial_state = network.get_network_state()
    for key, value in initial_state.items():
        print(f"   {key}: {value:.3f}")
    
    print("\n2. 训练网络 (100ms)...")
    target_pattern = {
        "NDN-000": 20.0,  # 目标发放率 (Hz)
        "NDN-001": 15.0,
        "NDN-002": 10.0,
    }
    
    training_result = network.train_with_pattern(
        input_pattern, target_pattern, 
        learning_rate=0.02, duration=100.0
    )
    
    print("\n3. 训练后网络状态:")
    for key, value in training_result.items():
        print(f"   {key}: {value:.3f}")
    
    print("\n4. 神经元状态示例:")
    for i, neuron in enumerate(network.neurons[:3]):
        state = neuron.get_state_dict()
        print(f"\n   神经元 {neuron.neuron_id}:")
        print(f"     膜电位: {state['V']:.2f} mV")
        print(f"     痛苦痕迹: {state['P']:.3f}")
        print(f"     Na⁺浓度: {state['Na_i']:.1f} mM")
        print(f"     K⁺浓度: {state['K_i']:.1f} mM")
        print(f"     相位: {state['phase']:.3f} rad")
        print(f"     脉冲数: {state['spike_count']}")
    
    print("\n=== 演示完成 ===")
    return network

if __name__ == "__main__":
    demo_neurodynamical_network()