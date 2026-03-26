"""
Leaky Integrate-and-Fire (LIF) 神经元模型
实现标准LIF方程：τ dV/dt = -(V - V_rest) + R * I_ext
"""

import math
from typing import Optional, Callable, List
import numpy as np

class LIFNeuron:
    """
    Leaky Integrate-and-Fire 神经元
    
    参数:
    - tau: 膜时间常数 (ms)
    - R: 膜电阻 (MΩ)
    - V_rest: 静息电位 (mV)
    - V_threshold: 阈值电位 (mV)
    - V_reset: 重置电位 (mV)
    - dt: 积分步长 (ms)
    """
    
    def __init__(self,
                 tau: float = 10.0,        # 膜时间常数 (ms)
                 R: float = 10.0,          # 膜电阻 (MΩ)
                 V_rest: float = -65.0,    # 静息电位 (mV)
                 V_threshold: float = -50.0, # 阈值电位 (mV)
                 V_reset: float = -70.0,   # 重置电位 (mV)
                 dt: float = 0.1):         # 积分步长 (ms)
        """
        初始化LIF神经元
        
        Args:
            tau: 膜时间常数 (ms)
            R: 膜电阻 (MΩ)
            V_rest: 静息电位 (mV)
            V_threshold: 阈值电位 (mV)
            V_reset: 重置电位 (mV)
            dt: 积分步长 (ms)
        """
        # 电生理参数
        self.tau = tau
        self.R = R
        self.V_rest = V_rest
        self.V_threshold = V_threshold
        self.V_reset = V_reset
        self.dt = dt
        
        # 状态变量
        self.V = V_rest  # 膜电位 (mV)
        self.t = 0.0     # 当前时间 (ms)
        self.spike_count = 0  # 发放次数
        
        # 外部电流函数 (默认为0)
        self.I_ext_func = lambda t: 0.0
        
        # 历史记录
        self.V_history = []
        self.I_ext_history = []
        self.time_history = []
        self.spike_times = []  # 发放时间列表
        
        # 记录初始状态
        self._record_state()
    
    def set_I_ext(self, I_ext_func: Callable[[float], float]) -> None:
        """
        设置外部电流函数
        
        Args:
            I_ext_func: 函数 I_ext(t) -> 电流 (pA)
        """
        self.I_ext_func = I_ext_func
    
    def set_I_ext_constant(self, I_const: float) -> None:
        """
        设置恒定的外部电流
        
        Args:
            I_const: 恒定电流 (pA)
        """
        self.I_ext_func = lambda t: I_const
    
    def _derivative(self, V: float, I_ext: float) -> float:
        """
        计算膜电位导数 dV/dt
        
        Args:
            V: 膜电位 (mV)
            I_ext: 外部电流 (pA)
            
        Returns:
            dV/dt
        """
        # LIF方程: τ dV/dt = -(V - V_rest) + R * I_ext
        dVdt = (-(V - self.V_rest) + self.R * I_ext) / self.tau
        return dVdt
    
    def _euler_step(self) -> bool:
        """
        执行一步欧拉积分，返回是否发放
        
        Returns:
            True if spike occurred, False otherwise
        """
        # 获取当前外部电流
        I_ext = self.I_ext_func(self.t)
        
        # 计算导数
        dVdt = self._derivative(self.V, I_ext)
        
        # 欧拉积分
        self.V += dVdt * self.dt
        
        # 检查是否发放
        spike_occurred = False
        if self.V >= self.V_threshold:
            # 发放脉冲
            spike_occurred = True
            self.spike_count += 1
            self.spike_times.append(self.t)
            
            # 重置电位
            self.V = self.V_reset
        
        # 更新时间
        self.t += self.dt
        
        return spike_occurred
    
    def _record_state(self) -> None:
        """记录当前状态到历史"""
        self.V_history.append(self.V)
        self.I_ext_history.append(self.I_ext_func(self.t))
        self.time_history.append(self.t)
    
    def step(self) -> bool:
        """
        执行一步仿真并记录状态
        
        Returns:
            True if spike occurred, False otherwise
        """
        spike_occurred = self._euler_step()
        self._record_state()
        return spike_occurred
    
    def simulate(self, duration: float,
                 I_ext_func: Optional[Callable[[float], float]] = None) -> List[float]:
        """
        仿真指定时长
        
        Args:
            duration: 仿真时长 (ms)
            I_ext_func: 可选的外部电流函数，会覆盖当前设置
            
        Returns:
            发放时间列表 (ms)
        """
        if I_ext_func is not None:
            self.I_ext_func = I_ext_func
        
        # 计算步数
        steps = int(duration / self.dt)
        
        # 执行仿真
        spikes = []
        for _ in range(steps):
            if self.step():
                spikes.append(self.t)
        
        return spikes
    
    def reset(self, V: Optional[float] = None,
              t: Optional[float] = None) -> None:
        """
        重置神经元状态
        
        Args:
            V: 可选的新膜电位 (mV)，默认使用 V_rest
            t: 可选的新时间 (ms)，默认为0
        """
        self.V = V if V is not None else self.V_rest
        self.t = t if t is not None else 0.0
        self.spike_count = 0
        self.spike_times = []
        
        # 清空历史
        self.V_history = []
        self.I_ext_history = []
        self.time_history = []
        
        # 记录初始状态
        self._record_state()
    
    def get_firing_rate(self, window_ms: float = 1000.0) -> float:
        """
        计算发放率 (Hz)
        
        Args:
            window_ms: 时间窗口 (ms)，默认1秒
            
        Returns:
            发放率 (Hz)
        """
        if len(self.spike_times) < 2:
            return 0.0
        
        # 获取最近窗口内的发放次数
        recent_spikes = [st for st in self.spike_times if st > self.t - window_ms]
        if not recent_spikes:
            return 0.0
        
        # 计算发放率
        spike_count = len(recent_spikes)
        rate = spike_count / (window_ms / 1000.0)  # 转换为Hz
        return rate
    
    def get_state(self) -> dict:
        """
        获取当前状态
        
        Returns:
            状态字典
        """
        return {
            'V': self.V,
            't': self.t,
            'spike_count': self.spike_count,
            'firing_rate': self.get_firing_rate(),
            'spike_times': self.spike_times[-10:] if self.spike_times else []  # 最近10次发放
        }


class LIFPopulation:
    """
    LIF神经元群体
    """
    
    def __init__(self, n_neurons: int, **kwargs):
        """
        初始化LIF神经元群体
        
        Args:
            n_neurons: 神经元数量
            **kwargs: 传递给LIFNeuron构造函数的参数
        """
        self.n_neurons = n_neurons
        self.neurons = [LIFNeuron(**kwargs) for _ in range(n_neurons)]
        
        # 连接矩阵 (全连接)
        self.weights = np.zeros((n_neurons, n_neurons))
        
    def set_weights(self, weights: np.ndarray):
        """
        设置连接权重矩阵
        
        Args:
            weights: 权重矩阵 (n_neurons x n_neurons)
        """
        if weights.shape != (self.n_neurons, self.n_neurons):
            raise ValueError(f"权重矩阵形状应为 ({self.n_neurons}, {self.n_neurons})")
        self.weights = weights
    
    def step(self, external_inputs: Optional[np.ndarray] = None) -> np.ndarray:
        """
        执行一步群体仿真
        
        Args:
            external_inputs: 外部输入向量 (n_neurons,)，可选
            
        Returns:
            发放向量 (bool array)
        """
        # 收集当前发放
        spikes = np.zeros(self.n_neurons, dtype=bool)
        
        # 计算每个神经元的突触输入
        synaptic_inputs = np.zeros(self.n_neurons)
        
        # 如果提供了外部输入，则应用
        if external_inputs is not None:
            synaptic_inputs += external_inputs
        
        # 更新每个神经元
        for i in range(self.n_neurons):
            # 设置外部电流（包括突触输入）
            total_input = synaptic_inputs[i]
            self.neurons[i].set_I_ext_constant(total_input)
            
            # 执行一步
            spike = self.neurons[i].step()
            spikes[i] = spike
            
            # 如果发放，将发放传播到其他神经元
            if spike:
                # 发放神经元的输出权重加到其他神经元的输入上
                synaptic_inputs += self.weights[i, :] * 1.0  # 发放强度为1
        
        return spikes
    
    def simulate(self, duration: float, 
                 external_inputs: Optional[np.ndarray] = None) -> np.ndarray:
        """
        仿真群体指定时长
        
        Args:
            duration: 仿真时长 (ms)
            external_inputs: 外部输入矩阵 (n_neurons x steps)，可选
            
        Returns:
            发放矩阵 (n_neurons x steps, bool)
        """
        steps = int(duration / self.neurons[0].dt)
        
        # 如果外部输入是向量，则扩展为矩阵
        if external_inputs is not None and external_inputs.ndim == 1:
            external_inputs = np.tile(external_inputs[:, np.newaxis], (1, steps))
        
        spike_matrix = np.zeros((self.n_neurons, steps), dtype=bool)
        
        for t in range(steps):
            # 获取当前时间步的外部输入
            ext_input = None
            if external_inputs is not None:
                ext_input = external_inputs[:, t]
            
            # 执行一步
            spikes = self.step(ext_input)
            spike_matrix[:, t] = spikes
        
        return spike_matrix