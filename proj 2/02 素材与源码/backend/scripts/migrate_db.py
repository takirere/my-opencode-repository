import subprocess
import sys


def main() -> None:
    result = subprocess.run(["alembic", "upgrade", "head"], check=False)
    if result.returncode != 0:
        raise SystemExit(result.returncode)
    print("Migration applied: head")


if __name__ == "__main__":
    main()
