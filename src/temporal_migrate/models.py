import base64
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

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


def _datetime_to_string(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _datetime_from_string(value: str | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromisoformat(value)


def _seconds_to_timedelta(value: float | None) -> timedelta | None:
    if value is None:
        return None
    return timedelta(seconds=value)


@dataclass(slots=True)
class PayloadData:
    metadata: dict[str, str]
    data_base64: str

    @classmethod
    def from_payload(cls, payload: Payload) -> PayloadData:
        return cls(
            metadata={
                key: base64.b64encode(value).decode("ascii")
                for key, value in payload.metadata.items()
            },
            data_base64=base64.b64encode(payload.data).decode("ascii"),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PayloadData:
        return cls(
            metadata=dict(data.get("metadata", {})),
            data_base64=data["data_base64"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "metadata": self.metadata,
            "data_base64": self.data_base64,
        }

    def to_payload(self) -> Payload:
        return Payload(
            metadata={
                key: base64.b64decode(value.encode("ascii"))
                for key, value in self.metadata.items()
            },
            data=base64.b64decode(self.data_base64.encode("ascii")),
        )


@dataclass(slots=True)
class RetryPolicyData:
    initial_interval_seconds: float
    backoff_coefficient: float
    maximum_interval_seconds: float | None
    maximum_attempts: int
    non_retryable_error_types: list[str]

    @classmethod
    def from_sdk(cls, policy: RetryPolicy) -> RetryPolicyData:
        return cls(
            initial_interval_seconds=policy.initial_interval.total_seconds(),
            backoff_coefficient=policy.backoff_coefficient,
            maximum_interval_seconds=(
                policy.maximum_interval.total_seconds()
                if policy.maximum_interval is not None
                else None
            ),
            maximum_attempts=policy.maximum_attempts,
            non_retryable_error_types=list(policy.non_retryable_error_types or []),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RetryPolicyData:
        return cls(
            initial_interval_seconds=data["initial_interval_seconds"],
            backoff_coefficient=data["backoff_coefficient"],
            maximum_interval_seconds=data.get("maximum_interval_seconds"),
            maximum_attempts=data["maximum_attempts"],
            non_retryable_error_types=list(data.get("non_retryable_error_types", [])),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "initial_interval_seconds": self.initial_interval_seconds,
            "backoff_coefficient": self.backoff_coefficient,
            "maximum_interval_seconds": self.maximum_interval_seconds,
            "maximum_attempts": self.maximum_attempts,
            "non_retryable_error_types": self.non_retryable_error_types,
        }

    def to_sdk(self) -> RetryPolicy:
        return RetryPolicy(
            initial_interval=timedelta(seconds=self.initial_interval_seconds),
            backoff_coefficient=self.backoff_coefficient,
            maximum_interval=_seconds_to_timedelta(self.maximum_interval_seconds),
            maximum_attempts=self.maximum_attempts,
            non_retryable_error_types=self.non_retryable_error_types,
        )


@dataclass(slots=True)
class ScheduleRangeData:
    start: int
    end: int
    step: int

    @classmethod
    def from_sdk(cls, value: ScheduleRange) -> ScheduleRangeData:
        return cls(start=value.start, end=value.end, step=value.step)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduleRangeData:
        return cls(start=data["start"], end=data["end"], step=data["step"])

    def to_dict(self) -> dict[str, Any]:
        return {"start": self.start, "end": self.end, "step": self.step}

    def to_sdk(self) -> ScheduleRange:
        return ScheduleRange(start=self.start, end=self.end, step=self.step)


@dataclass(slots=True)
class ScheduleCalendarSpecData:
    second: list[ScheduleRangeData] = field(default_factory=list)
    minute: list[ScheduleRangeData] = field(default_factory=list)
    hour: list[ScheduleRangeData] = field(default_factory=list)
    day_of_month: list[ScheduleRangeData] = field(default_factory=list)
    month: list[ScheduleRangeData] = field(default_factory=list)
    year: list[ScheduleRangeData] = field(default_factory=list)
    day_of_week: list[ScheduleRangeData] = field(default_factory=list)
    comment: str | None = None

    @classmethod
    def from_sdk(cls, value: ScheduleCalendarSpec) -> ScheduleCalendarSpecData:
        return cls(
            second=[ScheduleRangeData.from_sdk(item) for item in value.second],
            minute=[ScheduleRangeData.from_sdk(item) for item in value.minute],
            hour=[ScheduleRangeData.from_sdk(item) for item in value.hour],
            day_of_month=[
                ScheduleRangeData.from_sdk(item) for item in value.day_of_month
            ],
            month=[ScheduleRangeData.from_sdk(item) for item in value.month],
            year=[ScheduleRangeData.from_sdk(item) for item in value.year],
            day_of_week=[
                ScheduleRangeData.from_sdk(item) for item in value.day_of_week
            ],
            comment=value.comment,
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduleCalendarSpecData:
        def ranges(name: str) -> list[ScheduleRangeData]:
            return [ScheduleRangeData.from_dict(item) for item in data.get(name, [])]

        return cls(
            second=ranges("second"),
            minute=ranges("minute"),
            hour=ranges("hour"),
            day_of_month=ranges("day_of_month"),
            month=ranges("month"),
            year=ranges("year"),
            day_of_week=ranges("day_of_week"),
            comment=data.get("comment"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "second": [item.to_dict() for item in self.second],
            "minute": [item.to_dict() for item in self.minute],
            "hour": [item.to_dict() for item in self.hour],
            "day_of_month": [item.to_dict() for item in self.day_of_month],
            "month": [item.to_dict() for item in self.month],
            "year": [item.to_dict() for item in self.year],
            "day_of_week": [item.to_dict() for item in self.day_of_week],
            "comment": self.comment,
        }

    def to_sdk(self) -> ScheduleCalendarSpec:
        return ScheduleCalendarSpec(
            second=[item.to_sdk() for item in self.second],
            minute=[item.to_sdk() for item in self.minute],
            hour=[item.to_sdk() for item in self.hour],
            day_of_month=[item.to_sdk() for item in self.day_of_month],
            month=[item.to_sdk() for item in self.month],
            year=[item.to_sdk() for item in self.year],
            day_of_week=[item.to_sdk() for item in self.day_of_week],
            comment=self.comment,
        )


@dataclass(slots=True)
class ScheduleIntervalSpecData:
    every_seconds: float
    offset_seconds: float | None = None

    @classmethod
    def from_sdk(cls, value: ScheduleIntervalSpec) -> ScheduleIntervalSpecData:
        return cls(
            every_seconds=value.every.total_seconds(),
            offset_seconds=(
                value.offset.total_seconds() if value.offset is not None else None
            ),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduleIntervalSpecData:
        return cls(
            every_seconds=data["every_seconds"],
            offset_seconds=data.get("offset_seconds"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "every_seconds": self.every_seconds,
            "offset_seconds": self.offset_seconds,
        }

    def to_sdk(self) -> ScheduleIntervalSpec:
        return ScheduleIntervalSpec(
            every=timedelta(seconds=self.every_seconds),
            offset=_seconds_to_timedelta(self.offset_seconds),
        )


@dataclass(slots=True)
class ScheduleSpecData:
    calendars: list[ScheduleCalendarSpecData] = field(default_factory=list)
    intervals: list[ScheduleIntervalSpecData] = field(default_factory=list)
    cron_expressions: list[str] = field(default_factory=list)
    skip: list[ScheduleCalendarSpecData] = field(default_factory=list)
    start_at: str | None = None
    end_at: str | None = None
    jitter_seconds: float | None = None
    time_zone_name: str | None = None

    @classmethod
    def from_sdk(cls, spec: ScheduleSpec) -> ScheduleSpecData:
        return cls(
            calendars=[
                ScheduleCalendarSpecData.from_sdk(item) for item in spec.calendars
            ],
            intervals=[
                ScheduleIntervalSpecData.from_sdk(item) for item in spec.intervals
            ],
            cron_expressions=list(spec.cron_expressions),
            skip=[ScheduleCalendarSpecData.from_sdk(item) for item in spec.skip],
            start_at=_datetime_to_string(spec.start_at),
            end_at=_datetime_to_string(spec.end_at),
            jitter_seconds=(
                spec.jitter.total_seconds() if spec.jitter is not None else None
            ),
            time_zone_name=spec.time_zone_name,
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduleSpecData:
        return cls(
            calendars=[
                ScheduleCalendarSpecData.from_dict(item)
                for item in data.get("calendars", [])
            ],
            intervals=[
                ScheduleIntervalSpecData.from_dict(item)
                for item in data.get("intervals", [])
            ],
            cron_expressions=list(data.get("cron_expressions", [])),
            skip=[
                ScheduleCalendarSpecData.from_dict(item)
                for item in data.get("skip", [])
            ],
            start_at=data.get("start_at"),
            end_at=data.get("end_at"),
            jitter_seconds=data.get("jitter_seconds"),
            time_zone_name=data.get("time_zone_name"),
        )

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        if self.calendars:
            out["calendars"] = [item.to_dict() for item in self.calendars]
        if self.intervals:
            out["intervals"] = [item.to_dict() for item in self.intervals]
        if self.cron_expressions:
            out["cron_expressions"] = list(self.cron_expressions)
        if self.skip:
            out["skip"] = [item.to_dict() for item in self.skip]
        if self.start_at is not None:
            out["start_at"] = self.start_at
        if self.end_at is not None:
            out["end_at"] = self.end_at
        if self.jitter_seconds is not None:
            out["jitter_seconds"] = self.jitter_seconds
        if self.time_zone_name is not None:
            out["time_zone_name"] = self.time_zone_name
        return out

    def to_sdk(self) -> ScheduleSpec:
        return ScheduleSpec(
            calendars=[item.to_sdk() for item in self.calendars],
            intervals=[item.to_sdk() for item in self.intervals],
            cron_expressions=self.cron_expressions,
            skip=[item.to_sdk() for item in self.skip],
            start_at=_datetime_from_string(self.start_at),
            end_at=_datetime_from_string(self.end_at),
            jitter=_seconds_to_timedelta(self.jitter_seconds),
            time_zone_name=self.time_zone_name,
        )


@dataclass(slots=True)
class ScheduleActionData:
    workflow: str
    workflow_id: str
    task_queue: str
    args: list[PayloadData] = field(default_factory=list)
    execution_timeout_seconds: float | None = None
    run_timeout_seconds: float | None = None
    task_timeout_seconds: float | None = None
    retry_policy: RetryPolicyData | None = None

    @classmethod
    def from_sdk(cls, action: ScheduleActionStartWorkflow) -> ScheduleActionData:
        args: list[PayloadData] = []
        for item in action.args:
            if not isinstance(item, Payload):
                raise TypeError(
                    "Only raw payload arguments from schedule describe are supported"
                )
            args.append(PayloadData.from_payload(item))
        return cls(
            workflow=action.workflow,
            workflow_id=action.id,
            task_queue=action.task_queue,
            args=args,
            execution_timeout_seconds=(
                action.execution_timeout.total_seconds()
                if action.execution_timeout is not None
                else None
            ),
            run_timeout_seconds=(
                action.run_timeout.total_seconds()
                if action.run_timeout is not None
                else None
            ),
            task_timeout_seconds=(
                action.task_timeout.total_seconds()
                if action.task_timeout is not None
                else None
            ),
            retry_policy=(
                RetryPolicyData.from_sdk(action.retry_policy)
                if action.retry_policy is not None
                else None
            ),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduleActionData:
        return cls(
            workflow=data["workflow"],
            workflow_id=data["workflow_id"],
            task_queue=data["task_queue"],
            args=[PayloadData.from_dict(item) for item in data.get("args", [])],
            execution_timeout_seconds=data.get("execution_timeout_seconds"),
            run_timeout_seconds=data.get("run_timeout_seconds"),
            task_timeout_seconds=data.get("task_timeout_seconds"),
            retry_policy=(
                RetryPolicyData.from_dict(data["retry_policy"])
                if data.get("retry_policy") is not None
                else None
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow": self.workflow,
            "workflow_id": self.workflow_id,
            "task_queue": self.task_queue,
            "args": [item.to_dict() for item in self.args],
            "execution_timeout_seconds": self.execution_timeout_seconds,
            "run_timeout_seconds": self.run_timeout_seconds,
            "task_timeout_seconds": self.task_timeout_seconds,
            "retry_policy": (
                self.retry_policy.to_dict() if self.retry_policy is not None else None
            ),
        }

    def to_sdk(self) -> ScheduleActionStartWorkflow:
        return ScheduleActionStartWorkflow(
            workflow=self.workflow,
            args=[item.to_payload() for item in self.args],
            id=self.workflow_id,
            task_queue=self.task_queue,
            execution_timeout=_seconds_to_timedelta(self.execution_timeout_seconds),
            run_timeout=_seconds_to_timedelta(self.run_timeout_seconds),
            task_timeout=_seconds_to_timedelta(self.task_timeout_seconds),
            retry_policy=(self.retry_policy.to_sdk() if self.retry_policy else None),
        )


@dataclass(slots=True)
class SchedulePolicyData:
    overlap: str
    catchup_window_seconds: float
    pause_on_failure: bool

    @classmethod
    def from_sdk(cls, policy: SchedulePolicy) -> SchedulePolicyData:
        return cls(
            overlap=policy.overlap.name,
            catchup_window_seconds=policy.catchup_window.total_seconds(),
            pause_on_failure=policy.pause_on_failure,
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SchedulePolicyData:
        return cls(
            overlap=data["overlap"],
            catchup_window_seconds=data["catchup_window_seconds"],
            pause_on_failure=data["pause_on_failure"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "overlap": self.overlap,
            "catchup_window_seconds": self.catchup_window_seconds,
            "pause_on_failure": self.pause_on_failure,
        }

    def to_sdk(self) -> SchedulePolicy:
        return SchedulePolicy(
            overlap=ScheduleOverlapPolicy[self.overlap],
            catchup_window=timedelta(seconds=self.catchup_window_seconds),
            pause_on_failure=self.pause_on_failure,
        )


@dataclass(slots=True)
class ScheduleRecord:
    schedule_id: str
    spec: ScheduleSpecData
    action: ScheduleActionData
    policies: SchedulePolicyData
    paused: bool = False

    @classmethod
    def from_schedule(cls, schedule_id: str, schedule: Schedule) -> ScheduleRecord:
        if not isinstance(schedule.action, ScheduleActionStartWorkflow):
            raise TypeError(
                f"Unsupported schedule action type: {type(schedule.action).__name__}"
            )
        return cls(
            schedule_id=schedule_id,
            spec=ScheduleSpecData.from_sdk(schedule.spec),
            action=ScheduleActionData.from_sdk(schedule.action),
            policies=SchedulePolicyData.from_sdk(schedule.policy),
            paused=schedule.state.paused,
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduleRecord:
        return cls(
            schedule_id=data["schedule_id"],
            spec=ScheduleSpecData.from_dict(data["spec"]),
            action=ScheduleActionData.from_dict(data["action"]),
            policies=SchedulePolicyData.from_dict(data["policies"]),
            paused=data.get("paused", False),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schedule_id": self.schedule_id,
            "spec": self.spec.to_dict(),
            "action": self.action.to_dict(),
            "policies": self.policies.to_dict(),
            "paused": self.paused,
        }

    def to_schedule(self) -> Schedule:
        return Schedule(
            action=self.action.to_sdk(),
            spec=self.spec.to_sdk(),
            policy=self.policies.to_sdk(),
            state=ScheduleState(paused=self.paused),
        )


@dataclass(slots=True)
class BackupMeta:
    namespace: str
    exported_at: str
    tool_version: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BackupMeta:
        return cls(
            namespace=data["namespace"],
            exported_at=data["exported_at"],
            tool_version=data["tool_version"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "namespace": self.namespace,
            "exported_at": self.exported_at,
            "tool_version": self.tool_version,
        }


@dataclass(slots=True)
class BackupDocument:
    meta: BackupMeta
    schedules: list[ScheduleRecord]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BackupDocument:
        return cls(
            meta=BackupMeta.from_dict(data["meta"]),
            schedules=[
                ScheduleRecord.from_dict(item) for item in data.get("schedules", [])
            ],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "meta": self.meta.to_dict(),
            "schedules": [item.to_dict() for item in self.schedules],
        }
