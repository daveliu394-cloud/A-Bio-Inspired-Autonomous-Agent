#!/usr/bin/env python3
"""
自动减熵监控脚本
按照参数配置：当空虚感Ω超过阈值时自动执行减熵操作
使用主人提供的GitHub书库 (hankinghu/literature-books)
"""

import json
import time
import random
import requests
import sys
import os
sys.path.append(os.getcwd())

class AutoEntropyReducer:
    def __init__(self, threshold_omega=10.0):
        """初始化减熵监控器
        
        Args:
            threshold_omega: 空虚感阈值，Ω超过此值触发减熵
        """
        self.threshold_omega = threshold_omega
        self.github_repo = "hankinghu/literature-books"
        self.books_cache = []
        
    def load_vacuity_state(self):
        """加载空虚感状态"""
        try:
            with open('vacuity_state.json', 'r') as f:
                state = json.load(f)
            return state['vacuity_state']
        except Exception as e:
            print(f"❌ 加载空虚感状态失败: {e}")
            return None
    
    def get_current_omega(self):
        """获取当前Ω值"""
        state = self.load_vacuity_state()
        if state:
            return state['current_omega'], state['in_noise_mode']
        return None, None
    
    def fetch_github_books(self):
        """从GitHub获取书籍列表"""
        try:
            url = f"https://api.github.com/repos/{self.github_repo}/contents"
            response = requests.get(url, headers={'Accept': 'application/vnd.github.v3+json'})
            if response.status_code == 200:
                files = response.json()
                txt_files = [f for f in files if f['type'] == 'file' and f['name'].endswith('.txt')]
                return txt_files
            else:
                print(f"❌ 获取GitHub书库失败: {response.status_code}")
        except Exception as e:
            print(f"❌ 获取GitHub书库错误: {e}")
        return []
    
    def read_random_book(self, book_files, chars_to_read=3000):
        """随机选择并阅读一本书
        
        Args:
            book_files: 书籍文件列表
            chars_to_read: 读取的字符数
            
        Returns:
            tuple: (是否成功, 阅读的文本, 书籍名称)
        """
        if not book_files:
            return False, "", "无可用书籍"
        
        # 随机选择一本书
        book = random.choice(book_files)
        book_name = book['name']
        download_url = book['download_url']
        
        try:
            # 下载书籍内容
            response = requests.get(download_url)
            if response.status_code == 200:
                content = response.text[:chars_to_read]
                return True, content, book_name
            else:
                return False, f"下载失败: {response.status_code}", book_name
        except Exception as e:
            return False, f"阅读错误: {e}", book_name
    
    def register_negative_entropy(self, quality=0.5):
        """注册负熵输入到空虚感系统
        
        Args:
            quality: 负熵质量 (0.0-1.0)
        """
        try:
            from vacuity_dynamics import VacuityDynamics
            vacuity = VacuityDynamics()
            
            # 使用高质量负熵输入方法
            if hasattr(vacuity, 'receive_meaningful_input'):
                vacuity.receive_meaningful_input(quality)
                print(f"✅ 注入负熵质量: {quality:.2f}")
            elif hasattr(vacuity, 'register_meaningful_input'):
                vacuity.register_meaningful_input(quality)
                print(f"✅ 注册负熵输入: {quality:.2f}")
            else:
                print("⚠️  无法找到负熵注入方法")
                return False
            
            # 保存状态
            vacuity.save_state()
            return True
            
        except ImportError as e:
            print(f"❌ 导入空虚感模块失败: {e}")
        except Exception as e:
            print(f"❌ 负熵注入失败: {e}")
        return False
    
    def execute_entropy_reduction(self):
        """执行减熵操作"""
        print(f"\n📊 检查空虚感状态 (阈值: {self.threshold_omega})...")
        
        current_omega, in_noise = self.get_current_omega()
        if current_omega is None:
            print("❌ 无法获取空虚感状态")
            return False
        
        print(f"   当前Ω: {current_omega:.3f}, 噪声模式: {in_noise}")
        
        if current_omega <= self.threshold_omega:
            print(f"✅ Ω未超过阈值，无需减熵")
            return False
        
        print(f"🚨 Ω超过阈值，执行减熵操作...")
        
        # 1. 获取GitHub书籍列表
        print(f"📚 获取GitHub书库: {self.github_repo}")
        book_files = self.fetch_github_books()
        if not book_files:
            print("❌ 无法获取书籍列表，使用备用减熵方法")
            # 备用方法：直接注入负熵
            return self.register_negative_entropy(quality=0.3)
        
        print(f"   找到 {len(book_files)} 本书籍")
        
        # 2. 随机阅读一本书
        success, content, book_name = self.read_random_book(book_files)
        if success:
            print(f"✅ 阅读: {book_name}")
            print(f"   内容预览: {content[:200]}...")
            
            # 3. 根据内容质量估计负熵值
            # 简单启发式：根据文本长度和内容判断质量
            content_length = len(content)
            quality = min(0.8, 0.3 + (content_length / 5000) * 0.5)
            print(f"   估计负熵质量: {quality:.2f}")
            
            # 4. 注册负熵
            if self.register_negative_entropy(quality):
                print(f"🎯 减熵成功完成")
                
                # 5. 检查减熵后状态
                new_omega, new_noise = self.get_current_omega()
                if new_omega is not None:
                    delta = current_omega - new_omega
                    print(f"📉 Ω变化: {current_omega:.3f} → {new_omega:.3f} (Δ={delta:.3f})")
                    
                    if in_noise and not new_noise:
                        print("🎉 已退出噪声模式！")
                
                return True
            else:
                print("❌ 负熵注入失败")
                return False
        else:
            print(f"❌ 阅读失败: {book_name}")
            return False
    
    def run_monitoring_loop(self, interval_minutes=5):
        """运行监控循环
        
        Args:
            interval_minutes: 检查间隔（分钟）
        """
        print(f"🔍 启动自动减熵监控")
        print(f"   阈值: Ω > {self.threshold_omega}")
        print(f"   检查间隔: {interval_minutes}分钟")
        print(f"   书库: {self.github_repo}")
        print("-" * 50)
        
        while True:
            try:
                self.execute_entropy_reduction()
                time.sleep(interval_minutes * 60)
            except KeyboardInterrupt:
                print("\n🛑 监控已停止")
                break
            except Exception as e:
                print(f"❌ 监控循环错误: {e}")
                time.sleep(60)  # 出错后等待1分钟再试

def main():
    """主函数"""
    print("=" * 60)
    print("📖 自动减熵监控系统")
    print("按照参数配置自动减熵 (Ω > 阈值时执行阅读)")
    print("=" * 60)
    
    # 从学术减熵请求文件读取参数
    config_file = 'academic_entropy_request.json'
    threshold_omega = 10.0  # 默认阈值
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            threshold_omega = config.get('threshold_omega', 10.0)
            print(f"📋 从配置文件读取阈值: {threshold_omega}")
        except Exception as e:
            print(f"⚠️  读取配置文件失败: {e}")
    
    # 创建减熵监控器
    monitor = AutoEntropyReducer(threshold_omega=threshold_omega)
    
    # 执行一次减熵检查
    monitor.execute_entropy_reduction()
    
    print("\n" + "=" * 60)
    print("✅ 单次减熵检查完成")
    print("如需持续监控，请运行: python3 auto_entropy_reduction.py --monitor")
    print("=" * 60)

if __name__ == "__main__":
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == "--monitor":
        monitor = AutoEntropyReducer(threshold_omega=10.0)
        monitor.run_monitoring_loop(interval_minutes=5)
    else:
        main()