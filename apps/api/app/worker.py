import logging
from time import sleep

from apps.api.app.core.config import get_settings
from apps.api.app.github.webhook import process_github_job
from apps.api.app.schemas.reviews import ReviewStatus
from apps.api.app.services.review_runner import run_review
from database.review_jobs import claim_job, update_job


def work_once() -> bool:
    job = claim_job()
    if job is None:
        return False
    review_id, attempt, source_code, file_path = job

    def progress(status: ReviewStatus) -> None:
        update_job(review_id, attempt, status=status)

    result = run_review(source_code, file_path, progress)
    update_job(review_id, attempt, status=result["status"], result=result)
    return True


def main() -> None:
    if not get_settings().PERSISTENCE_ENABLED:
        raise SystemExit("Enable PERSISTENCE_ENABLED to use the review worker.")
    logging.basicConfig(level=logging.INFO)
    while True:
        try:
            reviewed = work_once()
            github_reviewed = process_github_job() if get_settings().GITHUB_APP_ID else False
            if not reviewed and not github_reviewed:
                sleep(1)
        except Exception as error:
            logging.error("Review worker storage error (%s)", type(error).__name__)
            sleep(5)


if __name__ == "__main__":
    main()
