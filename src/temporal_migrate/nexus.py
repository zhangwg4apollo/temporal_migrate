import base64

from google.protobuf.json_format import MessageToDict
from loguru import logger
from temporalio.api.common.v1 import Payload
from temporalio.api.nexus.v1 import EndpointSpec, EndpointTarget
from temporalio.api.operatorservice.v1 import (
    CreateNexusEndpointRequest,
    ListNexusEndpointsRequest,
)

from temporal_migrate.temporal_client import create_client


async def list_nexus_endpoints(address: str, tls: bool) -> list[dict]:
    logger.info("连接 Temporal: address={}, tls={}", address, tls)
    client = await create_client(address, tls=tls)

    logger.info("列出所有 Nexus Endpoints")
    list_resp = await client.operator_service.list_nexus_endpoints(
        ListNexusEndpointsRequest()
    )

    records = []
    for ep in list_resp.endpoints:
        ep_dict = MessageToDict(ep)
        records.append(ep_dict)

    logger.info("共找到 {} 个 Nexus Endpoints", len(records))
    return records


async def create_nexus_endpoints(address: str, tls: bool, records: list[dict]) -> None:
    logger.info("连接 Temporal: address={}, tls={}", address, tls)
    client = await create_client(address, tls=tls)

    for record in records:
        name = record["spec"]["name"]
        description = record["spec"].get("description")
        namespace = record["spec"]["target"]["worker"]["namespace"]
        task_queue = record["spec"]["target"]["worker"]["taskQueue"]

        payload = None
        if description:
            payload = Payload(
                metadata={"encoding": b"json/plain"},
                data=base64.b64decode(description["data"]),
            )

        spec = EndpointSpec(
            name=name,
            description=payload,
            target=EndpointTarget(
                worker=EndpointTarget.Worker(
                    namespace=namespace,
                    task_queue=task_queue,
                ),
            ),
        )

        try:
            resp = await client.operator_service.create_nexus_endpoint(
                CreateNexusEndpointRequest(spec=spec)
            )
            logger.success(
                "创建 Nexus Endpoint 成功: {} | endpoint_id={}", name, resp.endpoint.id
            )
        except Exception as e:
            logger.warning("创建 Nexus Endpoint 失败（可能已存在）: {} | {}", name, e)
