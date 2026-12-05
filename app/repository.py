"""Storage layer. The service depends on the JobRepository interface only."""
from __future__ import annotations

import json
import threading
from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from .models import Job


class JobRepository(ABC):
    @abstractmethod
    def save(self, job: Job) -> None: ...

    @abstractmethod
    def get(self, job_id: str) -> Optional[Job]: ...

    @abstractmethod
    def list(self, limit: int = 50) -> List[Job]: ...


class InMemoryJobRepository(JobRepository):
    """Thread-safe in-process storage. Good for local development and tests."""

    def __init__(self) -> None:
        self._jobs: Dict[str, str] = {}
        self._lock = threading.Lock()

    def save(self, job: Job) -> None:
        with self._lock:
            self._jobs[job.id] = json.dumps(job.to_dict())

    def get(self, job_id: str) -> Optional[Job]:
        with self._lock:
            raw = self._jobs.get(job_id)
        return Job.from_dict(json.loads(raw)) if raw else None

    def list(self, limit: int = 50) -> List[Job]:
        with self._lock:
            jobs = [Job.from_dict(json.loads(r)) for r in self._jobs.values()]
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        return jobs[:limit]


class DynamoDBJobRepository(JobRepository):
    """Amazon DynamoDB storage (also works against DynamoDB Local).

    Each job is stored as a JSON string in the `payload` attribute, which avoids
    DynamoDB's float/Decimal restrictions for the simulation timeline.
    """

    def __init__(self, table_name: str, region: str = "us-east-1",
                 endpoint_url: Optional[str] = None, create_table: bool = True) -> None:
        import boto3  # imported lazily so the in-memory mode needs no AWS SDK

        resource = boto3.resource("dynamodb", region_name=region, endpoint_url=endpoint_url)
        self._client_error = __import__("botocore.exceptions", fromlist=["ClientError"]).ClientError
        self._table = resource.Table(table_name)
        if create_table:
            self._ensure_table(resource, table_name)

    def _ensure_table(self, resource, table_name: str) -> None:
        try:
            self._table.load()
        except self._client_error as exc:
            if exc.response["Error"]["Code"] != "ResourceNotFoundException":
                raise
            self._table = resource.create_table(
                TableName=table_name,
                KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
                BillingMode="PAY_PER_REQUEST",
            )
            self._table.wait_until_exists()

    def save(self, job: Job) -> None:
        self._table.put_item(
            Item={"id": job.id, "created_at": job.created_at,
                  "payload": json.dumps(job.to_dict())}
        )

    def get(self, job_id: str) -> Optional[Job]:
        item = self._table.get_item(Key={"id": job_id}).get("Item")
        return Job.from_dict(json.loads(item["payload"])) if item else None

    def list(self, limit: int = 50) -> List[Job]:
        items = self._table.scan().get("Items", [])
        jobs = [Job.from_dict(json.loads(i["payload"])) for i in items]
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        return jobs[:limit]
