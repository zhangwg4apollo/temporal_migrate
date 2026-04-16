from datetime import UTC, datetime, timedelta

from temporalio.api.common.v1 import Payload
from temporalio.client import (
    Schedule,
    ScheduleActionStartWorkflow,
    ScheduleCalendarSpec,
    ScheduleIntervalSpec,
    ScheduleOverlapPolicy,
    SchedulePolicy,
    ScheduleRange,
    ScheduleSpec,
    ScheduleState,
)
from temporalio.common import RetryPolicy

from temporal_migrate.models import BackupDocument, BackupMeta, ScheduleRecord


def test_backup_document_round_trip() -> None:
    schedule = Schedule(
        action=ScheduleActionStartWorkflow(
            workflow="ExampleWorkflow",
            args=[Payload(metadata={"encoding": b"json/plain"}, data=b"[1]")],
            id="example-workflow-id",
            task_queue="default",
            execution_timeout=timedelta(minutes=5),
            run_timeout=timedelta(minutes=3),
            task_timeout=timedelta(seconds=10),
            retry_policy=RetryPolicy(
                initial_interval=timedelta(seconds=2),
                backoff_coefficient=3.0,
                maximum_interval=timedelta(seconds=30),
                maximum_attempts=5,
                non_retryable_error_types=["BadRequest"],
            ),
        ),
        spec=ScheduleSpec(
            calendars=[
                ScheduleCalendarSpec(
                    second=[ScheduleRange(start=0, end=30, step=15)],
                    comment="calendar",
                )
            ],
            intervals=[ScheduleIntervalSpec(every=timedelta(minutes=10))],
            cron_expressions=["0 * * * *"],
            skip=[ScheduleCalendarSpec(comment="skip")],
            start_at=datetime(2026, 4, 9, 12, 0, tzinfo=UTC),
            end_at=datetime(2026, 4, 10, 12, 0, tzinfo=UTC),
            jitter=timedelta(seconds=20),
            time_zone_name="UTC",
        ),
        policy=SchedulePolicy(
            overlap=ScheduleOverlapPolicy.BUFFER_ONE,
            catchup_window=timedelta(minutes=7),
            pause_on_failure=True,
        ),
        state=ScheduleState(paused=True),
    )

    document = BackupDocument(
        meta=BackupMeta(
            namespace="default",
            exported_at="2026-04-09T12:00:00+00:00",
            tool_version="0.1.0",
        ),
        schedules=[ScheduleRecord.from_schedule("example-schedule", schedule)],
    )

    restored = BackupDocument.from_dict(document.to_dict())

    assert restored.meta.namespace == "default"
    assert restored.schedules[0].schedule_id == "example-schedule"
    assert restored.schedules[0].paused is True
    assert restored.schedules[0].policies.overlap == "BUFFER_ONE"
    assert restored.schedules[0].action.workflow == "ExampleWorkflow"
    assert restored.schedules[0].action.workflow_id == "example-workflow-id"
    assert restored.schedules[0].action.args[0].to_payload() == Payload(
        metadata={"encoding": b"json/plain"},
        data=b"[1]",
    )

    recreated = restored.schedules[0].to_schedule()

    assert recreated.state.paused is True
    assert recreated.policy.overlap == ScheduleOverlapPolicy.BUFFER_ONE
    assert recreated.action.workflow == "ExampleWorkflow"
    assert recreated.action.id == "example-workflow-id"
    assert recreated.action.task_queue == "default"
    assert recreated.action.args[0] == Payload(
        metadata={"encoding": b"json/plain"},
        data=b"[1]",
    )
    assert recreated.action.retry_policy is not None
    assert recreated.action.retry_policy.maximum_attempts == 5
    assert recreated.spec.intervals[0].every == timedelta(minutes=10)
    assert recreated.spec.start_at == datetime(2026, 4, 9, 12, 0, tzinfo=UTC)
