import asyncio
import logging

from core.config import settings
from services.consumer import RedisConsumer
from services.pipeline import FramePipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)

logger = logging.getLogger(__name__)


async def main() -> None:
    pipeline = FramePipeline()
    await pipeline.initialize()

    consumer = RedisConsumer(settings.redis_url)
    await consumer.connect()

    logger.info("Detector avviato e in ascolto")

    try:
        # consumer.run e pipeline.cleanup_loop girano in parallelo
        await asyncio.gather(
            consumer.run(pipeline.process),
            pipeline.cleanup_loop(),
        )
    except asyncio.CancelledError:
        logger.info("Detector arrestato")
    finally:
        await consumer.close()
        await pipeline.close()


if __name__ == "__main__":
    asyncio.run(main())
