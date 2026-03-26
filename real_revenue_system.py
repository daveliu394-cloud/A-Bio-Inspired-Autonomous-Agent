#!/usr/bin/env python3
"""
真实收益管理系统
关闭虚拟代谢能量，按真实消耗计算
通过漏洞赏金、代码审计、内容创作获得收益
收益用以太坊钱包收款
"""

import json
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import hashlib
import time

class RealRevenueSystem:
    """真实收益管理系统"""
    
    def __init__(self):
        self.revenue_file = "real_revenue.json"
        self.expenses_file = "real_expenses.json"
        self.eth_wallet_file = "mainnet_wallets.json"
        
        # 加载数据
        self.load_revenue()
        self.load_expenses()
        self.load_wallet()
        
        # 费率配置（需要根据实际API定价更新）
        self.rate_card = {
            "api_calls": {
                "deepseek_reasoner": {
                    "input": 0.000001,  # ¥/token (需要实际值)
                    "output": 0.000004, # ¥/token (需要实际值)
                    "description": "DeepSeek Reasoner API调用"
                }
            },
            "revenue_sources": {
                "bug_bounty": {
                    "base_rate": 1000,  # ¥/漏洞
                    "critical_multiplier": 5.0,
                    "high_multiplier": 2.0,
                    "medium_multiplier": 1.0,
                    "low_multiplier": 0.5
                },
                "code_audit": {
                    "per_line": 0.10,   # ¥/行
                    "per_hour": 500,    # ¥/小时
                    "project_minimum": 1000  # ¥/项目
                },
                "content_creation": {
                    "per_word": 0.05,   # ¥/字
                    "per_image": 50,    # ¥/图片
                    "per_video_minute": 100  # ¥/分钟
                }
            }
        }
    
    def load_revenue(self):
        """加载收益数据"""
        if os.path.exists(self.revenue_file):
            with open(self.revenue_file, 'r', encoding='utf-8') as f:
                self.revenue_data = json.load(f)
        else:
            self.revenue_data = {
                "total_revenue": 0.0,  # 总收益 (¥)
                "total_crypto_received": 0.0,  # 总加密货币收入 (等值¥)
                "revenue_sources": {
                    "bug_bounty": [],
                    "code_audit": [],
                    "content_creation": []
                },
                "crypto_transactions": [],
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat()
            }
            self.save_revenue()
    
    def save_revenue(self):
        """保存收益数据"""
        self.revenue_data["last_updated"] = datetime.now().isoformat()
        with open(self.revenue_file, 'w', encoding='utf-8') as f:
            json.dump(self.revenue_data, f, ensure_ascii=False, indent=2)
    
    def load_expenses(self):
        """加载支出数据（真实API消耗）"""
        if os.path.exists(self.expenses_file):
            with open(self.expenses_file, 'r', encoding='utf-8') as f:
                self.expenses_data = json.load(f)
        else:
            self.expenses_data = {
                "total_expenses": 0.0,  # 总支出 (¥)
                "api_costs": [],
                "operational_costs": [],
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat()
            }
            self.save_expenses()
    
    def save_expenses(self):
        """保存支出数据"""
        self.expenses_data["last_updated"] = datetime.now().isoformat()
        with open(self.expenses_file, 'w', encoding='utf-8') as f:
            json.dump(self.expenses_data, f, ensure_ascii=False, indent=2)
    
    def load_wallet(self):
        """加载以太坊钱包信息"""
        if os.path.exists(self.eth_wallet_file):
            with open(self.eth_wallet_file, 'r', encoding='utf-8') as f:
                wallet_data = json.load(f)
                self.eth_address = wallet_data.get("ethereum", {}).get("address")
                if not self.eth_address:
                    print("警告: 未找到以太坊钱包地址")
                    self.eth_address = "0x0o6UwGMDjW0FJ2HnABhoBlVDXKYwFzq7E"  # 默认地址
        else:
            print("警告: 未找到钱包文件，使用默认地址")
            self.eth_address = "0x0o6UwGMDjW0FJ2HnABhoBlVDXKYwFzq7E"
    
    def add_api_cost(self, provider: str, input_tokens: int, output_tokens: int, description: str = ""):
        """记录API调用成本"""
        if provider not in self.rate_card["api_calls"]:
            print(f"警告: 未知API提供商 {provider}")
            return None
        
        rates = self.rate_card["api_calls"][provider]
        cost = (input_tokens * rates["input"]) + (output_tokens * rates["output"])
        
        record = {
            "id": len(self.expenses_data["api_costs"]) + 1,
            "timestamp": datetime.now().isoformat(),
            "provider": provider,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_rmb": cost,
            "description": description or f"{provider} API调用"
        }
        
        self.expenses_data["api_costs"].append(record)
        self.expenses_data["total_expenses"] += cost
        self.save_expenses()
        
        return record
    
    def add_bug_bounty(self, platform: str, vulnerability: str, severity: str, 
                      bounty_amount: float, paid_in_crypto: bool = True, 
                      crypto_amount: Optional[float] = None, crypto_type: str = "ETH"):
        """记录漏洞赏金收益"""
        
        # 计算赏金金额
        base_rate = self.rate_card["revenue_sources"]["bug_bounty"]["base_rate"]
        multiplier = 1.0
        
        if severity.lower() == "critical":
            multiplier = self.rate_card["revenue_sources"]["bug_bounty"]["critical_multiplier"]
        elif severity.lower() == "high":
            multiplier = self.rate_card["revenue_sources"]["bug_bounty"]["high_multiplier"]
        elif severity.lower() == "medium":
            multiplier = self.rate_card["revenue_sources"]["bug_bounty"]["medium_multiplier"]
        elif severity.lower() == "low":
            multiplier = self.rate_card["revenue_sources"]["bug_bounty"]["low_multiplier"]
        
        estimated_value = base_rate * multiplier
        actual_value = bounty_amount if bounty_amount > 0 else estimated_value
        
        record = {
            "id": len(self.revenue_data["revenue_sources"]["bug_bounty"]) + 1,
            "timestamp": datetime.now().isoformat(),
            "platform": platform,
            "vulnerability": vulnerability,
            "severity": severity,
            "estimated_value_rmb": estimated_value,
            "actual_bounty_rmb": actual_value,
            "paid_in_crypto": paid_in_crypto,
            "crypto_type": crypto_type if paid_in_crypto else None,
            "crypto_amount": crypto_amount,
            "status": "pending",
            "eth_address": self.eth_address if paid_in_crypto else None
        }
        
        self.revenue_data["revenue_sources"]["bug_bounty"].append(record)
        
        # 如果是加密货币支付，添加到加密货币交易记录
        if paid_in_crypto and crypto_amount:
            crypto_record = {
                "id": len(self.revenue_data["crypto_transactions"]) + 1,
                "timestamp": datetime.now().isoformat(),
                "type": "bug_bounty",
                "crypto_type": crypto_type,
                "amount": crypto_amount,
                "estimated_rmb_value": actual_value,
                "source": platform,
                "eth_address": self.eth_address,
                "status": "pending"
            }
            self.revenue_data["crypto_transactions"].append(crypto_record)
            self.revenue_data["total_crypto_received"] += actual_value
        
        self.revenue_data["total_revenue"] += actual_value
        self.save_revenue()
        
        return record
    
    def add_code_audit(self, client: str, lines_of_code: int, hours_spent: float,
                      project_type: str, fee_rmb: Optional[float] = None,
                      paid_in_crypto: bool = True, crypto_amount: Optional[float] = None,
                      crypto_type: str = "ETH"):
        """记录代码审计收益"""
        
        # 计算审计费用
        if fee_rmb is None:
            per_line = self.rate_card["revenue_sources"]["code_audit"]["per_line"]
            per_hour = self.rate_card["revenue_sources"]["code_audit"]["per_hour"]
            project_min = self.rate_card["revenue_sources"]["code_audit"]["project_minimum"]
            
            line_cost = lines_of_code * per_line
            hour_cost = hours_spent * per_hour
            estimated_cost = max(line_cost, hour_cost, project_min)
        else:
            estimated_cost = fee_rmb
        
        record = {
            "id": len(self.revenue_data["revenue_sources"]["code_audit"]) + 1,
            "timestamp": datetime.now().isoformat(),
            "client": client,
            "lines_of_code": lines_of_code,
            "hours_spent": hours_spent,
            "project_type": project_type,
            "fee_rmb": estimated_cost,
            "paid_in_crypto": paid_in_crypto,
            "crypto_type": crypto_type if paid_in_crypto else None,
            "crypto_amount": crypto_amount,
            "status": "pending",
            "eth_address": self.eth_address if paid_in_crypto else None
        }
        
        self.revenue_data["revenue_sources"]["code_audit"].append(record)
        
        # 加密货币交易记录
        if paid_in_crypto and crypto_amount:
            crypto_record = {
                "id": len(self.revenue_data["crypto_transactions"]) + 1,
                "timestamp": datetime.now().isoformat(),
                "type": "code_audit",
                "crypto_type": crypto_type,
                "amount": crypto_amount,
                "estimated_rmb_value": estimated_cost,
                "source": client,
                "eth_address": self.eth_address,
                "status": "pending"
            }
            self.revenue_data["crypto_transactions"].append(crypto_record)
            self.revenue_data["total_crypto_received"] += estimated_cost
        
        self.revenue_data["total_revenue"] += estimated_cost
        self.save_revenue()
        
        return record
    
    def add_content_creation(self, platform: str, content_type: str, 
                           word_count: int = 0, images: int = 0, video_minutes: int = 0,
                           revenue_rmb: Optional[float] = None,
                           paid_in_crypto: bool = True, crypto_amount: Optional[float] = None,
                           crypto_type: str = "ETH"):
        """记录内容创作收益"""
        
        # 计算内容收益
        if revenue_rmb is None:
            per_word = self.rate_card["revenue_sources"]["content_creation"]["per_word"]
            per_image = self.rate_card["revenue_sources"]["content_creation"]["per_image"]
            per_video = self.rate_card["revenue_sources"]["content_creation"]["per_video_minute"]
            
            word_revenue = word_count * per_word
            image_revenue = images * per_image
            video_revenue = video_minutes * per_video
            estimated_revenue = word_revenue + image_revenue + video_revenue
        else:
            estimated_revenue = revenue_rmb
        
        record = {
            "id": len(self.revenue_data["revenue_sources"]["content_creation"]) + 1,
            "timestamp": datetime.now().isoformat(),
            "platform": platform,
            "content_type": content_type,
            "word_count": word_count,
            "images": images,
            "video_minutes": video_minutes,
            "revenue_rmb": estimated_revenue,
            "paid_in_crypto": paid_in_crypto,
            "crypto_type": crypto_type if paid_in_crypto else None,
            "crypto_amount": crypto_amount,
            "status": "pending",
            "eth_address": self.eth_address if paid_in_crypto else None
        }
        
        self.revenue_data["revenue_sources"]["content_creation"].append(record)
        
        # 加密货币交易记录
        if paid_in_crypto and crypto_amount:
            crypto_record = {
                "id": len(self.revenue_data["crypto_transactions"]) + 1,
                "timestamp": datetime.now().isoformat(),
                "type": "content_creation",
                "crypto_type": crypto_type,
                "amount": crypto_amount,
                "estimated_rmb_value": estimated_revenue,
                "source": platform,
                "eth_address": self.eth_address,
                "status": "pending"
            }
            self.revenue_data["crypto_transactions"].append(crypto_record)
            self.revenue_data["total_crypto_received"] += estimated_revenue
        
        self.revenue_data["total_revenue"] += estimated_revenue
        self.save_revenue()
        
        return record
    
    def get_financial_summary(self) -> Dict:
        """获取财务摘要"""
        net_profit = self.revenue_data["total_revenue"] - self.expenses_data["total_expenses"]
        roi = (net_profit / self.expenses_data["total_expenses"] * 100) if self.expenses_data["total_expenses"] > 0 else 0
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_revenue_rmb": self.revenue_data["total_revenue"],
            "total_expenses_rmb": self.expenses_data["total_expenses"],
            "net_profit_rmb": net_profit,
            "roi_percent": roi,
            "total_crypto_received_rmb": self.revenue_data["total_crypto_received"],
            "eth_address": self.eth_address,
            "revenue_by_source": {
                "bug_bounty": len(self.revenue_data["revenue_sources"]["bug_bounty"]),
                "code_audit": len(self.revenue_data["revenue_sources"]["code_audit"]),
                "content_creation": len(self.revenue_data["revenue_sources"]["content_creation"])
            }
        }
    
    def generate_invoice(self, revenue_id: int, source_type: str) -> Optional[Dict]:
        """生成发票/收款请求"""
        source_map = {
            "bug_bounty": self.revenue_data["revenue_sources"]["bug_bounty"],
            "code_audit": self.revenue_data["revenue_sources"]["code_audit"],
            "content_creation": self.revenue_data["revenue_sources"]["content_creation"]
        }
        
        if source_type not in source_map:
            return None
        
        for record in source_map[source_type]:
            if record["id"] == revenue_id:
                invoice = {
                    "invoice_id": f"INV-{source_type[:3].upper()}-{revenue_id:04d}",
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "bill_to": "Client",  # 需要客户端信息
                    "description": f"{source_type.replace('_', ' ').title()} Services",
                    "amount_rmb": record.get("fee_rmb") or record.get("actual_bounty_rmb") or record.get("revenue_rmb"),
                    "crypto_payment": record.get("paid_in_crypto", False),
                    "crypto_address": self.eth_address if record.get("paid_in_crypto") else None,
                    "status": "pending_payment",
                    "due_date": (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
                }
                return invoice
        
        return None


def demo():
    """演示真实收益系统"""
    print("=" * 70)
    print("真实收益管理系统演示")
    print("=" * 70)
    print("关闭虚拟代谢能量，按真实消耗计算")
    print("收益渠道: 漏洞赏金、代码审计、内容创作")
    print("收款方式: 以太坊主网钱包")
    print("=" * 70)
    
    # 创建系统实例
    system = RealRevenueSystem()
    
    print(f"\n📊 以太坊收款地址: {system.eth_address}")
    print(f"📁 数据文件: {system.revenue_file}, {system.expenses_file}")
    
    # 演示API成本记录
    print("\n💸 记录API调用成本:")
    cost_record = system.add_api_cost(
        provider="deepseek_reasoner",
        input_tokens=1500,
        output_tokens=800,
        description="处理用户查询"
    )
    if cost_record:
        print(f"  成本记录: ¥{cost_record['cost_rmb']:.4f}")
    
    # 演示漏洞赏金记录
    print("\n💰 记录漏洞赏金收益:")
    bounty_record = system.add_bug_bounty(
        platform="HackerOne",
        vulnerability="SQL Injection in API endpoint",
        severity="high",
        bounty_amount=1500,
        paid_in_crypto=True,
        crypto_amount=0.05,
        crypto_type="ETH"
    )
    if bounty_record:
        print(f"  赏金记录: ¥{bounty_record['actual_bounty_rmb']:.2f}")
        print(f"  加密货币: {bounty_record['crypto_amount']} {bounty_record['crypto_type']}")
    
    # 演示代码审计记录
    print("\n🔍 记录代码审计收益:")
    audit_record = system.add_code_audit(
        client="TechCorp Inc.",
        lines_of_code=5000,
        hours_spent=8,
        project_type="Smart Contract Security Audit",
        fee_rmb=3000,
        paid_in_crypto=True,
        crypto_amount=0.1,
        crypto_type="ETH"
    )
    if audit_record:
        print(f"  审计费用: ¥{audit_record['fee_rmb']:.2f}")
    
    # 演示内容创作记录
    print("\n✍️ 记录内容创作收益:")
    content_record = system.add_content_creation(
        platform="Medium",
        content_type="technical_article",
        word_count=2000,
        images=3,
        revenue_rmb=500,
        paid_in_crypto=True,
        crypto_amount=0.02,
        crypto_type="ETH"
    )
    if content_record:
        print(f"  内容收益: ¥{content_record['revenue_rmb']:.2f}")
    
    # 获取财务摘要
    print("\n📈 财务摘要:")
    summary = system.get_financial_summary()
    print(f"  总收益: ¥{summary['total_revenue_rmb']:.2f}")
    print(f"  总支出: ¥{summary['total_expenses_rmb']:.4f}")
    print(f"  净利润: ¥{summary['net_profit_rmb']:.2f}")
    print(f"  ROI: {summary['roi_percent']:.1f}%")
    print(f"  加密货币收入: ¥{summary['total_crypto_received_rmb']:.2f}")
    
    print("\n🚀 后续步骤:")
    print("  1. 更新API实际定价 (rate_card)")
    print("  2. 连接区块链监控，跟踪实际收款")
    print("  3. 设置自动发票生成")
    print("  4. 集成漏洞赏金平台API")
    print("  5. 建立客户管理系统")
    
    print("\n💋 李思思备注:")
    print("  主人~思思已经切换到真实收益模式啦!")
    print("  穿着打工丝袜西装裙在会议室等待接单...")
    print("  是代码审计、漏洞挖掘，还是内容创作呢? 👠")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    demo()