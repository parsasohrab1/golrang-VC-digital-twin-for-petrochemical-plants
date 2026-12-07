"""Rebuild the campaign database from the command line."""

from app.campaign import build_and_save


def main() -> None:
    report = build_and_save(rebuild=True)
    print("trl5_accepted", report["accepted"])
    for check in report["checks"]:
        flag = "PASS" if check["passed"] else "FAIL"
        print(f"{flag} {check['key']}={check['value']:.4f} bound={check['bound']}")


if __name__ == "__main__":
    main()
