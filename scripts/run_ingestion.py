import argparse
from pathlib import Path

from ingestion.amex_ingestion import load_amex_statement


def main():
    parser = argparse.ArgumentParser(description="Run AmEx statement ingestion and print results.")
    parser.add_argument(
        "--path",
        type=str,
        default="data/input/amex statement oct-nov.xls",
        help="Path to the AmEx Excel statement (.xls/.xlsx)",
    )
    parser.add_argument(
        "--sheet",
        type=str,
        default=None,
        help="Optional sheet name to read (defaults to the first sheet).",
    )
    args = parser.parse_args()

    path = Path(args.path)
    if not path.exists():
        raise SystemExit(f"File not found: {path}")

    sd = load_amex_statement(str(path), sheet_name=args.sheet)

    print("\n=== Statement Name (D3) ===")
    print(sd.statement_name)

    print("\n=== Summary (A7:D11 raw slice) ===")
    if sd.summary is not None and not sd.summary.empty:
        print(sd.summary.to_string(index=True))
    else:
        print("<empty>")

    print("\n=== Transactions (A13:J78 with A13 as header) ===")
    if sd.transactions is not None and not sd.transactions.empty:
        print(f"Rows: {len(sd.transactions)}  Columns: {list(sd.transactions.columns)}")
        print(sd.transactions.head(10).to_string(index=False))
    else:
        print("<empty>")


if __name__ == "__main__":
    main()
