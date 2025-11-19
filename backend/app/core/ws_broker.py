import asyncio
import json
import contextlib
import os
from typing import Callable, Awaitable, Optional
from redis.asyncio import Redis
from redis.asyncio.cluster import RedisCluster
try:
    from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
except Exception:
    AIOKafkaProducer = None
    AIOKafkaConsumer = None
from app.core.config import settings


class WSBroker:
    def __init__(self):
        self.redis: Optional[Redis] = None
        self.task: Optional[asyncio.Task] = None
        self.handler: Optional[Callable[[dict], Awaitable[None]]] = None

    def set_handler(self, handler: Callable[[dict], Awaitable[None]]):
        self.handler = handler

    async def start(self):
        if (settings.BROKER_TYPE or "redis") == "kafka" and AIOKafkaConsumer:
            loop = asyncio.get_event_loop()
            self.kafka_consumer = AIOKafkaConsumer(
                "ws-events",
                bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP"),
                group_id=os.getenv("KAFKA_GROUP", "ws-group")
            )
            await self.kafka_consumer.start()
        else:
            if self.redis is None:
                nodes = os.getenv("REDIS_CLUSTER_NODES")
                if nodes:
                    startup_nodes = [n.strip() for n in nodes.split(",") if n.strip()]
                    self.redis = RedisCluster.from_url(startup_nodes[0], decode_responses=True)
                else:
                    self.redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        if self.task is None:
            self.task = asyncio.create_task(self._run())

    async def stop(self):
        if self.task:
            self.task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self.task
            self.task = None
        if hasattr(self, "kafka_consumer") and self.kafka_consumer:
            await self.kafka_consumer.stop()
            self.kafka_consumer = None
        if self.redis:
            await self.redis.close()
            self.redis = None

    async def publish(self, channel: str, message: dict):
        if (settings.BROKER_TYPE or "redis") == "kafka" and AIOKafkaProducer:
            if not hasattr(self, "kafka_producer") or self.kafka_producer is None:
                self.kafka_producer = AIOKafkaProducer(bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP"))
                await self.kafka_producer.start()
            await self.kafka_producer.send_and_wait("ws-events", json.dumps(message).encode("utf-8"))
            return
        if self.redis is None:
            nodes = os.getenv("REDIS_CLUSTER_NODES")
            if nodes:
                startup_nodes = [n.strip() for n in nodes.split(",") if n.strip()]
                self.redis = RedisCluster.from_url(startup_nodes[0], decode_responses=True)
            else:
                self.redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        await self.redis.publish(channel, json.dumps(message))

    async def _run(self):
        if (settings.BROKER_TYPE or "redis") == "kafka" and AIOKafkaConsumer and hasattr(self, "kafka_consumer") and self.kafka_consumer:
            async for msg in self.kafka_consumer:
                try:
                    payload = json.loads(msg.value.decode("utf-8"))
                except Exception:
                    continue
                if self.handler:
                    try:
                        await self.handler(payload)
                    except Exception:
                        pass
        else:
            pubsub = self.redis.pubsub()
            await pubsub.psubscribe("ws:*")
            async for m in pubsub.listen():
                if m.get("type") not in ("message", "pmessage"):
                    continue
                data = m.get("data")
                try:
                    payload = json.loads(data)
                except Exception:
                    continue
                if self.handler:
                    try:
                        await self.handler(payload)
                    except Exception:
                        pass


broker = WSBroker()