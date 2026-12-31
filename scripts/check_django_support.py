"""Offline release-lifecycle check for CI; dates come from djangoproject.com/download."""

from datetime import UTC, date, datetime

import django

# A conservative review date, before the final month of extended support.
REVIEW_BY = {(5, 2): date(2028, 3, 1)}


def main():
    series = django.VERSION[:2]
    deadline = REVIEW_BY.get(series)
    if deadline is None or datetime.now(UTC).date() >= deadline:
        raise SystemExit(
            f"Review support for Django {django.get_version()} at "
            "https://www.djangoproject.com/download/#supported-versions; "
            "update the pin and support window."
        )


if __name__ == "__main__":
    main()
