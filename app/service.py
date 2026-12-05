"""Application service: creates jobs and runs simulations in the background."""
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional

from .models import Job, JobStatus, SimulationParams
from .repository import JobRepository
from .simulator import CloudSimulator

log = logging.getLogger(__name__)


class JobService:
    def __init__(self, repository: JobRepository, max_workers: int = 4,
                 sync_execution: bool = False) -> None:
        self._repo = repository
        self._sync = sync_execution
        self._executor = None if sync_execution else ThreadPoolExecutor(max_workers=max_workers)

    def submit(self, params: SimulationParams) -> Job:
        job = Job(params=params.to_dict())
        self._repo.save(job)
        if self._sync:
            self._run(job.id)
        else:
            self._executor.submit(self._run, job.id)
        return self._repo.get(job.id) or job

    def get(self, job_id: str) -> Optional[Job]:
        return self._repo.get(job_id)

    def list(self, limit: int = 50) -> List[Job]:
        return self._repo.list(limit)

    def _run(self, job_id: str) -> None:
        job = self._repo.get(job_id)
        if job is None:
            return
        try:
            job.status = JobStatus.RUNNING
            job.touch()
            self._repo.save(job)
            params = SimulationParams.from_dict(job.params)
            job.result = CloudSimulator(params).run()
            job.status = JobStatus.COMPLETED
        except Exception as exc:  # noqa: BLE001 - record any failure on the job
            log.exception("job %s failed", job_id)
            job.status = JobStatus.FAILED
            job.error = str(exc)
        finally:
            job.touch()
            self._repo.save(job)
