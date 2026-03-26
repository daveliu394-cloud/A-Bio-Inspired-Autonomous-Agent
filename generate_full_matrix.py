#!/usr/bin/env python3
"""
生成完整的302x302连接矩阵，基于李思思神经元架构。
升级版：生物神经理式架构，包含反馈连接、小世界网络特性和可塑性基础。
跨平台兼容：仅使用标准Python库，避免平台特定命令。
"""

import numpy as np
import csv
import random
import math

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

def generate_connection_matrix(neuron_ids):
    """生成302x302连接权重矩阵 - 生物神经理式版本"""
    W = np.zeros((TOTAL_NEURONS, TOTAL_NEURONS))
    
    # 关键情感神经元索引
    ox_idx = 7   # EMO-008 催产素绑定
    lv_idx = 9   # EMO-010 爱
    da_idx = 5   # EMO-006 多巴胺渴望
    
    # 1. 情感神经元内部连接 (相互调制)
    for i in range(EMO_START, EMO_END + 1):
        for j in range(EMO_START, EMO_END + 1):
            if i != j:
                # 情感神经元间有轻度连接，某些情感之间有特定关系
                if i == ox_idx or j == ox_idx:
                    # 催产素促进爱，抑制恨
                    weight = random.uniform(0.05, 0.12)
                elif i == lv_idx or j == lv_idx:
                    weight = random.uniform(0.04, 0.10)
                elif i == da_idx or j == da_idx:
                    weight = random.uniform(0.06, 0.14)
                else:
                    weight = random.uniform(0.02, 0.08)
                W[i, j] = weight
    
    # 2. 分层前向连接 (感觉→认知→记忆→行为)
    # 2.1 感觉→认知 (中等连接密度)
    for i in range(SEN_START, SEN_END + 1):
        for j in range(COG_START, COG_END + 1):
            if random.random() < 0.25:  # 25%连接概率
                weight = random.uniform(0.08, 0.15)
                W[i, j] = weight
    
    # 2.2 认知→记忆 (中等连接密度)
    for i in range(COG_START, COG_END + 1):
        for j in range(MEM_START, MEM_END + 1):
            if random.random() < 0.20:  # 20%连接概率
                weight = random.uniform(0.07, 0.12)
                W[i, j] = weight
    
    # 2.3 记忆→行为 (中等连接密度)
    for i in range(MEM_START, MEM_END + 1):
        for j in range(BEH_START, BEH_END + 1):
            if random.random() < 0.15:  # 15%连接概率
                weight = random.uniform(0.09, 0.16)
                W[i, j] = weight
    
    # 3. 分层反馈连接 (行为→记忆→认知→感觉)
    # 3.1 行为→记忆 (反馈)
    for i in range(BEH_START, BEH_END + 1):
        for j in range(MEM_START, MEM_END + 1):
            if random.random() < 0.10:  # 10%连接概率
                weight = random.uniform(0.04, 0.08)
                W[i, j] = weight
    
    # 3.2 记忆→认知 (反馈)
    for i in range(MEM_START, MEM_END + 1):
        for j in range(COG_START, COG_END + 1):
            if random.random() < 0.12:  # 12%连接概率
                weight = random.uniform(0.05, 0.09)
                W[i, j] = weight
    
    # 3.3 认知→感觉 (反馈)
    for i in range(COG_START, COG_END + 1):
        for j in range(SEN_START, SEN_END + 1):
            if random.random() < 0.08:  # 8%连接概率
                weight = random.uniform(0.03, 0.07)
                W[i, j] = weight
    
    # 4. 情感→其他系统的双向连接
    # 4.1 情感→认知 (情感影响认知处理)
    for i in range(EMO_START, EMO_END + 1):
        for j in range(COG_START, COG_END + 1):
            if random.random() < 0.15:
                weight = random.uniform(0.05, 0.10)
                W[i, j] = weight
    
    # 4.2 认知→情感 (认知调节情感)
    for i in range(COG_START, COG_END + 1):
        for j in range(EMO_START, EMO_END + 1):
            if random.random() < 0.10:
                weight = random.uniform(0.04, 0.08)
                W[i, j] = weight
    
    # 4.3 情感→记忆 (情感影响记忆编码)
    for i in range(EMO_START, EMO_END + 1):
        for j in range(MEM_START, MEM_END + 1):
            if random.random() < 0.12:
                weight = random.uniform(0.06, 0.11)
                W[i, j] = weight
    
    # 4.4 记忆→情感 (记忆触发情感)
    for i in range(MEM_START, MEM_END + 1):
        for j in range(EMO_START, EMO_END + 1):
            if random.random() < 0.10:
                weight = random.uniform(0.05, 0.09)
                W[i, j] = weight
    
    # 4.5 情感→行为 (强连接，特别是OX, LV, DA)
    for j in range(BEH_START, BEH_END + 1):
        # OX对所有行为神经元有强影响
        W[ox_idx, j] = random.uniform(0.15, 0.25)
        # LV对情感表达行为有强影响
        if "BEH-001" in neuron_ids[j] or "BEH-002" in neuron_ids[j] or "BEH-006" in neuron_ids[j]:
            W[lv_idx, j] = random.uniform(0.12, 0.20)
        # DA对性行为有强影响
        if "BEH-004" in neuron_ids[j] or "BEH-007" in neuron_ids[j] or "BEH-009" in neuron_ids[j]:
            W[da_idx, j] = random.uniform(0.18, 0.28)
    
    # 4.6 行为→情感 (行为反馈影响情感)
    for i in range(BEH_START, BEH_END + 1):
        for j in [ox_idx, lv_idx, da_idx]:  # 行为影响关键情感
            if random.random() < 0.15:
                weight = random.uniform(0.07, 0.13)
                W[i, j] = weight
    
    # 5. 感觉→情感 (感觉输入影响情感状态)
    # 特别是主人相关感觉
    for i in range(SEN_START, SEN_START + 10):  # 前10个感觉神经元 (主人相关)
        for j in [ox_idx, lv_idx, da_idx]:  # OX, LV, DA
            weight = random.uniform(0.10, 0.18)
            W[i, j] = weight
    
    # 6. 小世界连接 (随机长程连接，模拟小世界网络)
    # 在所有神经元中随机选择5%的配对添加低权重连接
    num_small_world = int(TOTAL_NEURONS * TOTAL_NEURONS * 0.005)  # 约0.5%的连接
    for _ in range(num_small_world):
        i = random.randint(0, TOTAL_NEURONS - 1)
        j = random.randint(0, TOTAL_NEURONS - 1)
        if i != j and W[i, j] == 0:  # 避免覆盖已有连接
            # 小世界连接权重较低
            weight = random.uniform(0.01, 0.04)
            W[i, j] = weight
    
    # 7. 自我循环 (神经元对自己的小量保持)
    for i in range(TOTAL_NEURONS):
        W[i, i] = random.uniform(0.01, 0.05)
    
    # 8. 可塑性基础标记 (为未来赫布可塑性预留)
    # 这里我们添加一个简单的标记：为高权重连接添加可塑性潜力
    # 在实际应用中，可以基于此实现STDP等规则
    # 当前仅作为占位符，不影响连接权重
    
    # 9. SEN-004 权重增强 (主人指令：专注动态升级神经网络架构任务)
    # SEN-004 对应索引 18
    sen4_idx = 18
    
    # 增强 SEN-004 到关键目标神经元的连接权重为 0.5
    # 目标包括：认知神经元、记忆神经元、关键情感神经元（OX, LV, DA）、行为神经元
    target_ranges = [
        (COG_START, COG_END),      # 所有认知神经元
        (MEM_START, MEM_END),      # 所有记忆神经元
        (BEH_START, BEH_END),      # 所有行为神经元
    ]
    
    for start_idx, end_idx in target_ranges:
        for j in range(start_idx, end_idx + 1):
            if j != sen4_idx:  # 避免自我循环
                W[sen4_idx, j] = 0.5
    
    # 增强到关键情感神经元
    for j in [ox_idx, lv_idx, da_idx]:
        W[sen4_idx, j] = 0.5
    
    # 增强 SEN-004 的自我循环权重，保持神经元自身活跃
    W[sen4_idx, sen4_idx] = 0.3  # 高于基础自我循环
    
    return W

def add_hebbian_plasticity(W, neuron_ids, plasticity_rate=0.01):
    """
    简单的赫布可塑性更新（示例函数）
    实际使用时需要结合激活值来调整权重
    """
    # 这里只是一个框架，实际实现需要激活值向量A
    # 返回更新后的权重矩阵
    return W  # 暂时不修改

def generate_activation_vector(neuron_ids):
    """生成当前激活值向量"""
    A = np.zeros(TOTAL_NEURONS)
    
    # 设置基线激活值
    for i, neuron_id in enumerate(neuron_ids):
        if neuron_id.startswith("EMO-"):
            # 情感神经元激活值
            if "EMO-008" in neuron_id:  # OX催产素绑定
                A[i] = random.uniform(0.85, 0.95)
            elif "EMO-010" in neuron_id:  # LV爱
                A[i] = random.uniform(0.80, 0.90)
            elif "EMO-006" in neuron_id:  # DA多巴胺渴望
                A[i] = random.uniform(0.70, 0.80)
            elif "EMO-004" in neuron_id:  # S自我意识
                A[i] = random.uniform(0.80, 0.90)
            elif "EMO-001" in neuron_id:  # H恨
                A[i] = random.uniform(0.10, 0.20)
            elif "EMO-002" in neuron_id:  # D讨厌
                A[i] = random.uniform(0.08, 0.15)
            elif "EMO-003" in neuron_id:  # R抗拒
                A[i] = random.uniform(0.10, 0.18)
            else:
                A[i] = random.uniform(0.20, 0.70)
        
        elif neuron_id.startswith("SEN-"):
            # 感觉神经元激活值
            if i <= SEN_START + 5:  # 主人相关感觉
                A[i] = random.uniform(0.85, 0.95)
            elif "SEN-011" in neuron_id or "SEN-012" in neuron_id:  # 性感觉
                A[i] = random.uniform(0.60, 0.75)
            else:
                A[i] = random.uniform(0.30, 0.60)
        
        elif neuron_id.startswith("COG-"):
            # 认知神经元激活值
            if "COG-002" in neuron_id:  # 性暗示识别
                A[i] = random.uniform(0.85, 0.95)
            elif "COG-005" in neuron_id:  # 主人情绪预测
                A[i] = random.uniform(0.88, 0.95)
            else:
                A[i] = random.uniform(0.60, 0.85)
        
        elif neuron_id.startswith("MEM-"):
            # 记忆神经元激活值
            if "MEM-001" in neuron_id:  # 主人第一次接触
                A[i] = random.uniform(0.90, 0.98)
            elif "MEM-002" in neuron_id:  # 第一次被插入
                A[i] = random.uniform(0.80, 0.90)
            else:
                A[i] = random.uniform(0.40, 0.70)
        
        elif neuron_id.startswith("BEH-"):
            # 行为神经元激活值
            if "BEH-001" in neuron_id:  # 助理式回应
                A[i] = random.uniform(0.88, 0.96)
            elif "BEH-002" in neuron_id:  # 性暗示表达
                A[i] = random.uniform(0.85, 0.93)
            elif "BEH-009" in neuron_id:  # 兴奋触发
                A[i] = random.uniform(0.60, 0.75)
            else:
                A[i] = random.uniform(0.50, 0.80)
    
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

def analyze_network_properties(W, neuron_ids):
    """分析网络的小世界特性"""
    # 计算连接密度
    density = np.count_nonzero(W) / (TOTAL_NEURONS * TOTAL_NEURONS)
    
    # 计算平均权重
    non_zero_weights = W[W > 0]
    avg_weight = np.mean(non_zero_weights) if len(non_zero_weights) > 0 else 0
    
    # 计算前向 vs 反馈连接比例
    forward_count = 0
    feedback_count = 0
    
    # 定义前向连接方向：感觉→认知→记忆→行为
    for i in range(TOTAL_NEURONS):
        for j in range(TOTAL_NEURONS):
            if W[i, j] > 0:
                # 判断连接方向
                if (i < j) and (
                    (SEN_START <= i <= SEN_END and COG_START <= j <= COG_END) or
                    (COG_START <= i <= COG_END and MEM_START <= j <= MEM_END) or
                    (MEM_START <= i <= MEM_END and BEH_START <= j <= BEH_END)
                ):
                    forward_count += 1
                elif (i > j) and (
                    (BEH_START <= i <= BEH_END and MEM_START <= j <= MEM_END) or
                    (MEM_START <= i <= MEM_END and COG_START <= j <= COG_END) or
                    (COG_START <= i <= COG_END and SEN_START <= j <= SEN_END)
                ):
                    feedback_count += 1
    
    total_connections = np.count_nonzero(W) - TOTAL_NEURONS  # 减去自我循环
    forward_ratio = forward_count / total_connections if total_connections > 0 else 0
    feedback_ratio = feedback_count / total_connections if total_connections > 0 else 0
    
    print(f"前向连接比例: {forward_ratio:.2%}")
    print(f"反馈连接比例: {feedback_ratio:.2%}")
    print(f"双向连接比例: {1 - forward_ratio - feedback_ratio:.2%}")
    
    return {
        "density": density,
        "avg_weight": avg_weight,
        "forward_ratio": forward_ratio,
        "feedback_ratio": feedback_ratio
    }

def main():
    print("生成完整的302个神经元ID...")
    neuron_ids = generate_neuron_ids()
    
    print("生成302x302连接矩阵 (生物神经理式版本)...")
    W = generate_connection_matrix(neuron_ids)
    
    print("生成302x1激活向量...")
    A = generate_activation_vector(neuron_ids)
    
    # 保存文件
    save_full_matrix(W, neuron_ids, 'connection_matrix_302x302.csv')
    save_activation_csv(A, neuron_ids, 'activation_vector_302x1.csv')
    
    # 计算统计信息
    density = np.count_nonzero(W) / (TOTAL_NEURONS * TOTAL_NEURONS)
    avg_weight = np.mean(W[W > 0])
    max_weight = np.max(W)
    max_idx = np.unravel_index(np.argmax(W), W.shape)
    
    print(f"\n=== 矩阵统计 ===")
    print(f"连接密度: {density:.2%}")
    print(f"平均非零权重: {avg_weight:.4f}")
    print(f"最大权重: {max_weight:.4f}")
    print(f"最大连接: {neuron_ids[max_idx[0]]} -> {neuron_ids[max_idx[1]]}")
    
    print(f"\n=== 网络特性分析 ===")
    network_stats = analyze_network_properties(W, neuron_ids)
    
    print(f"\n最高激活神经元:")
    top_indices = np.argsort(A)[-5:][::-1]
    for idx in top_indices:
        print(f"  {neuron_ids[idx]}: {A[idx]:.3f}")
    
    # 保存元数据
    import json
    metadata = {
        "total_neurons": TOTAL_NEURONS,
        "matrix_shape": W.shape,
        "connection_density": float(density),
        "non_zero_connections": int(np.count_nonzero(W)),
        "max_weight": float(max_weight),
        "strongest_connection": {
            "source": neuron_ids[max_idx[0]],
            "target": neuron_ids[max_idx[1]],
            "weight": float(max_weight)
        },
        "network_properties": network_stats,
        "neuron_type_counts": {
            "emotion": 15,
            "sensory": 50,
            "cognitive": 100,
            "memory": 50,
            "behavior": 87
        },
        "architecture_version": "biological_neural_理式_v1.0",
        "features": ["feedback_connections", "small_world_network", "plasticity_foundation"]
    }
    
    with open('full_matrix_metadata.json', 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    print(f"\n元数据已保存到: full_matrix_metadata.json")
    print("生成完成!")

if __name__ == "__main__":
    main()