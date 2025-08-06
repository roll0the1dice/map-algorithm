import redis
import json
from typing import List, Dict, Set
from data_models import Node, BlockDevice, VNode

# Redis连接工厂

def get_redis_connection(db: int, host: str = '127.0.0.1', port: int = 6379) -> redis.Redis:
    return redis.Redis(host=host, port=port, db=db, decode_responses=True)


def get_redis_run_id(client: redis.Redis) -> str:
    """获取 Redis 服务器的 run_id。"""
    return client.info('server')['run_id']


def load_nodes_from_redis(pool: str, prefix: str, host: str = '127.0.0.1', port: int = 6379) -> List[Node]:
    """
    从 Redis 加载节点、块设备和 VNode 信息。
    """
    r_db6 = get_redis_connection(6, host, port)
    r_db8 = get_redis_connection(8, host, port)
    r_db10 = get_redis_connection(10, host, port)

    nodes: List[Node] = []
    block_device_map: Dict[str, BlockDevice] = {}

    # 1. 从数据库8加载所有基础 Node
    all_uuids: Set[str] = r_db8.keys('*')
    for uuid in all_uuids:
        nodes.append(Node(uuid=uuid))

    # 2. 遍历所有 Node，从数据库10加载其关联的块设备
    for node in nodes:
        lun_keys: Set[str] = r_db10.keys(f'{node.uuid}@fs*')
        for key in lun_keys:
            lun_info = r_db10.hgetall(key)
            lun_size = lun_info.get("lun_size")
            pool_name = lun_info.get("pool")
            if lun_size and pool_name and pool_name.lower() == pool.lower():
                _, lun_name_from_key = key.split('@', 1)
                device = BlockDevice(name=lun_name_from_key)
                device.size = float(lun_size)
                device.pool_name = pool_name
                node.add_block_device(device)
                block_device_map[key] = device

    # 3. 从数据库6扫描 VNode，确保操作的原子性（通过 run_id 检查）
    # TODO: 可根据需要实现 SCAN 或 run_id 检查
    vnode_set: Set[str] = set()

    # 4. 处理扫描到的 VNode，并将其关联到相应的块设备
    for key in vnode_set:
        vnode_map = r_db6.hgetall(key)
        s_uuid = vnode_map.get("s_uuid")
        lun_name = vnode_map.get("lun_name")
        link_json = vnode_map.get("link")
        if not all([s_uuid, lun_name, link_json]):
            continue
        block_key = f"{s_uuid}@{lun_name}"
        block_device = block_device_map.get(block_key)
        if block_device is None:
            block_device_map[block_key] = BlockDevice(name=lun_name)
            raise Exception(f"关联错误：找不到 VNode '{key}' 对应的块设备 '{block_key}'")
        try:
            link_list: List[int] = json.loads(link_json)
            vnode = VNode(size=len(link_list), links=link_list)
            block_device.vnodes.append(vnode)
        except json.JSONDecodeError:
            continue
    return nodes