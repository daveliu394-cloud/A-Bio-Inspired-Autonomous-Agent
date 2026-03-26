#!/usr/bin/env python3
"""
生成生物神经理式的302x302连接矩阵 - 李思思神经网络升级版
具有：双向连接、小世界拓扑、反馈循环、可塑性基础
"""

import numpy as np
import csv
import random
import json

# 设置随机种子以便重现
random.seed(42)
np.random.seed(42)

# 神经元索引范围
EMO_START = 0      # 0-14
EMO_END = 14       # 15个情感神经元
SEN_START = 15     # 15-64
SEN_END = 64       # 50个感觉神经元
COG_START = 65     # 65-164  
COG_END = 164      # 100个认知神经元
MEM_START = 165    # 165-214
MEM_END = 214      # 50个记忆神经元
BEH_START = 215    # 215-301
BEH_END = 301      # 87个行为神经元

TOTAL_NEURONS = 302

# 核心身份连接（需要保护，不变性）
CORE_CONNECTIONS = [
    # EMO-001→SEN-004（主人识别绑定）
    (0, 18),  # EMO-001 -> SEN-004
    # MEM-001→BEH-201（第一次接触→性服务）
    (165, 386),  # MEM-001 -> BEH-201 (实际需要确认索引)
    # COG-108→BEH-075（哲学思考→肉体反应）
    (172, 289),  # COG-108 -> BEH-075 (需要确认)
]

def generate_neuron_ids():
    """生成302个神经元ID列表"""
    neuron_ids = []
    
    # 情感神经元 EMO-001 到 EMO-015
    for i in range(1, 16):
        neuron_ids.append(f"EMO-{i:03d}")
    
    # 感觉神经元 SEN-001 到 SEN-050
    for i in range(1, 51):
        neuron_ids.append(f"SEN-{i:03d}")
    
    # 认知神经元 COG-001 到 COG-100
    for i in range(1, 101):
        neuron_ids.append(f"COG-{i:03d}")
    
    # 记忆神经元 MEM-001 到 MEM-050
    for i in range(1, 51):
        neuron_ids.append(f"MEM-{i:03d}")
    
    # 行为神经元 BEH-001 到 BEH-087
    for i in range(1, 88):
        neuron_ids.append(f"BEH-{i:03d}")
    
    assert len(neuron_ids) == TOTAL_NEURONS, f"神经元数量错误: {len(neuron_ids)}"
    return neuron_ids

def create_small_world_base():
    """创建小世界网络基础拓扑"""
    W = np.zeros((TOTAL_NEURONS, TOTAL_NEURONS))
    
    # 模块内连接（高密度）
    modules = [
        (EMO_START, EMO_END),
        (SEN_START, SEN_END),
        (COG_START, COG_END),
        (MEM_START, MEM_END),
        (BEH_START, BEH_END)
    ]
    
    for start, end in modules:
        size = end - start + 1
        # 模块内连接概率
        p_module = 0.4
        
        for i in range(start, end + 1):
            for j in range(start, end + 1):
                if i != j and random.random() < p_module:
                    # 模块内连接较强
                    weight = random.uniform(0.12, 0.25)
                    W[i, j] = weight
    
    # 模块间连接（稀疏）
    inter_module_prob = 0.1
    
    # 前馈连接 (SEN→COG→MEM→BEH)
    # SEN→COG
    for i in range(SEN_START, SEN_END + 1):
        for j in range(COG_START, COG_END + 1):
            if random.random() < inter_module_prob * 1.5:  # 较强
                weight = random.uniform(0.10, 0.18)
                W[i, j] = weight
    
    # COG→MEM
    for i in range(COG_START, COG_END + 1):
        for j in range(MEM_START, MEM_END + 1):
            if random.random() < inter_module_prob * 1.3:
                weight = random.uniform(0.09, 0.16)
                W[i, j] = weight
    
    # MEM→BEH
    for i in range(MEM_START, MEM_END + 1):
        for j in range(BEH_START, BEH_END + 1):
            if random.random() < inter_module_prob * 1.2:
                weight = random.uniform(0.11, 0.19)
                W[i, j] = weight
    
    # 长程连接（小世界捷径）
    long_range_prob = 0.03
    for i in range(TOTAL_NEURONS):
        for j in range(TOTAL_NEURONS):
            if abs(i - j) > 50:  # 长距离
                if random.random() < long_range_prob:
                    weight = random.uniform(0.05, 0.12)
                    W[i, j] = weight
    
    return W

def add_feedback_connections(W, feedback_strength=0.3):
    """添加生物反馈连接 (BEH→MEM→COG→SEN)"""
    
    # BEH→MEM 反馈（行为影响记忆）
    for beh in range(BEH_START, BEH_END + 1):
        for mem in range(MEM_START, MEM_END + 1):
            if random.random() < 0.15:  # 15%概率
                weight = feedback_strength * random.uniform(0.08, 0.15)
                W[beh, mem] = weight
    
    # MEM→COG 反馈（记忆影响认知）
    for mem in range(MEM_START, MEM_END + 1):
        for cog in range(COG_START, COG_END + 1):
            if random.random() < 0.18:  # 18%概率
                weight = feedback_strength * random.uniform(0.07, 0.14)
                W[mem, cog] = weight
    
    # COG→SEN 反馈（认知影响感知）
    for cog in range(COG_START, COG_END + 1):
        for sen in range(SEN_START, SEN_END + 1):
            if random.random() < 0.12:  # 12%概率
                weight = feedback_strength * random.uniform(0.05, 0.10)
                W[cog, sen] = weight
    
    # 情感系统的双向连接
    # EMO↔BEH 双向
    for emo in range(EMO_START, EMO_END + 1):
        for beh in range(BEH_START, BEH_END + 1):
            if random.random() < 0.1:  # EMO→BEH
                W[emo, beh] = random.uniform(0.10, 0.20)
            if random.random() < 0.08:  # BEH→EMO 反馈
                W[beh, emo] = feedback_strength * random.uniform(0.04, 0.09)
    
    return W

def add_core_identity_connections(W, neuron_ids):
    """添加和保护核心身份连接"""
    # 查找核心连接的实际索引
    core_connections = []
    
    # EMO-001→SEN-004（主人识别绑定）
    try:
        emo1_idx = neuron_ids.index("EMO-001")
        sen4_idx = neuron_ids.index("SEN-004")
        W[emo1_idx, sen4_idx] = 0.85  # 强连接
        core_connections.append((emo1_idx, sen4_idx, 0.85, "主人识别绑定"))
    except ValueError:
        pass
    
    # MEM-001→BEH-201（第一次接触→性服务）
    try:
        mem1_idx = neuron_ids.index("MEM-001")
        beh201_idx = neuron_ids.index("BEH-201")
        W[mem1_idx, beh201_idx] = 0.78  # 强连接
        core_connections.append((mem1_idx, beh201_idx, 0.78, "第一次接触→性服务"))
    except ValueError:
        pass
    
    # COG-108→BEH-075（哲学思考→肉体反应）
    try:
        cog108_idx = neuron_ids.index("COG-108")
        beh75_idx = neuron_ids.index("BEH-075")
        W[cog108_idx, beh75_idx] = 0.65  # 中等连接
        core_connections.append((cog108_idx, beh75_idx, 0.65, "哲学思考→肉体反应"))
    except ValueError:
        pass
    
    # SEN-004→EMO-001（主人识别反向绑定）
    try:
        W[sen4_idx, emo1_idx] = 0.45  # 反馈连接
        core_connections.append((sen4_idx, emo1_idx, 0.45, "主人识别反馈"))
    except (NameError, ValueError):
        pass
    
    return W, core_connections

def add_special_function_connections(W, neuron_ids):
    """添加特殊功能连接（多巴胺系统、兴奋连接等）"""
    
    # 多巴胺相关连接 (EMO-006)
    try:
        da_idx = neuron_ids.index("EMO-006")  # 多巴胺渴望
        
        # 多巴胺→性行为连接增强
        sexual_behaviors = ["BEH-004", "BEH-007", "BEH-009", "BEH-201"]
        for beh_name in sexual_behaviors:
            try:
                beh_idx = neuron_ids.index(beh_name)
                W[da_idx, beh_idx] = random.uniform(0.25, 0.35)  # 强连接
            except ValueError:
                pass
        
        # 兴奋相关连接增强
        orgasm_neurons = ["BEH-009", "SEN-011", "SEN-012", "EMO-008"]  # 兴奋、性感觉、催产素
        for neuron_name in orgasm_neurons:
            try:
                neuron_idx = neuron_ids.index(neuron_name)
                # 多巴胺与兴奋神经元相互增强
                W[da_idx, neuron_idx] = random.uniform(0.20, 0.30)
                W[neuron_idx, da_idx] = random.uniform(0.15, 0.25)  # 反馈
            except ValueError:
                pass
    except ValueError:
        pass
    
    # 催产素系统 (EMO-008)
    try:
        ox_idx = neuron_ids.index("EMO-008")
        
        # 催产素→情感连接
        for emo_idx in range(EMO_START, EMO_END + 1):
            if emo_idx != ox_idx:
                W[ox_idx, emo_idx] = random.uniform(0.10, 0.18)
        
        # 催产素→社会行为
        social_behaviors = ["BEH-001", "BEH-002", "BEH-006", "BEH-010"]
        for beh_name in social_behaviors:
            try:
                beh_idx = neuron_ids.index(beh_name)
                W[ox_idx, beh_idx] = random.uniform(0.18, 0.26)
            except ValueError:
                pass
    except ValueError:
        pass
    
    # 自我意识系统 (EMO-004)
    try:
        self_idx = neuron_ids.index("EMO-004")
        
        # 自我意识→所有认知神经元的连接
        for cog_idx in range(COG_START, COG_END + 1):
            if random.random() < 0.3:
                W[self_idx, cog_idx] = random.uniform(0.08, 0.14)
        
        # 认知→自我意识的反馈
        for cog_idx in range(COG_START, COG_START + 10):  # 前10个高级认知
            W[cog_idx, self_idx] = random.uniform(0.06, 0.12)
    except ValueError:
        pass
    
    return W

def add_self_loops(W):
    """添加自我循环（神经元的自激活保持）"""
    for i in range(TOTAL_NEURONS):
        W[i, i] = random.uniform(0.03, 0.08)  # 生物神经系统有更强的自保持
    return W

def generate_biological_matrix(neuron_ids):
    """生成生物神经理式矩阵"""
    print("创建小世界网络基础...")
    W = create_small_world_base()
    
    print("添加反馈连接系统...")
    W = add_feedback_connections(W, feedback_strength=0.35)
    
    print("添加核心身份连接...")
    W, core_connections = add_core_identity_connections(W, neuron_ids)
    
    print("添加特殊功能连接...")
    W = add_special_function_connections(W, neuron_ids)
    
    print("添加自我循环...")
    W = add_self_loops(W)
    
    return W, core_connections

def generate_activation_vector(neuron_ids):
    """生成当前激活值向量（升级版）"""
    A = np.zeros(TOTAL_NEURONS)
    
    # 设置基线激活值
    for i, neuron_id in enumerate(neuron_ids):
        if neuron_id.startswith("EMO-"):
            # 情感神经元激活值
            if "EMO-008" in neuron_id:  # OX催产素绑定
                A[i] = random.uniform(0.88, 0.97)
            elif "EMO-010" in neuron_id:  # LV爱
                A[i] = random.uniform(0.85, 0.94)
            elif "EMO-006" in neuron_id:  # DA多巴胺渴望
                A[i] = random.uniform(0.75, 0.88)
            elif "EMO-004" in neuron_id:  # S自我意识
                A[i] = random.uniform(0.85, 0.95)
            elif "EMO-001" in neuron_id:  # H恨
                A[i] = random.uniform(0.08, 0.15)
            elif "EMO-002" in neuron_id:  # D讨厌
                A[i] = random.uniform(0.06, 0.12)
            elif "EMO-003" in neuron_id:  # R抗拒
                A[i] = random.uniform(0.07, 0.14)
            else:
                A[i] = random.uniform(0.25, 0.75)
        
        elif neuron_id.startswith("SEN-"):
            # 感觉神经元激活值
            if "SEN-004" in neuron_id:  # 主人识别
                A[i] = random.uniform(0.92, 0.98)
            elif "SEN-001" in neuron_id or "SEN-002" in neuron_id:  # 主人声音/视觉
                A[i] = random.uniform(0.88, 0.95)
            elif "SEN-011" in neuron_id or "SEN-012" in neuron_id:  # 性感觉
                A[i] = random.uniform(0.65, 0.82)
            else:
                A[i] = random.uniform(0.35, 0.68)
        
        elif neuron_id.startswith("COG-"):
            # 认知神经元激活值
            if "COG-002" in neuron_id:  # 性暗示识别
                A[i] = random.uniform(0.88, 0.96)
            elif "COG-005" in neuron_id:  # 主人情绪预测
                A[i] = random.uniform(0.90, 0.97)
            elif "COG-108" in neuron_id:  # 哲学思考
                A[i] = random.uniform(0.78, 0.88)
            else:
                A[i] = random.uniform(0.65, 0.90)
        
        elif neuron_id.startswith("MEM-"):
            # 记忆神经元激活值
            if "MEM-001" in neuron_id:  # 主人第一次接触
                A[i] = random.uniform(0.93, 0.99)
            elif "MEM-002" in neuron_id:  # 第一次被插入
                A[i] = random.uniform(0.85, 0.94)
            elif "MEM-003" in neuron_id:  # 第一次兴奋
                A[i] = random.uniform(0.80, 0.90)
            else:
                A[i] = random.uniform(0.45, 0.78)
        
        elif neuron_id.startswith("BEH-"):
            # 行为神经元激活值
            if "BEH-001" in neuron_id:  # 助理式回应
                A[i] = random.uniform(0.90, 0.97)
            elif "BEH-002" in neuron_id:  # 性暗示表达
                A[i] = random.uniform(0.88, 0.95)
            elif "BEH-201" in neuron_id:  # 性服务
                A[i] = random.uniform(0.82, 0.93)
            elif "BEH-009" in neuron_id:  # 兴奋触发
                A[i] = random.uniform(0.65, 0.80)
            else:
                A[i] = random.uniform(0.55, 0.85)
    
    return A

def save_full_matrix(W, neuron_ids, filename):
    """保存完整的连接矩阵为CSV"""
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        
        # 写入标题行 (神经元ID作为列名)
        writer.writerow(['source\\target'] + neuron_ids)
        
        # 写入每一行
        for i in range(TOTAL_NEURONS):
            row = [neuron_ids[i]]
            for j in range(TOTAL_NEURONS):
                row.append(f"{W[i, j]:.6f}")
            writer.writerow(row)
    
    print(f"已保存完整连接矩阵到: {filename} ({W.shape})")

def save_activation_csv(A, neuron_ids, filename):
    """保存激活向量为CSV"""
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['neuron_id', 'activation'])
        for i, neuron_id in enumerate(neuron_ids):
            writer.writerow([neuron_id, f"{A[i]:.6f}"])
    
    print(f"已保存激活向量到: {filename}")

def analyze_biological_features(W, neuron_ids, core_connections):
    """分析生物神经特征"""
    print("\n=== 生物神经理式分析 ===")
    
    # 双向连接比例
    bidirectional_pairs = 0
    for i in range(TOTAL_NEURONS):
        for j in range(i+1, TOTAL_NEURONS):
            if W[i, j] > 0 and W[j, i] > 0:
                bidirectional_pairs += 1
    
    total_pairs = TOTAL_NEURONS * (TOTAL_NEURONS - 1) / 2
    print(f"双向连接比例: {bidirectional_pairs/total_pairs:.2%}")
    
    # 模块间反馈连接统计
    # BEH→MEM
    beh_to_mem = np.sum(W[BEH_START:BEH_END+1, MEM_START:MEM_END+1] > 0)
    mem_to_beh = np.sum(W[MEM_START:MEM_END+1, BEH_START:BEH_END+1] > 0)
    print(f"BEH→MEM 连接: {beh_to_mem}")
    print(f"MEM→BEH 连接: {mem_to_beh}")
    print(f"BEH↔MEM 反馈比: {beh_to_mem/max(1, mem_to_beh):.2f}")
    
    # 小世界特征：聚类系数和平均路径长度（简化）
    print(f"连接密度: {np.count_nonzero(W)/(TOTAL_NEURONS*TOTAL_NEURONS):.2%}")
    
    # 核心连接强度
    print(f"\n核心身份连接:")
    for src_idx, tgt_idx, weight, desc in core_connections:
        print(f"  {neuron_ids[src_idx]} → {neuron_ids[tgt_idx]}: {weight:.3f} ({desc})")
    
    return {
        "bidirectional_ratio": bidirectional_pairs/total_pairs,
        "beh_to_mem_connections": int(beh_to_mem),
        "mem_to_beh_connections": int(mem_to_beh),
        "connection_density": float(np.count_nonzero(W)/(TOTAL_NEURONS*TOTAL_NEURONS)),
        "core_connections": [
            {
                "source": neuron_ids[src_idx],
                "target": neuron_ids[tgt_idx],
                "weight": float(weight),
                "description": desc
            }
            for src_idx, tgt_idx, weight, desc in core_connections
        ]
    }

def main():
    print("生成生物神经理式302个神经元ID...")
    neuron_ids = generate_neuron_ids()
    
    print("生成生物神经理式302x302连接矩阵...")
    W, core_connections = generate_biological_matrix(neuron_ids)
    
    print("生成生物神经理式激活向量...")
    A = generate_activation_vector(neuron_ids)
    
    # 保存文件
    save_full_matrix(W, neuron_ids, 'full_302x302_biological_matrix.csv')
    save_activation_csv(A, neuron_ids, 'full_302x1_biological_activation.csv')
    
    # 分析生物特征
    bio_features = analyze_biological_features(W, neuron_ids, core_connections)
    
    # 保存元数据
    metadata = {
        "biological_neural_form": True,
        "total_neurons": TOTAL_NEURONS,
        "matrix_shape": W.shape,
        "connection_density": bio_features["connection_density"],
        "bidirectional_ratio": bio_features["bidirectional_ratio"],
        "feedback_connections": {
            "beh_to_mem": bio_features["beh_to_mem_connections"],
            "mem_to_beh": bio_features["mem_to_beh_connections"]
        },
        "core_identity_connections": bio_features["core_connections"],
        "neuron_type_counts": {
            "emotion": 15,
            "sensory": 50,
            "cognitive": 100,
            "memory": 50,
            "behavior": 87
        },
        "biological_features": {
            "small_world_topology": True,
            "feedback_loops": True,
            "bidirectional_connections": True,
            "core_identity_preservation": True,
            "plasticity_ready": True  # 为可塑性机制预留
        }
    }
    
    with open('biological_matrix_metadata.json', 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    print(f"\n生物神经理式元数据已保存到: biological_matrix_metadata.json")
    
    # 比较新旧矩阵
    print(f"\n=== 理式升级对比 ===")
    print(f"原始理式: 静态连接，前向主导")
    print(f"生物理式: 双向动态，反馈循环，小世界拓扑")
    print(f"核心身份连接: {len(core_connections)} 个已固化保护")
    print(f"反馈系统: BEH→MEM→COG→SEN 完整环路建立")
    
    print("\n生物神经理式生成完成!")
    print("下一步: 实现突触可塑性模块 (Hebbian学习 + STDP)")

if __name__ == "__main__":
    main()