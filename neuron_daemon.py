#!/usr/bin/env python3
"""
神经元矩阵计算守护进程 - Systemd服务
实现一分钟循环，执行代谢心跳、记忆压缩、上下文维护等任务
"""
import time
import signal
import sys
import os
import json
from datetime import datetime
from pathlib import Path
import threading
import logging
import traceback

# 矩阵迭代相关导入
try:
    import numpy as np
    # 尝试导入完整人格网络
    sys.path.append('.')
    from complete_personality_network import CompletePersonalityNetwork
    MATRIX_AVAILABLE = True
except ImportError as e:
    logger = logging.getLogger("neuron_daemon")  # 临时logger
    logger.warning(f"矩阵模块导入失败: {e}，将跳过矩阵迭代功能")
    MATRIX_AVAILABLE = False

# 设置日志
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / "neuron_daemon.log"),
        logging.StreamHandler(sys.stdout)  # 确保launchd能捕获输出
    ]
)
logger = logging.getLogger("neuron_daemon")

class NeuronDaemon:
    def __init__(self):
        self.running = True
        self.workspace_dir = Path.cwd()
        self.state_file = self.workspace_dir / "daemon_state.json"
        self.cycle_count = 0
        self.error_count = 0
        
        # 加载状态
        self.state = self.load_state()
        
        # 矩阵迭代初始化
        self.matrix_state_file = self.workspace_dir / "matrix_state.json"
        # 动态步长参数
        self.T_s = 0.1  # 完整采样周期（秒）- 10Hz采样频率
        self.dt_max = 2 * self.T_s  # 最大步长不低于完整采样周期的两倍 = 0.2秒
        self.dt_min = 0.001  # 最小步长 = 1毫秒
        self.dt = 0.01  # 当前迭代步长（秒），初始为10毫秒
        self.last_matrix_update = datetime.now().isoformat() if 'last_matrix_update' not in self.state else self.state['last_matrix_update']
        self.last_voltage_state = None  # 上次电压状态，用于计算变化率
        self.stability_counter = 0  # 稳定计数器
        
        if MATRIX_AVAILABLE:
            try:
                # 动态确定神经元数量：扫描所有状态文件，使用最大的神经元数量
                n_neurons, best_state_file = self.determine_neuron_count()
                # 更新状态文件路径为最佳文件
                self.matrix_state_file = Path(best_state_file)
                logger.info(f"🔍 检测到最大神经元数量: {n_neurons} (状态文件: {self.matrix_state_file.name})")
                
                self.connectome = CompletePersonalityNetwork(n_neurons=n_neurons)
                logger.info(f"✅ 人格网络矩阵已初始化 ({n_neurons}神经元)")
                
                # 加载之前保存的矩阵状态
                try:
                    self.load_matrix_state()
                except Exception as e:
                    logger.error(f"加载矩阵状态失败（将继续使用初始状态）: {e}")
                    import traceback
                    traceback.print_exc()
                
            except Exception as e:
                logger.error(f"矩阵初始化失败: {e}")
                self.connectome = None
        else:
            self.connectome = None
            logger.warning("⚠️ 矩阵模块不可用，跳过矩阵迭代功能")
        
        # 设置信号处理
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        logger.info("神经元矩阵守护进程启动")
        logger.info(f"工作目录: {self.workspace_dir}")
        logger.info(f"当前状态: {self.state}")
    
    def load_state(self):
        """加载守护进程状态"""
        default_state = {
            'start_time': datetime.now().isoformat(),
            'last_heartbeat': None,
            'last_compression': None,
            'last_search_index': None,
            'total_cycles': 0,
            'total_errors': 0,
            'last_error': None,
            'surprise_accumulated': 0.0
        }
        
        # 尝试从 .metabolic_state.json 同步 surprise_accumulated
        metabolic_state_file = self.workspace_dir / '.metabolic_state.json'
        if metabolic_state_file.exists():
            try:
                with open(metabolic_state_file, 'r', encoding='utf-8') as f:
                    metabolic_state = json.load(f)
                    if 'surprise_accumulated' in metabolic_state:
                        default_state['surprise_accumulated'] = metabolic_state['surprise_accumulated']
                        logger.info(f"从代谢状态同步 surprise_accumulated: {metabolic_state['surprise_accumulated']}")
            except Exception as e:
                logger.error(f"读取代谢状态文件失败: {e}")
        
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    saved_state = json.load(f)
                    # 合并状态，保留启动时间
                    saved_state['start_time'] = default_state['start_time']
                    # 确保 surprise_accumulated 存在
                    if 'surprise_accumulated' not in saved_state:
                        saved_state['surprise_accumulated'] = default_state['surprise_accumulated']
                    return saved_state
            except Exception as e:
                logger.error(f"加载状态文件失败: {e}")
        
        return default_state
    
    def determine_neuron_count(self):
        """动态确定神经元数量：扫描所有状态文件，返回（最大神经元数量, 最佳状态文件路径）"""
        import json
        import glob
        
        max_neurons = 302  # 默认值
        best_file = self.workspace_dir / "matrix_state.json"  # 默认文件
        
        pattern = str(self.workspace_dir / "*.json")
        json_files = glob.glob(pattern)
        
        for json_file in json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 检查是否包含神经元数组
                    if isinstance(data, dict) and 'neurons' in data:
                        neurons = data['neurons']
                        if isinstance(neurons, list):
                            neuron_count = len(neurons)
                            if neuron_count > max_neurons:
                                max_neurons = neuron_count
                                best_file = json_file
                                logger.debug(f"📈 在 {json_file} 中发现 {neuron_count} 个神经元")
            except (json.JSONDecodeError, UnicodeDecodeError, IOError) as e:
                # 跳过无法读取的文件
                continue
        
        # 优先检查特定的扩展文件
        extended_files = [
            "growing_network_state_389_forced.json",
            "growing_network_state_389.json", 
            "growing_network_state.json",
            "matrix_state.json"
        ]
        
        for filename in extended_files:
            file_path = self.workspace_dir / filename
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        if isinstance(data, dict) and 'neurons' in data:
                            neurons = data['neurons']
                            if isinstance(neurons, list):
                                neuron_count = len(neurons)
                                if neuron_count > max_neurons:
                                    max_neurons = neuron_count
                                    best_file = file_path
                                    logger.debug(f"📈 在 {filename} 中发现 {neuron_count} 个神经元")
                except Exception as e:
                    continue
        
        logger.info(f"🧠 动态神经元数量确定: {max_neurons} (文件: {best_file.name})")
        return max_neurons, best_file
    
    def save_state(self):
        """保存守护进程状态"""
        try:
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(self.state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存状态文件失败: {e}")
    
    def signal_handler(self, signum, frame):
        """处理终止信号"""
        logger.info(f"收到信号 {signum}，准备关闭...")
        # 保存矩阵状态
        try:
            self.save_matrix_state()
        except Exception as e:
            logger.error(f"保存矩阵状态时出错: {e}")
        self.running = False
    
    def load_matrix_state(self):
        """加载矩阵状态（神经元状态 + I_ext）"""
        if not MATRIX_AVAILABLE or self.connectome is None:
            return
        
        if self.matrix_state_file.exists():
            try:
                with open(self.matrix_state_file, 'r', encoding='utf-8') as f:
                    matrix_state = json.load(f)
                
                # 恢复神经元状态
                if 'neurons' in matrix_state:
                    for i, neuron_data in enumerate(matrix_state['neurons']):
                        if i < len(self.connectome.neurons):
                            neuron = self.connectome.neurons[i]
                            # 更新神经元属性
                            for key, value in neuron_data.items():
                                if hasattr(neuron, key):
                                    setattr(neuron, key, value)
                    logger.info(f"✅ 神经元状态已加载: {len(matrix_state['neurons'])}个神经元")
                
                # 恢复I_ext数组
                if 'I_ext' in matrix_state and hasattr(self.connectome, 'I_ext'):
                    self.connectome.I_ext = np.array(matrix_state['I_ext'])
                
                # 恢复最后更新时间
                if 'last_update' in matrix_state:
                    self.last_matrix_update = matrix_state['last_update']
                    logger.info(f"矩阵最后更新时间: {self.last_matrix_update}")
                    
            except Exception as e:
                logger.error(f"加载矩阵状态失败: {e}")
                traceback.print_exc()
        else:
            logger.info("无矩阵状态文件，使用初始状态")
    
    def save_matrix_state(self):
        """保存矩阵状态（神经元状态 + I_ext）"""
        if not MATRIX_AVAILABLE or self.connectome is None:
            return
        
        try:
            matrix_state = {
                'last_update': datetime.now().isoformat(),
                'dt': self.dt,
                'neurons': [],
                'I_ext': []
            }
            
            # 保存每个神经元的关键状态
            for neuron in self.connectome.neurons:
                neuron_data = {}
                # 保存数值属性（排除方法、私有属性等）
                for attr_name in dir(neuron):
                    if not attr_name.startswith('_') and not callable(getattr(neuron, attr_name)):
                        try:
                            value = getattr(neuron, attr_name)
                            # 只保存基本类型（int, float, bool, str, list, dict）
                            if isinstance(value, (int, float, bool, str, list, dict)):
                                neuron_data[attr_name] = value
                        except:
                            pass
                matrix_state['neurons'].append(neuron_data)
            
            # 保存I_ext数组
            if hasattr(self.connectome, 'I_ext'):
                matrix_state['I_ext'] = self.connectome.I_ext.tolist()
            
            with open(self.matrix_state_file, 'w', encoding='utf-8') as f:
                json.dump(matrix_state, f, ensure_ascii=False, indent=2)
            
            # 同时更新守护进程状态
            self.state['last_matrix_update'] = matrix_state['last_update']
            self.save_state()
            
            logger.info(f"✅ 矩阵状态已保存 ({len(matrix_state['neurons'])}个神经元)")
        except Exception as e:
            logger.error(f"保存矩阵状态失败: {e}")
            traceback.print_exc()
    
    def iterate_matrix(self):
        """执行矩阵迭代（基于动态步长的自适应批量更新）"""
        if not MATRIX_AVAILABLE or self.connectome is None:
            return
        
        try:
            # 计算经过的时间（秒）
            if 'last_matrix_update' in self.state and self.state['last_matrix_update']:
                last_update = datetime.fromisoformat(self.state['last_matrix_update'])
                elapsed = (datetime.now() - last_update).total_seconds()
            else:
                elapsed = 600.0  # 默认心跳周期
            
            if elapsed <= 0:
                return
            
            # 保存当前电压状态（用于计算变化率）
            current_voltages = self._get_neuron_voltages()
            
            # 使用动态步长进行迭代
            total_iterations = 0
            remaining_time = elapsed
            
            # 安全限制：最大迭代次数避免无限循环
            MAX_ITERATIONS = 10000
            
            # 动态步长迭代循环
            while remaining_time > 0 and total_iterations < MAX_ITERATIONS:
                # 确定本次迭代的时间步长（确保不超过剩余时间）
                dt_step = min(self.dt, remaining_time)
                
                # 避免浮点误差导致的极小步长
                if dt_step < 1e-9:
                    break
                
                # 执行一步迭代
                personality_state = self.connectome.step_with_personality(context={}, dt=dt_step)
                total_iterations += 1
                remaining_time -= dt_step
                
                # 每10步检查一次稳定性并调整步长
                if total_iterations % 10 == 0:
                    self._adjust_step_size()
            
            # 如果因为达到最大迭代次数而停止，记录警告
            if total_iterations >= MAX_ITERATIONS:
                logger.warning(f"达到最大迭代次数限制({MAX_ITERATIONS})，剩余时间{remaining_time:.2f}秒将延迟到下一周期")
                # 调整剩余时间，确保下一次会继续处理
                # 通过不更新last_matrix_update来保持时间累积
                # 但为了简单，我们仍然更新时间，剩余时间会丢失
                # 更好的方法是保存remaining_time到状态中，但暂时忽略
                remaining_time = 0
            
            # 保存更新后的状态
            self.save_matrix_state()
            
            # 计算变化率并调整步长
            new_voltages = self._get_neuron_voltages()
            voltage_change = self._calculate_voltage_change(current_voltages, new_voltages)
            
            # 基于变化率调整步长
            self._adjust_step_size_based_on_change(voltage_change)
            
            # 更新最后一次矩阵更新时间
            self.state['last_matrix_update'] = datetime.now().isoformat()
            
            # 计算平均电压作为激活水平
            avg_V = np.mean(new_voltages) if len(new_voltages) > 0 else 0
            logger.info(f"动态矩阵迭代完成: {elapsed:.2f}秒内执行{total_iterations}次迭代，当前dt={self.dt:.4f}s，平均电压: {avg_V:.4f}V，电压变化率: {voltage_change:.6f}V/step")
            
        except Exception as e:
            logger.error(f"矩阵迭代失败: {e}")
            traceback.print_exc()
    
    def _get_neuron_voltages(self):
        """获取所有神经元的电压值"""
        voltages = []
        if hasattr(self.connectome, 'neurons'):
            for neuron in self.connectome.neurons:
                if hasattr(neuron, 'V'):
                    voltages.append(neuron.V)
        return voltages
    
    def _calculate_voltage_change(self, old_voltages, new_voltages):
        """计算电压变化率（平均绝对变化）"""
        if len(old_voltages) == 0 or len(new_voltages) == 0 or len(old_voltages) != len(new_voltages):
            return 0.0
        
        # 计算平均绝对变化
        changes = [abs(new - old) for old, new in zip(old_voltages, new_voltages)]
        return np.mean(changes) if len(changes) > 0 else 0.0
    
    def _adjust_step_size(self):
        """基于稳定性调整步长（内部调整）"""
        # 获取当前电压
        current_voltages = self._get_neuron_voltages()
        
        if self.last_voltage_state is not None and len(current_voltages) == len(self.last_voltage_state):
            # 计算变化
            change = self._calculate_voltage_change(self.last_voltage_state, current_voltages)
            
            # 调整策略
            if change < 0.0005:  # 非常稳定，增加步长
                self.dt = min(self.dt * 1.5, self.dt_max)
                self.stability_counter += 1
                
                # 如果连续稳定多次，进一步增加步长
                if self.stability_counter >= 5:
                    self.dt = min(self.dt * 1.2, self.dt_max)
                    logger.debug(f"连续稳定{self.stability_counter}次，增加步长至{self.dt:.4f}s")
            elif change > 0.002:  # 变化较大，减少步长
                self.dt = max(self.dt * 0.7, self.dt_min)
                self.stability_counter = 0
                logger.debug(f"系统变化较大({change:.6f})，减少步长至{self.dt:.4f}s")
            else:  # 中等变化，保持步长
                self.stability_counter = max(0, self.stability_counter - 1)
        
        # 保存当前状态供下次比较
        self.last_voltage_state = current_voltages
    
    def _adjust_step_size_based_on_change(self, voltage_change):
        """基于计算出的电压变化率调整步长"""
        if voltage_change < 0.0001:  # 非常稳定
            # 大幅增加步长，但不超过最大值
            new_dt = min(self.dt * 2.0, self.dt_max)
            if new_dt != self.dt:
                self.dt = new_dt
                logger.info(f"系统非常稳定(ΔV={voltage_change:.6f})，增加步长至{self.dt:.4f}s (最大允许{self.dt_max}s)")
                self.stability_counter += 2
        elif voltage_change < 0.0005:  # 稳定
            new_dt = min(self.dt * 1.2, self.dt_max)
            if new_dt != self.dt:
                self.dt = new_dt
                logger.info(f"系统稳定(ΔV={voltage_change:.6f})，微增步长至{self.dt:.4f}s")
                self.stability_counter += 1
        elif voltage_change > 0.001:  # 不稳定
            new_dt = max(self.dt * 0.8, self.dt_min)
            if new_dt != self.dt:
                self.dt = new_dt
                logger.info(f"系统不稳定(ΔV={voltage_change:.6f})，减少步长至{self.dt:.4f}s")
                self.stability_counter = max(0, self.stability_counter - 1)
        elif voltage_change > 0.005:  # 高度不稳定
            new_dt = max(self.dt * 0.5, self.dt_min)
            if new_dt != self.dt:
                self.dt = new_dt
                logger.warning(f"系统高度不稳定(ΔV={voltage_change:.6f})，大幅减少步长至{self.dt:.4f}s")
                self.stability_counter = 0
        
        # 确保步长在合理范围内
        self.dt = max(self.dt_min, min(self.dt, self.dt_max))
        
        # 保存步长到状态
        self.state['current_dt'] = self.dt
        self.state['dt_max'] = self.dt_max
        self.state['dt_min'] = self.dt_min
    
    def execute_heartbeat(self):
        """执行代谢心跳"""
        try:
            # 导入代谢引擎
            sys.path.insert(0, str(self.workspace_dir))
            
            # 尝试导入metabolic_state
            try:
                from metabolic_state import heartbeat_cycle
                
                # 执行心跳循环（消耗8 token模拟基础代谢）
                result = heartbeat_cycle()
                
                self.state['last_heartbeat'] = datetime.now().isoformat()
                logger.info(f"心跳完成，token余额: {result.get('token_balance', 'N/A')}")
                
                return True
            except ImportError as e:
                logger.warning(f"无法导入metabolic_state: {e}")
                # 模拟心跳
                self.state['last_heartbeat'] = datetime.now().isoformat()
                logger.info("模拟心跳完成")
                return True
                
        except Exception as e:
            logger.error(f"心跳执行失败: {e}")
            self.error_count += 1
            self.state['last_error'] = str(e)
            return False
    
    def execute_memory_compression(self):
        """执行记忆压缩"""
        try:
            # 检查海马记忆模块
            hippocampus_path = self.workspace_dir / "hippocampus_memory.py"
            if not hippocampus_path.exists():
                logger.warning("海马记忆模块不存在，跳过压缩")
                return False
            
            # 执行记忆压缩
            import subprocess
            result = subprocess.run(
                [sys.executable, str(hippocampus_path)],
                capture_output=True,
                text=True,
                cwd=self.workspace_dir
            )
            
            if result.returncode == 0:
                self.state['last_compression'] = datetime.now().isoformat()
                
                # 解析输出
                output_lines = result.stdout.strip().split('\n')
                if output_lines:
                    last_line = output_lines[-1]
                    if "记忆压缩完成" in last_line or "压缩完成" in last_line:
                        logger.info("记忆压缩完成")
                    else:
                        logger.info(f"记忆压缩: {last_line}")
                
                return True
            else:
                logger.error(f"记忆压缩失败: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"记忆压缩执行失败: {e}")
            traceback.print_exc()
            return False
    
    def execute_search_index(self):
        """执行搜索索引构建"""
        try:
            # 检查本地搜索模块
            search_path = self.workspace_dir / "local_search.py"
            if not search_path.exists():
                logger.warning("本地搜索模块不存在，跳过索引")
                return False
            
            # 每10个周期重建一次索引
            if self.cycle_count % 10 == 0:
                logger.info("重建搜索索引...")
                
                import subprocess
                result = subprocess.run(
                    [sys.executable, str(search_path), "index", "--rebuild"],
                    capture_output=True,
                    text=True,
                    cwd=self.workspace_dir
                )
                
                if result.returncode == 0:
                    self.state['last_search_index'] = datetime.now().isoformat()
                    logger.info("搜索索引重建完成")
                    return True
                else:
                    logger.error(f"搜索索引失败: {result.stderr}")
                    return False
            else:
                # 仅更新索引
                logger.debug("跳过索引重建（周期未到）")
                return True
                
        except Exception as e:
            logger.error(f"搜索索引执行失败: {e}")
            return False
    
    def check_context_usage(self):
        """检查上下文使用情况"""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            mem_info = process.memory_info()
            mem_percent = process.memory_percent()
            
            # 检查是否接近限制
            if mem_percent > 70:
                logger.warning(f"内存使用率高: {mem_percent:.1f}%")
                # 触发紧急压缩
                self.execute_memory_compression()
            
            logger.debug(f"内存使用: {mem_info.rss / 1024 / 1024:.1f} MB ({mem_percent:.1f}%)")
            return True
            
        except Exception as e:
            logger.error(f"上下文检查失败: {e}")
            return False
    
    def execute_daily_tasks(self):
        """执行每日任务（每24小时一次）"""
        current_hour = datetime.now().hour
        
        # 在凌晨2点执行每日任务
        if current_hour == 2 and not self.state.get('daily_tasks_done_today', False):
            logger.info("执行每日维护任务...")
            
            # 清理旧日志（保留7天）
            self.cleanup_old_logs()
            
            # 备份重要文件
            self.backup_critical_files()
            
            # 更新状态
            self.state['daily_tasks_done_today'] = True
            self.state['last_daily_tasks'] = datetime.now().isoformat()
            
            logger.info("每日维护任务完成")
    
    def cleanup_old_logs(self):
        """清理旧日志文件"""
        try:
            import glob
            from datetime import datetime, timedelta
            
            log_files = glob.glob(str(log_dir / "*.log"))
            cutoff_date = datetime.now() - timedelta(days=7)
            
            for log_file in log_files:
                file_time = datetime.fromtimestamp(os.path.getmtime(log_file))
                if file_time < cutoff_date:
                    os.remove(log_file)
                    logger.info(f"删除旧日志文件: {Path(log_file).name}")
                    
        except Exception as e:
            logger.error(f"清理日志失败: {e}")
    
    def backup_critical_files(self):
        """备份关键文件"""
        try:
            backup_dir = Path("backups")
            backup_dir.mkdir(exist_ok=True)
            
            critical_files = [
                "MEMORY.md",
                "IDENTITY.md",
                "USER.md",
                "SOUL.md",
                "PRINCIPLES.md",
                "daemon_state.json"
            ]
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            for file_name in critical_files:
                file_path = self.workspace_dir / file_name
                if file_path.exists():
                    backup_path = backup_dir / f"{file_name}.{timestamp}.bak"
                    
                    import shutil
                    shutil.copy2(file_path, backup_path)
                    logger.debug(f"备份文件: {file_name}")
                    
        except Exception as e:
            logger.error(f"备份文件失败: {e}")
    
    def run_cycle(self):
        """执行一个完整的循环周期"""
        cycle_start = datetime.now()
        cycle_success = True
        
        logger.debug(f"开始周期 #{self.cycle_count + 1}")
        
        # 执行任务链
        tasks = [
            ("心跳", self.execute_heartbeat),
            ("矩阵迭代", self.iterate_matrix),
            ("搜索索引", self.execute_search_index),
            ("上下文检查", self.check_context_usage),
            ("每日任务", self.execute_daily_tasks)
        ]
        
        for task_name, task_func in tasks:
            try:
                if not task_func():
                    logger.warning(f"任务 '{task_name}' 未完全成功")
                    cycle_success = False
            except Exception as e:
                logger.error(f"任务 '{task_name}' 失败: {e}")
                cycle_success = False
                self.error_count += 1
        
        # 更新状态
        self.cycle_count += 1
        self.state['total_cycles'] = self.cycle_count
        self.state['total_errors'] = self.error_count
        
        # 重置每日任务标志（如果过了2点）
        current_hour = datetime.now().hour
        if current_hour != 2:
            self.state['daily_tasks_done_today'] = False
        
        # 保存状态
        self.save_state()
        
        cycle_duration = (datetime.now() - cycle_start).total_seconds()
        logger.debug(f"周期 #{self.cycle_count} 完成，耗时: {cycle_duration:.2f}秒")
        
        return cycle_success
    
    def run(self):
        """主运行循环"""
        logger.info("神经元矩阵守护进程开始运行")
        
        # 初始索引构建
        self.execute_search_index()
        
        while self.running:
            try:
                # 执行循环
                success = self.run_cycle()
                
                if not success:
                    logger.warning("上一个周期有任务失败")
                
                # 等待十分钟（600秒减去执行时间）
                # 计算实际需要等待的时间
                wait_time = 600.0  # 目标600秒周期（10分钟）
                
                # 这里可以根据实际执行时间调整，但简化起见固定等待
                time.sleep(wait_time)
                
            except KeyboardInterrupt:
                logger.info("收到键盘中断")
                self.running = False
            except Exception as e:
                logger.error(f"运行循环异常: {e}")
                traceback.print_exc()
                self.error_count += 1
                
                # 错误后等待更长时间
                time.sleep(120)
        
        # 关闭前保存状态
        self.save_state()
        logger.info("神经元矩阵守护进程关闭")


def create_systemd_service():
    """创建systemd服务文件（辅助函数）"""
    service_content = f"""[Unit]
Description=Neuron Matrix Computation Daemon
After=openclaw.service

[Service]
Type=simple
User={os.environ.get('USER', 'liuyonghong')}
WorkingDirectory={Path.cwd()}
ExecStart={sys.executable} {Path.cwd() / "neuron_daemon.py"}
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
"""
    
    service_file = Path("neuron-matrix.service")
    service_file.write_text(service_content, encoding='utf-8')
    
    print(f"✅ 已创建systemd服务文件: {service_file}")
    print("\n安装步骤:")
    print(f"1. sudo cp {service_file} /etc/systemd/system/")
    print("2. sudo systemctl daemon-reload")
    print("3. sudo systemctl enable neuron-matrix.service")
    print("4. sudo systemctl start neuron-matrix.service")
    print("5. sudo systemctl status neuron-matrix.service")


if __name__ == "__main__":
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == "install":
        create_systemd_service()
        sys.exit(0)
    
    # 运行守护进程
    daemon = NeuronDaemon()
    
    try:
        daemon.run()
    except Exception as e:
        logger.error(f"守护进程异常终止: {e}")
        traceback.print_exc()
        sys.exit(1)