import redis

from app import memory


class FailingRedis:
    def get(self, *args, **kwargs):
        raise redis.ConnectionError("Connection closed by server.")

    def setex(self, *args, **kwargs):
        raise redis.ConnectionError("Connection closed by server.")

    def incr(self, *args, **kwargs):
        raise redis.ConnectionError("Connection closed by server.")

    def expire(self, *args, **kwargs):
        raise redis.ConnectionError("Connection closed by server.")

    def delete(self, *args, **kwargs):
        raise redis.ConnectionError("Connection closed by server.")

    def close(self):
        pass


def install_failing_redis(monkeypatch):
    client = FailingRedis()
    monkeypatch.setattr(memory, "_redis_client", client)
    monkeypatch.setattr(memory, "get_redis", lambda: client)


def test_l4_messages_fallback_when_redis_connection_closes(monkeypatch):
    install_failing_redis(monkeypatch)

    assert memory.get_l4_messages("session") == []
    memory.append_l4_message("session", "user", "hello")


def test_turn_counter_fallback_when_redis_connection_closes(monkeypatch):
    install_failing_redis(monkeypatch)

    assert memory.get_turn_count("session") == 0
    assert memory.increment_turn_count("session") == 0
    memory.reset_turn_count("session")


def test_pending_and_display_state_fallback_when_redis_connection_closes(monkeypatch):
    install_failing_redis(monkeypatch)

    assert memory.get_pending_slots("session") is None
    memory.set_pending_slots("session", {"intent": "tag_qa_list"})
    memory.clear_pending_slots("session")

    assert memory.get_display_tags("session") == []
    memory.set_display_tags("session", [{"tagName": "漫游亚洲漫出次数"}])

    assert memory.get_display_cases("session") == []
    memory.set_display_cases("session", [{"caseName": "校园套餐"}])


def test_checkpoint_fallback_when_redis_connection_closes(monkeypatch):
    install_failing_redis(monkeypatch)
    saver = memory.RedisCheckpointSaver()
    config = {"configurable": {"thread_id": "session", "checkpoint_ns": ""}}
    checkpoint = {"id": "checkpoint-1"}

    assert saver.get_tuple(config) is None
    assert saver.put(config, checkpoint, {})["configurable"]["checkpoint_id"] == "checkpoint-1"
