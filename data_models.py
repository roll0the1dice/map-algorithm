# data_models.py

from dataclasses import dataclass, field
import random
from typing import List, Optional, Dict
from utils import link_relation

@dataclass
class VNode:
    """代表一个虚拟节点 (VNode)"""
    size: int
    links: List[int] = field(default_factory=list)

    def set_links(self, links: List[int]) -> 'VNode':
        """设置 vnode 的 links 并支持链式调用。"""
        self.links = links
        return self

@dataclass
class BlockDevice:
    """代表一个块设备 (BlockDevice)"""
    name: str
    size: float = 0.0
    pool_name: Optional[str] = None
    vnodes: List[VNode] = field(default_factory=list)

@dataclass
class Node:
    """代表一个物理存储节点 (Node)"""
    uuid: str
    block_devices: List[BlockDevice] = field(default_factory=list)

    def add_block_device(self, device: BlockDevice) -> None:
        """向节点添加一个块设备。"""
        self.block_devices.append(device)

    def total_vnode(self) -> int:
        """返回该节点所有 block_devices 上 vnodes 的总数。"""
        return sum(len(device.vnodes) for device in self.block_devices)

    def average_num(self, total_vnode: int) -> List[int]:
        """平均分配 total_vnode 到所有 block_devices，尽量均匀。"""
        n = len(self.block_devices)
        if n == 0:
            return []
        base = total_vnode // n
        remainder = total_vnode % n
        return [base + 1 if i < remainder else base for i in range(n)]

    def init_balance(self, link_size: int, link_group_amount: int, vnode_lists: List[List[int]]):
        """初始化节点的 vnode 分布均衡。"""
        print(f"节点 {self.uuid}: 准备进行 vnode 均衡...")
        _random_vnode_list(link_group_amount, vnode_lists)
        print(f"节点 {self.uuid}: Vnode 列表随机化完成。")
        init_vnode_info(self, link_size, link_group_amount, vnode_lists)
        print(f"节点 {self.uuid}: Vnode 已成功分配到磁盘。")

# ----------------- 辅助算法 -----------------
def _random_vnode_list(link_group_amount: int, vnode_lists: List[List[int]]):
    """
    对 vnode 列表进行分组随机化。
    这个算法将 vnode 列表视为一维数组，并根据 vnode ID % link_group_amount 的值
    将其分割成多个“块”。在每个块内部，vnode 的位置会被随机打乱。
    """
    if not any(vnode_lists):
        return
    flat_vnode_list = [v for sublist in vnode_lists for v in sublist]
    total_vnodes = len(flat_vnode_list)
    bit_set = [False] * link_group_amount
    block_end_indexes = []
    for i, vnode_id in enumerate(flat_vnode_list):
        group_id = vnode_id % link_group_amount
        if bit_set[group_id]:
            block_end_indexes.append(i)
            bit_set = [False] * link_group_amount
        bit_set[group_id] = True
    block_end_indexes.append(total_vnodes)
    new_flat_vnode_list = [0] * total_vnodes
    last_block_end = 0
    for block_end in block_end_indexes:
        block_size = block_end - last_block_end
        original_block = flat_vnode_list[last_block_end:block_end]
        shuffled_positions = list(range(block_size))
        random.shuffle(shuffled_positions)
        for i in range(block_size):
            new_position_in_block = shuffled_positions[i]
            absolute_new_position = last_block_end + new_position_in_block
            new_flat_vnode_list[absolute_new_position] = original_block[i]
        last_block_end = block_end
    flat_index = 0
    for sublist in vnode_lists:
        for i in range(len(sublist)):
            sublist[i] = new_flat_vnode_list[flat_index]
            flat_index += 1

def move(node: 'Node', vnode_to_add: 'VNode', link_group_amount: int, target_device: 'BlockDevice') -> bool:
    """
    在一个节点内的磁盘之间移动 vnode，以解决 link group 冲突。
    """
    group_to_add = vnode_to_add.links[0] % link_group_amount
    for intermediary_device in node.block_devices:
        if intermediary_device is target_device:
            continue
        if group_to_add in intermediary_device.get_link_group_count():
            continue
        for vnode_to_swap in list(intermediary_device.vnodes):
            group_to_swap = vnode_to_swap.links[0] % link_group_amount
            if group_to_swap not in target_device.get_link_group_count():
                intermediary_device.vnodes.remove(vnode_to_swap)
                intermediary_device.get_link_group_count().pop(group_to_swap, None)
                target_device.vnodes.append(vnode_to_swap)
                target_device.get_link_group_count()[group_to_swap] = 1
                intermediary_device.vnodes.append(vnode_to_add)
                intermediary_device.get_link_group_count()[group_to_add] = 1
                print(f"成功执行了一次 vnode 交换：vnode group {group_to_add} 已移至磁盘 {intermediary_device.name}，vnode group {group_to_swap} 已移至磁盘 {target_device.name}。")
                return True
    return False

def init_vnode_info(node: 'Node', link_size: int, link_group_amount: int, vnode_lists: List[List[int]]):
    """
    将 vnode 列表中的 vnode 分配到指定节点的各个块设备上。
    """
    total_vnode = sum(len(sublist) for sublist in vnode_lists)
    if total_vnode == 0:
        return
    average_counts = node.average_num(total_vnode)
    block_devices = node.block_devices
    print("阶段 1：开始初步贪心分配...")
    for i, device in enumerate(block_devices):
        disk_flag: Dict[int, int] = {}
        for sublist in reversed(vnode_lists):
            iterator = iter(sublist)
            temp_list = []
            for vnode_id in iterator:
                if disk_flag.get(vnode_id % link_group_amount) is None:
                    vnode = VNode(link_size).set_links(link_relation(vnode_id, link_size, link_group_amount))
                    device.vnodes.append(vnode)
                    disk_flag[vnode_id % link_group_amount] = 1
                else:
                    temp_list.append(vnode_id)
                if len(disk_flag) == average_counts[i]:
                    temp_list.extend(iterator)
                    break
            sublist[:] = temp_list
            if len(disk_flag) == average_counts[i]:
                break
    print("阶段 2：开始处理剩余的 vnode...")
    remaining_vnodes = [v for sublist in vnode_lists for v in sublist]
    if not remaining_vnodes:
        print("所有 vnode 已在阶段 1 分配完毕。")
        return
    for device in block_devices:
        device.count_link_group(link_group_amount)
    for v_id in remaining_vnodes:
        assigned = False
        for i, device in enumerate(block_devices):
            if len(device.vnodes) < average_counts[i]:
                v_group = v_id % link_group_amount
                if v_group in device.get_link_group_count():
                    vnode_to_add = VNode(link_size).set_links(link_relation(v_id, link_size, link_group_amount))
                    if not move(node, vnode_to_add, link_group_amount, device):
                        raise RuntimeError("节点初始化错误：move 函数失败。")
                else:
                    vnode_to_add = VNode(link_size).set_links(link_relation(v_id, link_size, link_group_amount))
                    device.vnodes.append(vnode_to_add)
                    device.get_link_group_count()[v_group] = device.get_link_group_count().get(v_group, 0) + 1
                assigned = True
                break
        if not assigned:
            print(f"无法为 vnode {v_id} 找到合适的磁盘。")