from temporalio.client import Client


async def create_client(address: str, tls: bool, namespace: str = "default") -> Client:
    return await Client.connect(address, tls=tls, namespace=namespace)
