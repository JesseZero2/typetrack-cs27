
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Recovery Utility
# Date: December 8, 2026

import argparse

from app import create_app
from extensions import db

from pipeline.recovery import (
    recover_stale_runs,
    STALE_AFTER_SECONDS
)

from pipeline.cli import ensure_local_database


def main(argv=None):
    """Recover stale runs during offline local maintenance."""

    parser = argparse.ArgumentParser(
        description="Recover interrupted TypeTrack pipelines"
    )

    parser.add_argument(
        "--offline",
        action="store_true",
        help="Confirm all application workers are stopped"
    )

    args = parser.parse_args(argv)

    if not args.offline:
        print(
            "Recovery requires offline maintenance."
        )

        print(
            "Stop the server and all pipeline executions first."
        )

        return 1

    try:
        app = create_app()

        print("TypeTrack CS-27 - Pipeline Recovery")
        print("-----------------------------------")

        print(
            "Stale threshold: "
            f"{STALE_AFTER_SECONDS} seconds"
        )

        with app.app_context():

            try:
                ensure_local_database(app)

                recovered = recover_stale_runs()

                print(
                    f"Recovered pipeline runs: {recovered}"
                )

                print(
                    "Existing typing results preserved."
                )

                print(
                    "Pipeline recovery completed."
                )

            finally:
                db.session.remove()
                db.engine.dispose()

    except Exception as error:
        print(
            "Pipeline recovery failed: "
            f"{type(error).__name__}"
        )

        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
