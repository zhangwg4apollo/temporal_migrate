import argparse
import asyncio

from temporal_migrate.backup import backup_all_ns, backup_schedules
from temporal_migrate.config import load_config
from temporal_migrate.logging import configure_logging
from temporal_migrate.namespace import create_namespaces, list_namespaces
from temporal_migrate.nexus import create_nexus_endpoints, list_nexus_endpoints
from temporal_migrate.restore import restore_all_ns, restore_schedules


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="temporal-migrate",
        description="Temporal schedule, namespace and nexus management tools.",
    )
    subparsers = parser.add_subparsers(dest="group", required=True)

    # schedule
    schedule_parser = subparsers.add_parser("schedule", help="Schedule management")
    schedule_sub = schedule_parser.add_subparsers(dest="command", required=True)

    backup_parser = schedule_sub.add_parser("export", help="Export schedules")
    backup_parser.add_argument(
        "-n", "--namespace", dest="namespace", help="Target namespace"
    )

    restore_parser = schedule_sub.add_parser("import", help="Import schedules")
    restore_parser.add_argument(
        "-n", "--namespace", dest="namespace", help="Target namespace"
    )

    # ns
    ns_parser = subparsers.add_parser(
        "ns", help="Namespace management", aliases=["namespace"]
    )
    ns_sub = ns_parser.add_subparsers(dest="command", required=True)
    ns_sub.add_parser("export", help="Export namespaces")
    ns_sub.add_parser("import", help="Import namespaces from JSON")

    # nexus
    nexus_parser = subparsers.add_parser("nexus", help="Nexus endpoint management")
    nexus_sub = nexus_parser.add_subparsers(dest="command", required=True)
    nexus_sub.add_parser("export", help="Export nexus endpoints")
    nexus_sub.add_parser("import", help="Import nexus endpoints from JSON")

    return parser


async def _run(args: argparse.Namespace) -> None:
    cfg = load_config()

    if args.group == "schedule":
        if args.command == "export":
            if args.namespace:
                await backup_schedules(args.namespace)
            else:
                await backup_all_ns()

        elif args.command == "import":
            if args.namespace:
                await restore_schedules(args.namespace)
            else:
                await restore_all_ns()

    elif args.group in ("ns", "namespace"):
        if args.command == "export":
            records = await list_namespaces(
                address=cfg.source.address, tls=cfg.source.tls
            )
            _write_json(cfg.output_dir / "namespaces.json", records)
        elif args.command == "import":
            records = _read_json(cfg.output_dir / "namespaces.json")
            await create_namespaces(
                address=cfg.target.address,
                tls=cfg.target.tls,
                records=records,
            )

    elif args.group == "nexus":
        if args.command == "export":
            records = await list_nexus_endpoints(
                address=cfg.source.address, tls=cfg.source.tls
            )
            _write_json(cfg.output_dir / "nexus_endpoints.json", records)
        elif args.command == "import":
            records = _read_json(cfg.output_dir / "nexus_endpoints.json")
            await create_nexus_endpoints(
                address=cfg.target.address,
                tls=cfg.target.tls,
                records=records,
            )


def _write_json(path, data):
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_json(path):
    import json

    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    configure_logging()
    parser = build_parser()
    args = parser.parse_args()
    asyncio.run(_run(args))
