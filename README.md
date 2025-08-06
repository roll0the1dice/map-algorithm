# 分布式存储池管理系统

## 项目简介
本项目用于管理分布式存储池，支持节点、块设备、虚拟节点（VNode）的分布、均衡、校验及与 Redis 的高效交互。代码结构清晰，易于扩展和维护。

## 目录结构
```
pyprojects/
├── data_models.py         # 数据结构定义（Node, BlockDevice, VNode）
├── redis_helper.py        # Redis 连接与数据装载封装
├── storage_pool.py        # 存储池业务逻辑与分布算法
├── utils.py               # 通用算法和工具函数
├── main_loader.py         # 主流程入口示例
├── tests/                 # 单元测试目录
│   ├── test_models.py
│   ├── test_redis_helper.py
│   └── test_storage_pool.py
└── README.md              # 项目说明文档
```

## 主要模块说明
- **data_models.py**：定义核心数据结构及本地操作方法。
- **redis_helper.py**：封装所有 Redis 相关操作，提供统一接口。
- **storage_pool.py**：实现存储池的分布、均衡、校验等业务逻辑。
- **utils.py**：存放通用算法（如 link_relation、平均分配等）。
- **main_loader.py**：主流程入口示例，演示如何加载节点数据。

## 使用方法
1. 配置 Redis 服务并准备相关数据。
2. 使用 `main_loader.py` 或自定义入口加载节点数据。
3. 调用 `storage_pool.py` 的相关方法进行分布与校验。
4. 可通过 `redis_helper.py` 统一管理 Redis 连接和数据操作。

## 重构亮点
- 明确分层，解耦数据模型、业务逻辑、数据访问、工具函数。
- 所有 Redis 相关操作集中管理，便于维护和扩展。
- 代码注释和类型提示齐全，易于理解和二次开发。
- 支持单元测试，保证各模块独立可测。

## 测试说明
- 测试用例位于 `tests/` 目录。
- 推荐使用 pytest 运行测试：
  ```bash
  pytest tests/
  ```
- 可根据实际业务扩展测试用例，覆盖数据模型、Redis 操作、分布算法等。