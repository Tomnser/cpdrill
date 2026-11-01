from __future__ import annotations

from fastapi import APIRouter, status

from cpdrill.api.deps import ServicesDep
from cpdrill.services.views import ReviewStatusView, ReviewView

router = APIRouter(prefix="/api", tags=["reviews"])


@router.get("/review/status")
def review_status(services: ServicesDep) -> ReviewStatusView:
    """Whether AI review is available (ANTHROPIC_API_KEY set) and with which model."""
    return services.reviews.status()


@router.get("/attempts/{attempt_id}/reviews")
def attempt_reviews(attempt_id: int, services: ServicesDep) -> list[ReviewView]:
    """The attempt's stored reviews, newest first."""
    return services.reviews.for_attempt(attempt_id)


@router.post("/attempts/{attempt_id}/reviews", status_code=status.HTTP_201_CREATED)
def request_review(attempt_id: int, services: ServicesDep) -> ReviewView:
    """Review the latest judged code: Socratic while the attempt is open, full once it ended.
    The same submission is reviewed once per mode; asking again returns the stored review."""
    return services.reviews.request(attempt_id)
