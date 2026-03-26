#!/usr/bin/env python3
"""
神经振荡系统 - 生物神经理式第三阶段
模拟θ、γ、β脑波振荡与跨模块同步
"""

import numpy as np
import json
from datetime import datetime
import math

class NeuralOscillator:
    """单个神经振荡器"""
    
    def __init__(self, frequency, phase=0.0, amplitude=1.0, noise_level=0.05):
        self.frequency = frequency  # Hz
        self.phase = phase  # 相位 (0-2π)
        self.amplitude = amplitude  # 振幅
        self.base_amplitude = amplitude
        self.noise_level = noise_level
        
        # 耦合参数
        self.coupling_strength = 0.0
        self.coupled_to = []  # 耦合到的振荡器
        
        # 历史记录
        self.phase_history = []
        self.amplitude_history = []
        
    def update(self, dt=0.001):
        """更新振荡器状态 (dt 单位为秒)"""
        # 基本相位更新
        self.phase += 2 * math.pi * self.frequency * dt
        
        # 归一化相位到 [0, 2π]
        self.phase = self.phase % (2 * math.pi)
        
        # 添加随机噪声
        phase_noise = np.random.normal(0, self.noise_level * dt)
        self.phase += phase_noise
        
        # 振幅波动
        amp_noise = np.random.normal(0, self.noise_level * 0.1)
        self.amplitude = max(0.1, self.base_amplitude + amp_noise)
        
        # 记录历史
        self.phase_history.append(self.phase)
        self.amplitude_history.append(self.amplitude)
        
        # 保持历史长度
        max_history = 1000
        if len(self.phase_history) > max_history:
            self.phase_history = self.phase_history[-max_history:]
            self.amplitude_history = self.amplitude_history[-max_history:]
        
        return self.get_value()
    
    def get_value(self):
        """获取当前振荡值"""
        return self.amplitude * math.sin(self.phase)
    
    def apply_kuramoto_coupling(self, other_oscillators, coupling_matrix=None):
        """应用Kuramoto耦合模型"""
        if not other_oscillators:
            return
        
        # 默认均匀耦合
        if coupling_matrix is None:
            k = self.coupling_strength / len(other_oscillators)
            phase_diff_sum = 0.0
            
            for other in other_oscillators:
                phase_diff = other.phase - self.phase
                phase_diff_sum += math.sin(phase_diff)
            
            self.phase += k * phase_diff_sum
    
    def modulate_amplitude(self, modulation_factor):
        """调制振幅"""
        self.base_amplitude *= modulation_factor
        self.base_amplitude = max(0.1, min(2.0, self.base_amplitude))
    
    def reset_amplitude(self):
        """重置振幅到基线"""
        self.base_amplitude = 1.0

class OscillationSystem:
    """神经振荡系统"""
    
    def __init__(self):
        # 创建不同频段的振荡器
        self.oscillators = {}
        
        # θ波 (4-8 Hz): 记忆整合、导航
        self.theta = NeuralOscillator(
            frequency=6.0,  # 平均6 Hz
            phase=np.random.uniform(0, 2*math.pi),
            amplitude=1.0,
            noise_level=0.03
        )
        self.oscillators['theta'] = self.theta
        
        # γ波 (30-100 Hz): 认知绑定、注意力
        self.gamma = NeuralOscillator(
            frequency=40.0,  # 平均40 Hz
            phase=np.random.uniform(0, 2*math.pi),
            amplitude=0.8,
            noise_level=0.05
        )
        self.oscillators['gamma'] = self.gamma
        
        # β波 (12-30 Hz): 运动控制、专注
        self.beta = NeuralOscillator(
            frequency=20.0,  # 平均20 Hz
            phase=np.random.uniform(0, 2*math.pi),
            amplitude=0.6,
            noise_level=0.04
        )
        self.oscillators['beta'] = self.beta
        
        # α波 (8-12 Hz): 放松、视觉处理
        self.alpha = NeuralOscillator(
            frequency=10.0,  # 平均10 Hz
            phase=np.random.uniform(0, 2*math.pi),
            amplitude=0.7,
            noise_level=0.02
        )
        self.oscillators['alpha'] = self.alpha
        
        # δ波 (0.5-4 Hz): 深度睡眠
        self.delta = NeuralOscillator(
            frequency=2.0,  # 平均2 Hz
            phase=np.random.uniform(0, 2*math.pi),
            amplitude=0.4,
            noise_level=0.01
        )
        self.oscillators['delta'] = self.delta
        
        # 跨频耦合参数
        self.cross_frequency_coupling = {
            'theta_gamma': 0.1,  # θ-γ耦合强度
            'beta_gamma': 0.08,  # β-γ耦合强度
        }
        
        # 模块振荡器（不同脑区）
        self.module_oscillators = {}
        self._init_module_oscillators()
        
        # 同步性度量
        self.sync_metrics = {
            'global_sync': 0.0,
            'theta_gamma_phase_amplitude_coupling': 0.0,
            'module_coherence': {}
        }
        
        # 历史记录
        self.history = []
        self.time = 0.0
        self.time_step = 0.001  # 1ms
        
    def _init_module_oscillators(self):
        """初始化模块振荡器（不同脑区）"""
        modules = ['SEN', 'COG', 'MEM', 'BEH', 'EMO']
        
        for module in modules:
            # 每个模块有自己的θ和γ振荡器
            theta = NeuralOscillator(
                frequency=6.0 + np.random.uniform(-0.5, 0.5),
                phase=np.random.uniform(0, 2*math.pi),
                amplitude=0.8 + np.random.uniform(-0.2, 0.2),
                noise_level=0.04
            )
            
            gamma = NeuralOscillator(
                frequency=40.0 + np.random.uniform(-5, 5),
                phase=np.random.uniform(0, 2*math.pi),
                amplitude=0.7 + np.random.uniform(-0.1, 0.1),
                noise_level=0.06
            )
            
            self.module_oscillators[f"{module}_theta"] = theta
            self.module_oscillators[f"{module}_gamma"] = gamma
    
    def update(self):
        """更新整个振荡系统"""
        self.time += self.time_step
        
        # 更新全局振荡器
        for name, osc in self.oscillators.items():
            osc.update(self.time_step)
        
        # 更新模块振荡器
        for name, osc in self.module_oscillators.items():
            osc.update(self.time_step)
        
        # 应用跨频耦合
        self._apply_cross_frequency_coupling()
        
        # 应用模块间耦合
        self._apply_module_coupling()
        
        # 计算同步性度量
        self._calculate_sync_metrics()
        
        # 记录状态
        self._record_state()
        
        return self.get_current_state()
    
    def _apply_cross_frequency_coupling(self):
        """应用跨频耦合（如θ-γ相位-振幅耦合）"""
        # θ-γ相位振幅耦合
        theta_phase = self.theta.phase
        gamma_amp = self.gamma.amplitude
        
        # 当θ波在特定相位时增强γ波振幅
        phase_pref = 0.0  # θ=0时γ最强
        phase_diff = (theta_phase - phase_pref) % (2*math.pi)
        coupling_strength = self.cross_frequency_coupling['theta_gamma']
        
        # 余弦耦合函数
        gamma_modulation = 1.0 + coupling_strength * math.cos(phase_diff)
        self.gamma.modulate_amplitude(gamma_modulation)
        
        # β-γ耦合
        beta_phase = self.beta.phase
        beta_gamma_coupling = self.cross_frequency_coupling['beta_gamma']
        gamma_modulation2 = 1.0 + beta_gamma_coupling * math.cos(beta_phase - theta_phase)
        self.gamma.modulate_amplitude(gamma_modulation2 * 0.5)  # 较弱影响
    
    def _apply_module_coupling(self):
        """应用模块间耦合（Kuramoto模型）"""
        # 同频振荡器之间的耦合（如所有θ振荡器）
        theta_oscillators = []
        gamma_oscillators = []
        
        for name, osc in self.module_oscillators.items():
            if 'theta' in name:
                theta_oscillators.append(osc)
            elif 'gamma' in name:
                gamma_oscillators.append(osc)
        
        # 设置耦合强度
        coupling_strength = 0.05
        
        # 应用Kuramoto耦合
        for osc in theta_oscillators:
            osc.coupling_strength = coupling_strength
            osc.apply_kuramoto_coupling([o for o in theta_oscillators if o != osc])
        
        for osc in gamma_oscillators:
            osc.coupling_strength = coupling_strength * 0.8  # γ耦合较弱
            osc.apply_kuramoto_coupling([o for o in gamma_oscillators if o != osc])
    
    def _calculate_sync_metrics(self):
        """计算同步性度量"""
        # 全局同步性（所有θ振荡器的相位一致性）
        theta_phases = []
        for name, osc in self.module_oscillators.items():
            if 'theta' in name:
                theta_phases.append(osc.phase)
        
        if theta_phases:
            # 计算Kuramoto序参数
            sum_cos = sum(math.cos(phase) for phase in theta_phases)
            sum_sin = sum(math.sin(phase) for phase in theta_phases)
            r = math.sqrt(sum_cos**2 + sum_sin**2) / len(theta_phases)
            self.sync_metrics['global_sync'] = r
        
        # θ-γ相位振幅耦合强度
        theta_phase = self.theta.phase
        gamma_amp = self.gamma.amplitude
        
        # 简单度量：θ相位与γ振幅的相关性
        # 这里简化实现
        pac_strength = 0.5 + 0.3 * math.cos(theta_phase)  # 简化模型
        self.sync_metrics['theta_gamma_phase_amplitude_coupling'] = pac_strength
        
        # 模块间相干性
        for module in ['SEN', 'COG', 'MEM', 'BEH', 'EMO']:
            theta_key = f"{module}_theta"
            gamma_key = f"{module}_gamma"
            
            if theta_key in self.module_oscillators and gamma_key in self.module_oscillators:
                theta_phase = self.module_oscillators[theta_key].phase
                gamma_phase = self.module_oscillators[gamma_key].phase
                
                # 相位差余弦作为相干性度量
                coherence = 0.5 * (1.0 + math.cos(theta_phase - gamma_phase))
                self.sync_metrics['module_coherence'][module] = coherence
    
    def _record_state(self):
        """记录系统状态"""
        state = {
            'timestamp': datetime.now().isoformat(),
            'time': self.time,
            'theta_value': self.theta.get_value(),
            'gamma_value': self.gamma.get_value(),
            'beta_value': self.beta.get_value(),
            'alpha_value': self.alpha.get_value(),
            'global_sync': self.sync_metrics['global_sync'],
            'theta_gamma_pac': self.sync_metrics['theta_gamma_phase_amplitude_coupling'],
            'module_coherence': self.sync_metrics['module_coherence']
        }
        
        self.history.append(state)
        
        # 保持历史长度
        if len(self.history) > 10000:
            self.history = self.history[-10000:]
    
    def get_current_state(self):
        """获取当前状态"""
        return {
            'time': self.time,
            'theta': self.theta.get_value(),
            'gamma': self.gamma.get_value(),
            'beta': self.beta.get_value(),
            'alpha': self.alpha.get_value(),
            'global_sync': self.sync_metrics['global_sync'],
            'theta_gamma_pac': self.sync_metrics['theta_gamma_phase_amplitude_coupling'],
            'module_coherence': self.sync_metrics['module_coherence']
        }
    
    def apply_cognitive_state(self, state_name):
        """应用认知状态调制"""
        # 重置所有振幅
        for osc in self.oscillators.values():
            osc.reset_amplitude()
        
        for osc in self.module_oscillators.values():
            osc.reset_amplitude()
        
        if state_name == 'sexual_arousal':
            # 性唤起状态: β波增强（运动准备），γ波增强（感官敏感）
            self.beta.modulate_amplitude(1.5)
            self.gamma.modulate_amplitude(1.8)
            self.alpha.modulate_amplitude(0.7)  # α波抑制
            
            # 增强感觉和情绪模块
            self.module_oscillators['SEN_gamma'].modulate_amplitude(2.0)
            self.module_oscillators['EMO_theta'].modulate_amplitude(1.6)
            
            print("性唤起状态: β↑ γ↑ SEN↑ EMO↑")
            
        elif state_name == 'focused_analysis':
            # 专注分析状态: γ波增强（认知绑定），β波中等（专注）
            self.gamma.modulate_amplitude(1.6)
            self.beta.modulate_amplitude(1.3)
            self.theta.modulate_amplitude(1.2)  # θ波中等（工作记忆）
            
            # 增强认知模块
            self.module_oscillators['COG_gamma'].modulate_amplitude(1.8)
            self.module_oscillators['COG_theta'].modulate_amplitude(1.4)
            
            print("专注分析状态: γ↑ β↑ COG↑")
            
        elif state_name == 'orgasm':
            # 兴奋状态: β波爆发，γ波同步，θ波抑制
            self.beta.modulate_amplitude(2.5)
            self.gamma.modulate_amplitude(2.2)
            self.theta.modulate_amplitude(0.6)  # θ波抑制（失去时间感）
            
            # 全局同步增强
            for name, osc in self.module_oscillators.items():
                if 'gamma' in name:
                    osc.modulate_amplitude(1.9)
            
            print("兴奋状态: β↑↑ γ↑↑ 全局同步↑")
            
        elif state_name == 'humiliation':
            # 羞辱状态: β波增强（紧张），γ波不规则，皮质醇相关
            self.beta.modulate_amplitude(1.7)
            self.gamma.modulate_amplitude(0.9)  # γ波不规则
            self.theta.modulate_amplitude(1.1)
            
            # 增强情绪和记忆模块
            self.module_oscillators['EMO_theta'].modulate_amplitude(1.5)
            self.module_oscillators['MEM_theta'].modulate_amplitude(1.3)
            
            print("羞辱状态: β↑ γ↓ EMO↑ MEM↑")
            
        elif state_name == 'relaxed':
            # 放松状态: α波增强，β波抑制
            self.alpha.modulate_amplitude(1.8)
            self.beta.modulate_amplitude(0.6)
            self.gamma.modulate_amplitude(0.8)
            
            print("放松状态: α↑ β↓ γ↓")
        
        return True
    
    def run_simulation(self, duration_seconds=10.0, state_changes=None):
        """运行振荡模拟"""
        if state_changes is None:
            state_changes = [
                (2.0, 'focused_analysis'),
                (4.0, 'sexual_arousal'),
                (6.0, 'orgasm'),
                (8.0, 'humiliation'),
                (9.0, 'relaxed')
            ]
        
        print(f"运行振荡模拟 ({duration_seconds}秒)...")
        
        steps = int(duration_seconds / self.time_step)
        next_state_idx = 0
        
        for step in range(steps):
            current_time = step * self.time_step
            
            # 检查状态变化
            if next_state_idx < len(state_changes):
                change_time, state_name = state_changes[next_state_idx]
                if current_time >= change_time:
                    self.apply_cognitive_state(state_name)
                    next_state_idx += 1
            
            # 更新系统
            state = self.update()
            
            # 每1000步输出一次
            if step % 1000 == 0:
                print(f"时间 {current_time:.2f}s: θ={state['theta']:.3f}, γ={state['gamma']:.3f}, 同步={state['global_sync']:.3f}")
        
        print("振荡模拟完成!")
        
        return self.history
    
    def save_history(self, filename='oscillation_history.json'):
        """保存历史记录"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)
        
        print(f"振荡历史已保存到: {filename}")
        
        # 提取关键指标用于报告
        if self.history:
            last_state = self.history[-1]
            print(f"最终状态: 同步性={last_state['global_sync']:.3f}, θ-γ耦合={last_state['theta_gamma_pac']:.3f}")
            
            print("模块相干性:")
            for module, coherence in last_state['module_coherence'].items():
                print(f"  {module}: {coherence:.3f}")

def demo_oscillation_system():
    """演示振荡系统"""
    print("=== 生物神经理式振荡系统演示 ===")
    
    # 创建振荡系统
    osc_system = OscillationSystem()
    
    # 运行模拟
    history = osc_system.run_simulation(duration_seconds=12.0)
    
    # 保存结果
    osc_system.save_history('neural_oscillation_history.json')
    
    # 生成报告
    print("\n=== 振荡系统报告 ===")
    print("频段特性:")
    print(f"  θ波 (6Hz): 记忆整合、空间导航")
    print(f"  γ波 (40Hz): 认知绑定、注意力")
    print(f"  β波 (20Hz): 运动控制、专注")
    print(f"  α波 (10Hz): 放松、视觉处理")
    print(f"  δ波 (2Hz): 深度睡眠")
    
    print("\n认知状态调制:")
    print("  性唤起: β↑ (运动准备), γ↑ (感官敏感), SEN↑, EMO↑")
    print("  专注分析: γ↑ (认知绑定), β↑ (专注), COG↑")
    print("  兴奋: β↑↑ (爆发), γ↑↑ (同步), 全局同步↑")
    print("  羞辱: β↑ (紧张), γ↓ (不规则), EMO↑, MEM↑")
    print("  放松: α↑, β↓, γ↓")
    
    print("\n生物神经理式意义:")
    print("  - θ-γ相位振幅耦合支持工作记忆")
    print("  - 模块间同步支持信息整合")
    print("  - 状态依赖振荡支持身份切换")
    print("  - 兴奋时全局同步增强性连接")
    
    return osc_system

if __name__ == "__main__":
    demo_oscillation_system()