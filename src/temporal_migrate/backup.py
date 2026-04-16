import json
from datetime import datetime, timezone

from loguru import logger

from temporal_migrate.config import load_config
from temporal_migrate.models import BackupDocument, BackupMeta, ScheduleRecord
from temporal_migrate.temporal_client import create_client
from temporal_migrate.version import __version__


async def backup_schedules(namespace: str) -> None:
    cfg = load_config()
    endpoint = cfg.source

    logger.info("连接 Temporal: address={}, namespace={}", endpoint.address, namespace)
    client = await create_client(endpoint.address, endpoint.tls, namespace)

    logger.info("开始列出 schedules")
    records: list[ScheduleRecord] = []
    async for item in await client.list_schedules():
        logger.info("导出 schedule: {}", item.id)
        description = await client.get_schedule_handle(item.id).describe()
        records.append(
            ScheduleRecord.from_schedule(description.id, description.schedule)
        )

    document = BackupDocument(
        meta=BackupMeta(
            namespace=namespace,
            exported_at=datetime.now(timezone.utc).isoformat(),
            tool_version=__version__,
        ),
        schedules=records,
    )

    output_path = cfg.output_dir / f"{namespace}-schedules.json"
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(document.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    logger.info("导出完成，共 {} 条，已写入 {}", len(records), output_path)


async def backup_all_ns() -> None:
    from temporal_migrate.namespace import list_namespaces

    cfg = load_config()
    endpoint = cfg.source

    logger.info("获取所有 namespace")
    ns_records = await list_namespaces(address=endpoint.address, tls=endpoint.tls)
    namespaces = [r["namespaceInfo"]["name"] for r in ns_records]

    for ns in namespaces:
        await backup_schedules(ns)
