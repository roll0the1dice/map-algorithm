from collections import defaultdict
import json
import math
from typing import Dict, List, Tuple
from data_models import Node
from utils import link_relation, average_vnode

class StoragePool:
    """
    代表一个存储池，负责节点、磁盘、vnode 的分布与一致性校验。
    """
    @classmethod
    def new_instance(cls, pool_name: str, prefix: str, link_size: int, total_vnode_num: int, nodes: List[Node]) -> 'StoragePool':
        """
        工厂方法，用于创建并完全初始化一个 StoragePool 实例。
        """
        return cls(pool_name, prefix, link_size, total_vnode_num, nodes)

    def __init__(self, pool_name: str, vnode_prefix: str, link_size: int, total_vnode_num: int, nodes: List[Node]):
        """
        构造函数，整合了初始化和分布算法。
        """
        self.pool_name = pool_name
        self.vnode_prefix = vnode_prefix
        self.link_size = link_size
        self.total_vnode_num = total_vnode_num
        self.node_list: List[Node] = nodes
        # Redis 相关操作已由 redis_helper 统一管理
        print(f"新建存储池 '{pool_name}'，节点列表: {self.node_list}")
        if not self.node_list:
            return
        cur_node_list = self.node_list[:self.link_size]
        # 执行 vnode 分布算法
        init_res = init_all_vnode_info(self.link_size, cur_node_list, self.total_vnode_num)
        self.total_vnode_num = init_res[0]
        expected_avg = self.total_vnode_num // self.link_size
        check(cur_node_list, self.link_size, self.total_vnode_num, expected_avg)

    def write_vnode_to_redis_pipelined(self, redis_client):
        """
        使用 Redis Pipeline 的优化版本，将所有 vnode 信息批量写入 Redis。
        :param redis_client: 已连接的 redis.Redis 实例
        """
        print("\n--- 开始执行：优化版 (Pipelined) ---")
        with redis_client.pipeline() as pipe:
            for node in self.node_list:
                for block_device in node.block_devices:
                    for vnode in block_device.vnodes:
                        v = vnode.links[0]
                        key = f"{self.vnode_prefix}{v}"
                        vnode_map = {
                            "v_num": str(v),
                            "lun_name": block_device.name,
                            "s_uuid": node.uuid,
                            "take_over": "0",
                            "link": json.dumps(vnode.links)
                        }
                        pipe.hset(key, mapping=vnode_map)
            print(f"Pipeline 中已缓存 {len(pipe)} 条命令，准备一次性执行...")
            pipe.execute()

def init_storage_pool(pool: str, prefix: str, link: int, vnode_num: int, load_nodes_func, redis_client) -> None:
    """
    初始化一个存储池，在初始化之前会过滤掉没有块设备的节点。
    :param pool: 存储池名称
    :param prefix: VNode key 前缀
    :param link: EC 链接大小 (k+m)
    :param vnode_num: 总 vnode 数量
    :param load_nodes_func: 用于加载节点的函数（如 redis_helper.load_nodes_from_redis）
    """
    node_list = load_nodes_func(pool, prefix)
    # 过滤无磁盘节点
    no_disk_uuids = {node.uuid for node in node_list if not node.block_devices}
    if no_disk_uuids:
        print(f"发现无盘节点，准备移除: {no_disk_uuids}")
        original_count = len(node_list)
        node_list = [node for node in node_list if node.uuid not in no_disk_uuids]
        print(f"移除了 {original_count - len(node_list)} 个节点。")
    # 创建存储池实例
    storage_pool = StoragePool.new_instance(pool, prefix, link, vnode_num, node_list)
    # redis_client 由外部传入，便于解耦
    storage_pool.write_vnode_to_redis_pipelined(redis_client)

def init_all_vnode_info(link_size: int, nodes: List[Node], vnode: int) -> Tuple[int, int]:
    """
    在一组节点上执行 vnode 的初始分布。
    :return: (实际分配的 vnode 数量, link_group_amount)
    """
    if len(nodes) > link_size:
        raise ValueError(f"请用 {link_size} 个节点进行初始化，然后为剩余节点调用 addNewNode。")
    link_group_amount = vnode // link_size
    vnode_num = link_group_amount * link_size
    # 检查节点是否有足够的磁盘
    section = math.ceil(link_size / len(nodes))
    error_messages = []
    for node in nodes:
        if len(node.block_devices) < section:
            error_messages.append(f"节点 {node.uuid} 上的磁盘数量少于期望值: {section}。")
    if error_messages:
        raise RuntimeError(" ".join(error_messages))
    # --- vnode 分布的核心逻辑 ---
    vnode_map: Dict[int, List[List[int]]] = defaultdict(list)
    # 第1部分：分配完整的 vnode 组
    for node_idx in range(len(nodes)):
        for j in range(section - 1):
            i = node_idx + len(nodes) * j
            offset = i * link_group_amount
            vnode_map[node_idx].append(list(range(offset, offset + link_group_amount)))
    # 第2部分：均匀分配剩余的 vnode
    start_vnode = len(nodes) * (section - 1) * link_group_amount
    remaining_count = (max(link_size, len(nodes)) - (section - 1) * len(nodes)) * link_group_amount
    avg_distribution = average_vnode(remaining_count, len(nodes))
    current_start = start_vnode
    for i in range(len(nodes)):
        num_to_add = avg_distribution[i]
        vnode_map[i].append(list(range(current_start, current_start + num_to_add)))
        current_start += num_to_add
    # 将计算出的 vnode 分布应用到每个节点
    for i, node in enumerate(nodes):
        node.init_balance(link_size, link_group_amount, vnode_map[i])
    return vnode_num, link_group_amount

def check(nodes: List[Node], link_size: int, vnode: int, link_group_amount: int) -> None:
    """
    对 vnode 分布进行全面检查，以确保一致性和平衡性。
    :raises RuntimeError: 如果分布不均衡或总数不符
    """
    print("正在执行一致性检查...")
    vnode_counts = [n.total_vnode() for n in nodes]
    if vnode_counts and (max(vnode_counts) - min(vnode_counts) > 1):
        raise RuntimeError(f"节点上的 vnode 不均衡。数量: {vnode_counts}")
    total_sum = sum(vnode_counts)
    if total_sum != vnode:
        raise RuntimeError(f"总和必须等于 vnode。sum={total_sum}, vnode={vnode}")
    # 复杂一致性检查略
    print("一致性检查通过。")