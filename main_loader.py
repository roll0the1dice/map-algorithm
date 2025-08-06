# main_loader.py
from redis_helper import RedisHelper

def main():
    # 假设 pool="Pool_poo_cache1" 和 prefix="cachea"
    redishelper = RedisHelper()
    loaded_nodes = redishelper.load_nodes_from_redis(pool='Pool_poo_cache1', prefix='cachea')
    print(f"\n成功加载 {len(loaded_nodes)} 个活动节点。")
    for node in loaded_nodes:
        print(node)

if __name__ == "__main__":
    main()