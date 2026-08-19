from threading import Lock


_jobs: dict[str, dict] = {}
_jobs_lock = Lock()


def create_analysis_job(
    job_id: str,
) -> None:
    with _jobs_lock:
        _jobs[job_id] = {
            "job_id": job_id,
            "status": "processing",
            "progress": 0,
            "message": "분석을 준비하고 있습니다.",
        }


def update_analysis_job(
    job_id: str,
    progress: int,
    message: str,
) -> None:
    safe_progress = max(
        0,
        min(99, int(progress)),
    )

    with _jobs_lock:
        job = _jobs.get(job_id)

        if job is None:
            return

        job["progress"] = max(
            job["progress"],
            safe_progress,
        )
        job["message"] = message


def complete_analysis_job(
    job_id: str,
) -> None:
    with _jobs_lock:
        job = _jobs.get(job_id)

        if job is None:
            return

        job["status"] = "completed"
        job["progress"] = 100
        job["message"] = "아바타 생성이 완료되었습니다."


def fail_analysis_job(
    job_id: str,
    message: str,
) -> None:
    with _jobs_lock:
        job = _jobs.get(job_id)

        if job is None:
            return

        job["status"] = "failed"
        job["message"] = message


def get_analysis_job(
    job_id: str,
) -> dict | None:
    with _jobs_lock:
        job = _jobs.get(job_id)

        if job is None:
            return None

        return job.copy()
