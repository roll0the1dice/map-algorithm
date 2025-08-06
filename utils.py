def link_relation(vnode: int, link_size: int, link_group_amount: int) -> list[int]:
    """计算一个 link group 中的相关 vnode。"""
    res = [0] * link_size
    node_index = vnode // link_group_amount
    offset_to_node_first = vnode % link_group_amount
    for i in range(link_size):
        res[i] = offset_to_node_first + (node_index + i) % link_size * link_group_amount
    return res

def average_vnode(vnode_num: int, divisor: int) -> list[int]:
    """将 vnode_num 尽可能均匀地分配到 divisor 个分区中。"""
    if divisor == 0:
        return []
    base_count = vnode_num // divisor
    remainder = vnode_num % divisor
    result = [0] * divisor
    for i in range(divisor):
        if i < remainder:
            result[i] = base_count + 1
        else:
            result[i] = base_count
    return result