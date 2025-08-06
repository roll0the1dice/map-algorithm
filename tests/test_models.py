import pytest
from data_models import Node, BlockDevice, VNode

def test_node_add_block_device():
    node = Node(uuid='n1')
    device = BlockDevice(name='d1')
    node.add_block_device(device)
    assert len(node.block_devices) == 1
    assert node.block_devices[0].name == 'd1'

def test_total_vnode():
    node = Node(uuid='n2')
    device1 = BlockDevice(name='d1')
    device2 = BlockDevice(name='d2')
    device1.vnodes.append(VNode(size=3, links=[1,2,3]))
    device2.vnodes.append(VNode(size=2, links=[4,5]))
    node.add_block_device(device1)
    node.add_block_device(device2)
    assert node.total_vnode() == 2

def test_average_num():
    node = Node(uuid='n3')
    for i in range(3):
        node.add_block_device(BlockDevice(name=f'd{i}'))
    avg = node.average_num(8)
    assert sum(avg) == 8
    assert max(avg) - min(avg) <= 1

def test_vnode_set_links():
    vnode = VNode(size=2)
    vnode.set_links([10, 20])
    assert vnode.links == [10, 20]