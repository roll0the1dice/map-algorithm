import pytest
from data_models import Node, BlockDevice
from redis_helper import get_redis_connection, load_nodes_from_redis
from storage_pool import StoragePool, init_all_vnode_info, init_storage_pool

def test_storage_pool_init():
    nodes = [Node(uuid=f'n{i}', block_devices=[BlockDevice(name=f'd{i}')]) for i in range(3)]
    pool = StoragePool('pool1', 'vnode-', 2, 6, nodes)
    assert pool.pool_name == 'pool1'
    assert pool.link_size == 2
    assert len(pool.node_list) == 3

def test_init_all_vnode_info():
    nodes = [Node(uuid=f'n{i}', block_devices=[BlockDevice(name=f'd{i}')]) for i in range(2)]
    vnode_num, link_group_amount = init_all_vnode_info(2, nodes, 4)
    assert vnode_num == 4
    assert link_group_amount == 2
    
def test_init_storage_pool():   
    pool = 'Pool_pool_cache1'
    link = 3
    vnode_num = 63
    db_6 = get_redis_connection(db=6)
    db_15 = get_redis_connection(db=15)
    prefix = db_15.hget(pool, 'prefix')
    print('prefix', prefix)
    for k in db_6.keys('%s*'%prefix):
        db_6.delete(k)
    init_storage_pool(pool=pool, prefix=prefix, link=link, vnode_num=vnode_num, load_nodes_func=load_nodes_from_redis, redis_client=db_6)