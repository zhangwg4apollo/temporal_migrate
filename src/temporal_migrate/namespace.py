from google.protobuf.duration_pb2 import Duration
from google.protobuf.json_format import MessageToDict
from loguru import logger

from temporal_migrate.temporal_client import create_client


async def list_namespaces(address: str, tls: bool) -> list[dict]:
    logger.info("连接 Temporal: address={}, tls={}", address, tls)
    client = await create_client(address, tls=tls)

    logger.info("列出所有 namespace")
    from temporalio.api.workflowservice.v1 import ListNamespacesRequest

    response = await client.workflow_service.list_namespaces(ListNamespacesRequest())

    records = [MessageToDict(ns) for ns in response.namespaces]
    logger.info("共找到 {} 个 namespace", len(records))
    return records


async def create_namespaces(address: str, tls: bool, records: list[dict]) -> None:
    logger.info("连接 Temporal: address={}, tls={}", address, tls)
    client = await create_client(address, tls=tls)

    from temporalio.api.workflowservice.v1 import RegisterNamespaceRequest

    for record in records:
        ns_name = record["namespaceInfo"]["name"]
        raw_ttl = record["config"]["workflowExecutionRetentionTtl"]
        ttl_seconds = int(raw_ttl.rstrip("s"))
        description = record["namespaceInfo"].get("description", "")

        try:
            await client.workflow_service.register_namespace(
                RegisterNamespaceRequest(
                    namespace=ns_name,
                    workflow_execution_retention_period=Duration(seconds=ttl_seconds),
                    description=description,
                )
            )
            logger.success("创建 namespace 成功: {}", ns_name)
        except Exception as e:
            logger.warning("创建 namespace 失败（可能已存在）: {} | {}", ns_name, e)
