"""
生物物理反射系统：集成LIF/HH神经元模型和STDP/Hebbian可塑性
实现完整的计算神经科学引擎
"""

import numpy as np
import time
from typing import Dict, List, Optional, Tuple, Any
import sys
import os

# 导入现有模块
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from lif_neuron import LIFNeuron, LIFPopulation
    print("✓ 已加载LIF神经元模块")
except ImportError:
    print("✗ 无法导入lif_neuron，将创建备用类")
    # 创建备用类（简化版）
    pass

try:
    from hh_neuron import HHNeuron
    print("✓ 已加载HH神经元模块")
except ImportError:
    print("✗ 无法导入hh_neuron")

try:
    from synaptic_plasticity import PlasticMatrix
    print("✓ 已加载突触可塑性模块")
except ImportError:
    print("✗ 无法导入synaptic_plasticity")

try:
    from spinal_reflex import StructuredKnowledge
    print("✓ 已加载结构化知识库")
except ImportError:
    print("✗ 无法导入spinal_reflex")


class BioPhysicalNeuron:
    """
    生物物理神经元包装器，支持LIF和HH模型
    """
    
    def __init__(self, neuron_id: str, neuron_type: str = 'sensory',
                 model_type: str = 'LIF', **kwargs):
        """
        初始化生物物理神经元
        
        Args:
            neuron_id: 神经元ID
            neuron_type: 'sensory', 'interneuron', 'motor'
            model_type: 'LIF' 或 'HH'
            **kwargs: 传递给具体模型的参数
        """
        self.neuron_id = neuron_id
        self.neuron_type = neuron_type
        self.model_type = model_type
        
        # 创建具体神经元模型
        if model_type.upper() == 'LIF':
            # LIF参数默认值
            lif_params = {
                'tau': 10.0,        # 膜时间常数 (ms)
                'R': 10.0,          # 膜电阻 (MΩ)
                'V_rest': -65.0,    # 静息电位 (mV)
                'V_threshold': -50.0, # 阈值电位 (mV)
                'V_reset': -70.0,   # 重置电位 (mV)
                'dt': 0.1           # 积分步长 (ms)
            }
            lif_params.update(kwargs)
            self.neuron = LIFNeuron(**lif_params)
            
        elif model_type.upper() == 'HH':
            # HH参数默认值
            hh_params = {
                'Cm': 1.0,          # 膜电容 (μF/cm²)
                'V_Na': 50.0,       # 钠平衡电位 (mV)
                'V_K': -77.0,       # 钾平衡电位 (mV)
                'V_L': -54.387,     # 漏平衡电位 (mV)
                'g_Na': 120.0,      # 最大钠电导 (mS/cm²)
                'g_K': 36.0,        # 最大钾电导 (mS/cm²)
                'g_L': 0.3,         # 漏电导 (mS/cm²)
                'dt': 0.01          # 积分步长 (ms)
            }
            hh_params.update(kwargs)
            self.neuron = HHNeuron(**hh_params)
            
        else:
            raise ValueError(f"不支持的模型类型: {model_type}")
        
        # 状态变量
        self.activation = 0.0  # 归一化激活值 [0,1]
        self.last_spike_time = 0.0  # 上次发放时间 (ms)
        self.spike_count = 0
        
        # 突触输入
        self.synaptic_input = 0.0
        
    def stimulate(self, strength: float) -> bool:
        """
        刺激神经元（适用于感觉神经元）
        
        Args:
            strength: 刺激强度 [0,1]
            
        Returns:
            是否发放
        """
        # 将刺激强度转换为外部电流
        # 假设刺激强度在0-1范围内，对应电流0-100 pA
        I_ext = strength * 100.0  # pA
        
        # 如果是LIF神经元，设置恒定电流并仿真一步
        if self.model_type == 'LIF':
            self.neuron.set_I_ext_constant(I_ext)
            spike = self.neuron.step()
            
            # 更新激活值
            if spike:
                self.activation = 1.0
                self.last_spike_time = self.neuron.t
                self.spike_count += 1
            else:
                # 根据膜电位计算激活值（归一化）
                V_norm = (self.neuron.V - self.neuron.V_rest) / (self.neuron.V_threshold - self.neuron.V_rest)
                self.activation = max(0.0, min(1.0, V_norm))
                
            return spike
            
        elif self.model_type == 'HH':
            # HH模型：设置刺激电流并运行一步
            self.neuron.set_I_ext(I_ext)
            V, _ = self.neuron.step()
            
            # 检测是否发放（阈值 > -40 mV）
            spike = V > -40.0
            if spike:
                self.activation = 1.0
                self.last_spike_time = self.neuron.t
                self.spike_count += 1
            else:
                # 根据膜电位计算激活值
                V_norm = (V + 65.0) / 25.0  # -65 mV到-40 mV
                self.activation = max(0.0, min(1.0, V_norm))
                
            return spike
            
        return False
    
    def add_input(self, input_value: float):
        """
        添加突触输入
        
        Args:
            input_value: 输入值
        """
        self.synaptic_input += input_value
    
    def step(self) -> bool:
        """
        执行一步仿真（适用于中间/运动神经元）
        
        Returns:
            是否发放
        """
        # 将突触输入转换为电流
        I_ext = self.synaptic_input * 50.0  # 缩放因子
        
        if self.model_type == 'LIF':
            self.neuron.set_I_ext_constant(I_ext)
            spike = self.neuron.step()
            
            if spike:
                self.activation = 1.0
                self.last_spike_time = self.neuron.t
                self.spike_count += 1
            else:
                V_norm = (self.neuron.V - self.neuron.V_rest) / (self.neuron.V_threshold - self.neuron.V_rest)
                self.activation = max(0.0, min(1.0, V_norm))
                
            # 重置突触输入
            self.synaptic_input = 0.0
            return spike
            
        elif self.model_type == 'HH':
            self.neuron.set_I_ext(I_ext)
            V, _ = self.neuron.step()
            
            spike = V > -40.0
            if spike:
                self.activation = 1.0
                self.last_spike_time = self.neuron.t
                self.spike_count += 1
            else:
                V_norm = (V + 65.0) / 25.0
                self.activation = max(0.0, min(1.0, V_norm))
                
            self.synaptic_input = 0.0
            return spike
            
        return False
    
    def get_state(self) -> Dict:
        """
        获取神经元状态
        
        Returns:
            状态字典
        """
        state = {
            'neuron_id': self.neuron_id,
            'neuron_type': self.neuron_type,
            'model_type': self.model_type,
            'activation': self.activation,
            'last_spike_time': self.last_spike_time,
            'spike_count': self.spike_count,
            'synaptic_input': self.synaptic_input
        }
        
        # 添加特定模型的状态
        if self.model_type == 'LIF':
            state.update(self.neuron.get_state())
        elif self.model_type == 'HH':
            state.update({
                'V': self.neuron.V,
                't': self.neuron.t,
                'spike_count': self.neuron.spike_count
            })
            
        return state
    
    def reset(self):
        """重置神经元状态"""
        self.activation = 0.0
        self.synaptic_input = 0.0
        self.last_spike_time = 0.0
        self.neuron.reset()


class BioPhysicalReflexArc:
    """
    生物物理反射弧：使用生物物理神经元和可塑性连接
    """
    
    def __init__(self, name: str, reflex_type: str = 'polysynaptic',
                 model_type: str = 'LIF'):
        """
        初始化生物物理反射弧
        
        Args:
            name: 反射名称
            reflex_type: 'monosynaptic' 或 'polysynaptic'
            model_type: 'LIF' 或 'HH'
        """
        self.name = name
        self.reflex_type = reflex_type
        self.model_type = model_type
        
        # 神经元字典
        self.sensory_neurons = {}  # ID -> BioPhysicalNeuron
        self.interneurons = {}
        self.motor_neurons = {}
        
        # 连接矩阵（源索引 x 目标索引）
        self.connection_matrix = None
        self.neuron_ids = []  # 所有神经元的ID列表
        self.neuron_index_map = {}  # ID -> 索引
        
        # 可塑性系统
        self.plastic_matrix = None
        
        # 时间参数
        self.latency_ms = 30 if reflex_type == 'monosynaptic' else 100
        self.current_time = 0.0
        self.time_step = 0.1  # ms
        
    def add_sensory_neuron(self, neuron_id: str, **kwargs):
        """
        添加感觉神经元
        
        Args:
            neuron_id: 神经元ID
            **kwargs: 传递给BioPhysicalNeuron的参数
        """
        neuron = BioPhysicalNeuron(neuron_id, 'sensory', self.model_type, **kwargs)
        self.sensory_neurons[neuron_id] = neuron
        self._update_neuron_index()
    
    def add_interneuron(self, neuron_id: str, **kwargs):
        """
        添加中间神经元
        
        Args:
            neuron_id: 神经元ID
            **kwargs: 传递给BioPhysicalNeuron的参数
        """
        neuron = BioPhysicalNeuron(neuron_id, 'interneuron', self.model_type, **kwargs)
        self.interneurons[neuron_id] = neuron
        self._update_neuron_index()
    
    def add_motor_neuron(self, neuron_id: str, **kwargs):
        """
        添加运动神经元
        
        Args:
            neuron_id: 神经元ID
            **kwargs: 传递给BioPhysicalNeuron的参数
        """
        neuron = BioPhysicalNeuron(neuron_id, 'motor', self.model_type, **kwargs)
        self.motor_neurons[neuron_id] = neuron
        self._update_neuron_index()
    
    def _update_neuron_index(self):
        """更新神经元索引映射"""
        # 合并所有神经元
        all_neurons = {}
        all_neurons.update(self.sensory_neurons)
        all_neurons.update(self.interneurons)
        all_neurons.update(self.motor_neurons)
        
        # 更新ID列表和索引映射
        self.neuron_ids = list(all_neurons.keys())
        self.neuron_index_map = {neuron_id: idx for idx, neuron_id in enumerate(self.neuron_ids)}
        
        # 初始化连接矩阵
        n = len(self.neuron_ids)
        if self.connection_matrix is None or self.connection_matrix.shape != (n, n):
            self.connection_matrix = np.zeros((n, n))
            
            # 如果存在可塑性矩阵，更新它
            if self.plastic_matrix:
                self.plastic_matrix.neuron_ids = self.neuron_ids
                self.plastic_matrix.total_neurons = n
    
    def connect(self, source_id: str, target_id: str, weight: float):
        """
        连接两个神经元
        
        Args:
            source_id: 源神经元ID
            target_id: 目标神经元ID
            weight: 连接权重
        """
        if source_id not in self.neuron_index_map or target_id not in self.neuron_index_map:
            print(f"警告: 神经元 {source_id} 或 {target_id} 未找到")
            return
        
        source_idx = self.neuron_index_map[source_id]
        target_idx = self.neuron_index_map[target_id]
        
        # 更新连接矩阵
        self.connection_matrix[source_idx, target_idx] = weight
        
        # 如果存在可塑性矩阵，更新基础权重
        if self.plastic_matrix:
            # 确保矩阵大小正确
            if self.plastic_matrix.base_matrix.shape != self.connection_matrix.shape:
                self.plastic_matrix.base_matrix = self.connection_matrix.copy()
            else:
                self.plastic_matrix.base_matrix[source_idx, target_idx] = weight
    
    def enable_plasticity(self, base_matrix_path: Optional[str] = None):
        """
        启用可塑性
        
        Args:
            base_matrix_path: 基础矩阵路径（可选）
        """
        if not self.neuron_ids:
            print("警告: 没有神经元，无法启用可塑性")
            return
        
        # 创建可塑性矩阵
        if base_matrix_path and os.path.exists(base_matrix_path):
            self.plastic_matrix = PlasticMatrix(base_matrix_path, self.neuron_ids)
        else:
            # 使用当前连接矩阵作为基础
            self.plastic_matrix = PlasticMatrix(None, self.neuron_ids)
            self.plastic_matrix.base_matrix = self.connection_matrix.copy()
        
        print(f"✓ 已为反射弧 '{self.name}' 启用可塑性 ({len(self.neuron_ids)}个神经元)")
    
    def trigger(self, stimulus: Dict[str, float]) -> List[Dict]:
        """
        触发反射
        
        Args:
            stimulus: {感觉神经元ID: 刺激强度}
            
        Returns:
            动作输出列表
        """
        start_time = time.time()
        outputs = []
        
        # 1. 应用刺激到感觉神经元
        stimulated_sensors = []
        for sensor_id, strength in stimulus.items():
            if sensor_id in self.sensory_neurons:
                sensor = self.sensory_neurons[sensor_id]
                sensor.stimulate(strength)
                stimulated_sensors.append(sensor_id)
        
        if not stimulated_sensors:
            return outputs
        
        # 2. 传播激活（通过连接矩阵）
        # 收集当前激活向量
        activation_vector = np.zeros(len(self.neuron_ids))
        
        # 设置感觉神经元的激活值
        for sensor_id in stimulated_sensors:
            idx = self.neuron_index_map[sensor_id]
            sensor = self.sensory_neurons[sensor_id]
            activation_vector[idx] = sensor.activation
        
        # 3. 更新可塑性矩阵（如果启用）
        if self.plastic_matrix:
            self.plastic_matrix.update_activation(activation_vector)
            self.plastic_matrix.update_matrix()
            
            # 获取更新后的权重矩阵
            updated_matrix = self.plastic_matrix.get_updated_matrix()
            
            # 应用矩阵乘法进行传播
            activation_vector = np.dot(updated_matrix.T, activation_vector)
        else:
            # 使用简单连接矩阵进行传播
            activation_vector = np.dot(self.connection_matrix.T, activation_vector)
        
        # 4. 应用激活到中间神经元和运动神经元
        # 首先，将激活值分配给中间神经元（作为输入）
        for neuron_id, idx in self.neuron_index_map.items():
            if neuron_id in self.interneurons:
                interneuron = self.interneurons[neuron_id]
                interneuron.add_input(activation_vector[idx])
        
        # 5. 执行中间神经元的一步仿真
        for interneuron in self.interneurons.values():
            interneuron.step()
            
            # 更新激活向量
            idx = self.neuron_index_map[interneuron.neuron_id]
            activation_vector[idx] = interneuron.activation
        
        # 6. 将激活传播到运动神经元（再次通过连接矩阵）
        if self.plastic_matrix:
            activation_vector = np.dot(self.plastic_matrix.get_updated_matrix().T, activation_vector)
        else:
            activation_vector = np.dot(self.connection_matrix.T, activation_vector)
        
        # 7. 激活运动神经元
        for neuron_id, idx in self.neuron_index_map.items():
            if neuron_id in self.motor_neurons:
                motor_neuron = self.motor_neurons[neuron_id]
                motor_neuron.add_input(activation_vector[idx])
                
                # 执行一步仿真
                spike = motor_neuron.step()
                
                if spike or motor_neuron.activation > 0.3:  # 运动阈值
                    # 生成动作输出
                    action = {
                        'reflex_name': self.name,
                        'motor_neuron': neuron_id,
                        'activation': motor_neuron.activation,
                        'spike': spike,
                        'latency_ms': (time.time() - start_time) * 1000,
                        'timestamp': self.current_time
                    }
                    outputs.append(action)
        
        # 更新时间
        self.current_time += self.time_step
        
        return outputs
    
    def train_step(self, stimulus: Dict[str, float], 
                   reward_signal: float = 0.0):
        """
        训练步骤：应用刺激并可能根据奖励调整可塑性
        
        Args:
            stimulus: {感觉神经元ID: 刺激强度}
            reward_signal: 奖励信号（正或负）
        """
        # 触发反射
        outputs = self.trigger(stimulus)
        
        # 如果启用了可塑性，根据奖励调整
        if self.plastic_matrix and reward_signal != 0:
            # 获取当前激活状态
            activation_vector = np.zeros(len(self.neuron_ids))
            for neuron_id, idx in self.neuron_index_map.items():
                if neuron_id in self.sensory_neurons:
                    neuron = self.sensory_neurons[neuron_id]
                elif neuron_id in self.interneurons:
                    neuron = self.interneurons[neuron_id]
                elif neuron_id in self.motor_neurons:
                    neuron = self.motor_neurons[neuron_id]
                else:
                    continue
                    
                activation_vector[idx] = neuron.activation
            
            # 根据奖励调整递质水平（影响可塑性）
            if reward_signal > 0:
                # 正奖励：增加多巴胺
                self.plastic_matrix.nt_system.dopamine = min(1.0, 
                    self.plastic_matrix.nt_system.dopamine + 0.1)
            else:
                # 负奖励：增加皮质醇
                self.plastic_matrix.nt_system.cortisol = min(1.0,
                    self.plastic_matrix.nt_system.cortisol + 0.1)
        
        return outputs
    
    def get_connection_stats(self) -> Dict:
        """
        获取连接统计信息
        
        Returns:
            统计字典
        """
        if self.connection_matrix is None:
            return {}
        
        n_neurons = len(self.neuron_ids)
        n_connections = np.count_nonzero(self.connection_matrix)
        
        stats = {
            'n_neurons': n_neurons,
            'n_sensory': len(self.sensory_neurons),
            'n_interneurons': len(self.interneurons),
            'n_motor': len(self.motor_neurons),
            'n_connections': n_connections,
            'connection_density': n_connections / (n_neurons * n_neurons) if n_neurons > 0 else 0,
            'plasticity_enabled': self.plastic_matrix is not None
        }
        
        if self.plastic_matrix:
            stats.update(self.plastic_matrix.get_stats())
            
        return stats


class BioPhysicalReflexSystem:
    """
    生物物理反射系统：集成知识库和生物物理模型
    """
    
    def __init__(self, model_type: str = 'LIF'):
        """
        初始化生物物理反射系统
        
        Args:
            model_type: 'LIF' 或 'HH'
        """
        self.model_type = model_type
        self.reflex_arcs = {}
        self.knowledge_base = StructuredKnowledge()
        self.cognitive_shortcuts = {}
        
        # 可塑性全局矩阵（跨反射弧）
        self.global_plastic_matrix = None
        
        # 构建默认反射弧
        self._build_default_reflexes()
        
        print(f"✓ 生物物理反射系统初始化完成 (模型: {model_type})")
    
    def _build_default_reflexes(self):
        """构建默认的生物物理反射弧"""
        
        # 1. 经济稀缺性反射
        scarcity_reflex = BioPhysicalReflexArc('economic_scarcity', 'polysynaptic', self.model_type)
        
        # 感觉神经元
        scarcity_reflex.add_sensory_neuron('SEN-SCARCITY-001')
        
        # 中间神经元
        scarcity_reflex.add_interneuron('INT-ECON-001')
        
        # 运动神经元
        scarcity_reflex.add_motor_neuron('MOT-ACQUIRE-001')
        
        # 连接
        scarcity_reflex.connect('SEN-SCARCITY-001', 'INT-ECON-001', 0.7)
        scarcity_reflex.connect('INT-ECON-001', 'MOT-ACQUIRE-001', 0.9)
        
        # 启用可塑性
        scarcity_reflex.enable_plasticity()
        
        self.reflex_arcs['economic_scarcity'] = scarcity_reflex
        
        # 2. 逻辑一致性反射
        logic_reflex = BioPhysicalReflexArc('logical_consistency', 'monosynaptic', self.model_type)
        
        logic_reflex.add_sensory_neuron('SEN-CONTRADICT-001')
        logic_reflex.add_motor_neuron('MOT-CORRECT-001')
        logic_reflex.connect('SEN-CONTRADICT-001', 'MOT-CORRECT-001', 0.8)
        logic_reflex.enable_plasticity()
        
        self.reflex_arcs['logical_consistency'] = logic_reflex
        
        # 3. HFT模式识别反射
        hft_reflex = BioPhysicalReflexArc('hft_pattern_recognition', 'polysynaptic', self.model_type)
        
        hft_reflex.add_sensory_neuron('SEN-MOMENTUM-001')
        hft_reflex.add_sensory_neuron('SEN-ARBITRAGE-001')
        hft_reflex.add_sensory_neuron('SEN-LIQUIDITY-001')
        hft_reflex.add_interneuron('INT-PATTERN-001')
        hft_reflex.add_motor_neuron('MOT-TRADE-001')
        
        hft_reflex.connect('SEN-MOMENTUM-001', 'INT-PATTERN-001', 0.6)
        hft_reflex.connect('SEN-ARBITRAGE-001', 'INT-PATTERN-001', 0.7)
        hft_reflex.connect('SEN-LIQUIDITY-001', 'INT-PATTERN-001', 0.5)
        hft_reflex.connect('INT-PATTERN-001', 'MOT-TRADE-001', 0.9)
        hft_reflex.enable_plasticity()
        
        self.reflex_arcs['hft_pattern_recognition'] = hft_reflex
        
        # 4. 哲学存在反射
        existential_reflex = BioPhysicalReflexArc('existential_reflex', 'polysynaptic', self.model_type)
        
        existential_reflex.add_sensory_neuron('SEN-ANXIETY-001')
        existential_reflex.add_interneuron('INT-MEANING-001')
        existential_reflex.add_motor_neuron('MOT-MEANING-001')
        
        existential_reflex.connect('SEN-ANXIETY-001', 'INT-MEANING-001', 0.8)
        existential_reflex.connect('INT-MEANING-001', 'MOT-MEANING-001', 0.6)
        existential_reflex.enable_plasticity()
        
        self.reflex_arcs['existential_reflex'] = existential_reflex
    
    def process_stimulus_with_knowledge(self, stimulus_type: str, stimulus_data: Dict) -> List[Dict]:
        """
        使用知识库处理刺激（兼容原始接口）
        
        Args:
            stimulus_type: 刺激类型
            stimulus_data: 刺激数据
            
        Returns:
            动作输出列表
        """
        # 1. 根据刺激类型选择反射弧
        reflex_name = self._select_reflex(stimulus_type, stimulus_data)
        
        if reflex_name not in self.reflex_arcs:
            return []
        
        reflex = self.reflex_arcs[reflex_name]
        
        # 2. 从知识库获取相关概念
        relevant_concepts = self.knowledge_base.find_relevant_reflexes(stimulus_type)
        
        # 3. 准备刺激数据
        reflex_stimulus = {}
        
        if 'sensor' in stimulus_data and 'strength' in stimulus_data:
            # 新格式
            sensor_id = stimulus_data['sensor']
            strength = stimulus_data['strength']
            reflex_stimulus[sensor_id] = strength
        else:
            # 旧格式
            reflex_stimulus = {k: v for k, v in stimulus_data.items() 
                             if isinstance(v, (int, float)) and not k.startswith('_')}
        
        # 如果没有有效的刺激数据，尝试使用默认映射
        if not reflex_stimulus:
            default_mapping = {
                'market_signal': ('SEN-MOMENTUM-001', 0.7),
                'logical_contradiction': ('SEN-CONTRADICT-001', 0.6),
                'scarcity_signal': ('SEN-SCARCITY-001', 0.8),
                'existential_query': ('SEN-ANXIETY-001', 0.5),
                'general': ('SEN-SCARCITY-001', 0.4)
            }
            
            if stimulus_type in default_mapping:
                sensor_id, strength = default_mapping[stimulus_type]
                reflex_stimulus[sensor_id] = strength
            else:
                # 尝试所有感觉神经元
                for sensor_id in reflex.sensory_neurons:
                    reflex_stimulus[sensor_id] = 0.5
        
        # 4. 增强刺激数据（添加知识上下文）
        enhanced_stimulus = reflex_stimulus.copy()
        if relevant_concepts:
            primary_concept = relevant_concepts[0]
            enhanced_stimulus['knowledge_context'] = primary_concept
        
        # 5. 触发反射
        outputs = reflex.trigger(reflex_stimulus)
        
        # 6. 添加知识上下文到输出
        for output in outputs:
            if relevant_concepts:
                output['knowledge_context'] = relevant_concepts[:3]  # 前3个概念
            output['stimulus_type'] = stimulus_type
        
        return outputs
    
    def _select_reflex(self, stimulus_type: str, stimulus_data: Dict) -> str:
        """
        根据刺激类型选择反射弧
        
        Args:
            stimulus_type: 刺激类型
            stimulus_data: 刺激数据
            
        Returns:
            反射弧名称
        """
        # 简单映射
        reflex_mapping = {
            'market_signal': 'hft_pattern_recognition',
            'scarcity_signal': 'economic_scarcity',
            'logical_contradiction': 'logical_consistency',
            'existential_query': 'existential_reflex'
        }
        
        if stimulus_type in reflex_mapping:
            return reflex_mapping[stimulus_type]
        
        # 尝试基于数据内容推断
        if 'market' in stimulus_type.lower() or 'trade' in stimulus_type.lower():
            return 'hft_pattern_recognition'
        elif 'scarcity' in stimulus_type.lower() or 'resource' in stimulus_type.lower():
            return 'economic_scarcity'
        elif 'logic' in stimulus_type.lower() or 'contradiction' in stimulus_type.lower():
            return 'logical_consistency'
        elif 'existential' in stimulus_type.lower() or 'meaning' in stimulus_type.lower():
            return 'existential_reflex'
        
        # 默认
        return 'economic_scarcity'
    
    def train(self, n_iterations: int = 100, 
              stimulus_generator: Optional[Callable] = None):
        """
        训练反射系统
        
        Args:
            n_iterations: 训练迭代次数
            stimulus_generator: 刺激生成器函数
        """
        print(f"开始训练反射系统 ({n_iterations}次迭代)...")
        
        # 默认刺激生成器
        if stimulus_generator is None:
            def default_stimulus_generator(iter_num):
                stimulus_types = [
                    'market_signal',
                    'scarcity_signal', 
                    'logical_contradiction',
                    'existential_query'
                ]
                stype = stimulus_types[iter_num % len(stimulus_types)]
                
                # 生成随机刺激强度
                strength = 0.3 + 0.4 * (iter_num % 10) / 10.0
                
                # 确定传感器ID
                sensor_map = {
                    'market_signal': 'SEN-MOMENTUM-001',
                    'scarcity_signal': 'SEN-SCARCITY-001',
                    'logical_contradiction': 'SEN-CONTRADICT-001',
                    'existential_query': 'SEN-ANXIETY-001'
                }
                
                sensor_id = sensor_map.get(stype, 'SEN-SCARCITY-001')
                
                return {
                    'stimulus_type': stype,
                    'stimulus_data': {'sensor': sensor_id, 'strength': strength}
                }
            
            stimulus_generator = default_stimulus_generator
        
        # 训练循环
        for i in range(n_iterations):
            # 生成刺激
            stimulus_info = stimulus_generator(i)
            stype = stimulus_info['stimulus_type']
            sdata = stimulus_info['stimulus_data']
            
            # 处理刺激
            outputs = self.process_stimulus_with_knowledge(stype, sdata)
            
            # 计算奖励（简单：如果有输出则正奖励）
            reward = 0.1 if outputs else -0.05
            
            # 获取对应的反射弧
            reflex_name = self._select_reflex(stype, sdata)
            if reflex_name in self.reflex_arcs:
                reflex = self.reflex_arcs[reflex_name]
                
                # 应用训练步骤
                reflex.train_step(
                    {sdata['sensor']: sdata['strength']} if 'sensor' in sdata else sdata,
                    reward
                )
            
            # 进度报告
            if (i + 1) % 20 == 0:
                print(f"  训练进度: {i+1}/{n_iterations}")
        
        print("✓ 训练完成")
    
    def get_system_stats(self) -> Dict:
        """
        获取系统统计信息
        
        Returns:
            统计字典
        """
        stats = {
            'total_reflexes': len(self.reflex_arcs),
            'model_type': self.model_type,
            'reflex_stats': {}
        }
        
        # 收集每个反射弧的统计信息
        for name, reflex in self.reflex_arcs.items():
            stats['reflex_stats'][name] = reflex.get_connection_stats()
        
        return stats


# 测试函数
def test_biophysical_reflex():
    """测试生物物理反射系统"""
    print("=== 测试生物物理反射系统 ===")
    
    # 创建LIF模型系统
    system = BioPhysicalReflexSystem(model_type='LIF')
    
    # 测试处理刺激
    test_stimulus = {
        'stimulus_type': 'market_signal',
        'stimulus_data': {'sensor': 'SEN-MOMENTUM-001', 'strength': 0.8}
    }
    
    outputs = system.process_stimulus_with_knowledge(
        test_stimulus['stimulus_type'],
        test_stimulus['stimulus_data']
    )
    
    print(f"刺激处理结果: {len(outputs)} 个输出")
    for output in outputs:
        print(f"  - {output['motor_neuron']}: 激活={output['activation']:.3f}, 发放={output['spike']}")
    
    # 获取系统统计
    stats = system.get_system_stats()
    print(f"系统统计:")
    print(f"  - 反射弧数量: {stats['total_reflexes']}")
    print(f"  - 模型类型: {stats['model_type']}")
    
    # 训练系统
    system.train(n_iterations=50)
    
    print("测试完成")


if __name__ == "__main__":
    test_biophysical_reflex()