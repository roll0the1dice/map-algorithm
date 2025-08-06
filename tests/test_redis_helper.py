import pytest
from unittest.mock import MagicMock, patch
import redis_helper

def test_get_redis_connection():
    conn = redis_helper.get_redis_connection(6, host='localhost', port=6379)
    assert conn.connection_pool.connection_kwargs['db'] == 6

def test_get_redis_run_id():
    mock_client = MagicMock()
    mock_client.info.return_value = {'run_id': 'abc123'}
    with patch('redis_helper.redis.Redis', return_value=mock_client):
        run_id = redis_helper.get_redis_run_id(mock_client)
        assert run_id == 'abc123'

# load_nodes_from_redis 需依赖真实 Redis 或更复杂 mock，可在集成测试中补充