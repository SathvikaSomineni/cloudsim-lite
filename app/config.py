"""Configuration read from environment variables (12-factor style)."""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    repository: str = "memory"            # "memory" or "dynamodb"
    dynamodb_table: str = "cloudsim-jobs"
    dynamodb_endpoint: Optional[str] = None  # set for DynamoDB Local
    aws_region: str = "us-east-1"
    max_workers: int = 4
    sync_execution: bool = False          # run jobs inline (used by tests)

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            repository=os.getenv("REPOSITORY", "memory").lower(),
            dynamodb_table=os.getenv("DYNAMODB_TABLE", "cloudsim-jobs"),
            dynamodb_endpoint=os.getenv("DYNAMODB_ENDPOINT") or None,
            aws_region=os.getenv("AWS_REGION", "us-east-1"),
            max_workers=int(os.getenv("MAX_WORKERS", "4")),
            sync_execution=os.getenv("SYNC_EXECUTION", "false").lower() == "true",
        )
