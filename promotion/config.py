from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Config:
    dry_run: bool = True
    approval_required: bool = True
    max_emails_per_day: int = 20
    warmup_emails_per_day: int = 5
    max_discussion_replies_per_run: int = 3
    max_follows_per_day: int = 10
    max_group_joins_per_day: int = 2
    max_group_joins_per_week_first_2w: int = 5
    bounce_pause_threshold: float = 0.20
    bounce_min_sample_7d: int = 20
    base_url: str = "https://receptionist.serviceapp.mobi"
    landing_base: str = "https://www.serviceapp.mobi/landing/"

    @classmethod
    def from_env(cls):
        # Live mode is intentionally not honoured in this draft: even if
        # DRY_RUN=false is set, require explicit code change + Pawel launch.
        return cls(dry_run=True, approval_required=True)

    def assert_not_live(self, action: str):
        raise RuntimeError(
            f"PROD NOT LAUNCHED: '{action}' is draft/dry-run only. "
            "Publishing, sending, deploying and enabling schedules require "
            "Pawel's explicit prod launch (see docs/PROD_LAUNCH_CHECKLIST.md)."
        )
