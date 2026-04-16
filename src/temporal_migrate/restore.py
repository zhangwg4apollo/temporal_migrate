import json
from pathlib import Path

from loguru import logger
from temporalio.client import ScheduleAlreadyRunningError

from temporal_migrate.config import load_config
from temporal_migrate.models import BackupDocument
from temporal_migrate.temporal_client import create_client


async def _restore_one(
    client,
    input_path: Path,
) -> tuple[int, int, int]:
    logger.info("读取备份文件: {}", input_path)
    document = BackupDocument.from_dict(
        json.loads(Path(input_path).read_text(encoding="utf-8"))
    )

    logger.info("检查目标 namespace 中已有的 schedules")
    existing_ids: set[str] = set()
    async for item in await client.list_schedules():
        existing_ids.add(item.id)

    created = 0
    skipped = 0
    failed = 0

    for record in document.schedules:
        if record.schedule_id in existing_ids:
            logger.warning("schedule 已存在，跳过: {}", record.schedule_id)
            skipped += 1
            continue

        logger.info("恢复 schedule: {}", record.schedule_id)
        try:
            await client.create_schedule(
                record.schedule_id,
                record.to_schedule(),
            )
            existing_ids.add(record.schedule_id)
            created += 1
        except ScheduleAlreadyRunningError:
            logger.warning("schedule 已存在，跳过: {}", record.schedule_id)
            existing_ids.add(record.schedule_id)
            skipped += 1
        except Exception:
            failed += 1
            logger.exception("恢复 schedule 失败: {}", record.schedule_id)

    return created, skipped, failed


async def restore_schedules(namespace: str) -> None:
    cfg = load_config()
    endpoint = cfg.target

    input_path = cfg.output_dir / f"{namespace}-schedules.json"
    client = await create_client(endpoint.address, endpoint.tls, namespace)

    created, skipped, failed = await _restore_one(client, input_path)

    logger.info(
        "恢复完成: created={}, skipped={}, failed={}",
        created,
        skipped,
        failed,
    )


async def restore_all_ns() -> None:
    from temporal_migrate.namespace import list_namespaces

    cfg = load_config()
    endpoint = cfg.target

    logger.info("获取所有 namespace")
    ns_records = await list_namespaces(address=endpoint.address, tls=endpoint.tls)
    namespaces = [r["namespaceInfo"]["name"] for r in ns_records]

    total_created = total_skipped = total_failed = 0

    for ns in namespaces:
        input_path = cfg.output_dir / f"{ns}-schedules.json"
        if not input_path.exists():
            logger.info("跳过，不存在: {}", input_path)
            continue

        client = await create_client(endpoint.address, endpoint.tls, ns)
        created, skipped, failed = await _restore_one(client, input_path)
        total_created += created
        total_skipped += skipped
        total_failed += failed

    logger.info(
        "全部恢复完成: created={}, skipped={}, failed={}",
        total_created,
        total_skipped,
        total_failed,
    )
