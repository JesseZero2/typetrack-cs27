
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Historical Seed Command
# Date: December 8, 2026

import argparse

from app import create_app
from extensions import db

from pipeline.cli import ensure_local_database

from services.historical_seed import (
    HistoricalSeedError,
    inspect_history,
    seed_history,
    verify_history
)


def print_results(results):

    for name, value in results.items():
        label = name.replace("_", " ").title()
        print(f"{label}: {value}")


def main(argv=None):
    """Run the historical seeder or read-only verification."""

    parser = argparse.ArgumentParser(
        description="TypeTrack historical demo data"
    )

    actions = parser.add_mutually_exclusive_group()

    actions.add_argument(
        "--apply",
        action="store_true",
        help="Create missing historical attempts"
    )

    actions.add_argument(
        "--verify",
        action="store_true",
        help="Verify all historical database records"
    )

    parser.add_argument(
        "--offline",
        action="store_true",
        help="Confirm application workers are stopped"
    )

    args = parser.parse_args(argv)

    if args.apply and not args.offline:

        print(
            "Historical seeding requires offline maintenance."
        )

        print(
            "Stop all application workers and seed processes."
        )

        return 1

    app = create_app()

    print("TypeTrack CS-27 - Member 2")
    print("Developer: John Nicole Adolfo")
    print("Historical Sample Data")
    print("=" * 45)

    with app.app_context():

        try:
            ensure_local_database(app)

            if args.apply:

                print("\n=== HISTORICAL SEED EXECUTION ===")

                results = seed_history()

                print_results(results)

                print("\n=== DATABASE VERIFICATION ===")

                verification = verify_history()

                print_results(verification)

                print("\nHistorical seeding PASSED.")

            elif args.verify:

                print("\n=== DATABASE VERIFICATION ===")

                results = verify_history()

                print_results(results)

                print("\nHistorical verification PASSED.")

            else:

                print("\n=== READ-ONLY PREFLIGHT ===")

                items, existing, pending = inspect_history()

                print("Planned fixtures:", len(items))
                print("Verified existing:", len(existing))
                print("Pending fixtures:", len(pending))
                print("Database records modified: 0")
                print("Historical preflight PASSED.")

        except HistoricalSeedError as error:

            db.session.rollback()

            print(f"Historical seed stopped: {error}")

            return 1

        except Exception as error:

            db.session.rollback()

            print(
                "Historical seed failed: "
                f"{type(error).__name__}"
            )

            return 1

        finally:
            db.session.remove()
            db.engine.dispose()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
