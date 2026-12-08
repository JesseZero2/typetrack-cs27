
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Attempt Expiration Utility
# Date: December 8, 2026

from app import create_app
from extensions import db
from services.attempt_lifecycle import (
    expire_abandoned_attempts
)


def main():
    """Expire abandoned typing attempts."""

    app = create_app()

    print("TypeTrack CS-27 - Attempt Maintenance")
    print("-------------------------------------")

    with app.app_context():

        try:
            count = expire_abandoned_attempts()

        except Exception as error:
            print(
                "Expiration failed: "
                f"{type(error).__name__}"
            )

            return 1

        else:
            print(f"Expired attempts: {count}")
            print("Attempt maintenance completed.")

            return 0

        finally:
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
