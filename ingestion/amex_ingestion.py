from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple
import pandas as pd


@dataclass
class StatementData:
    statement_name: Optional[str]
    summary: pd.DataFrame
    transactions: pd.DataFrame


def _read_sheet(path: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
    """
    Load entire first sheet (or provided sheet) as a DataFrame with no header, so
    we can slice by Excel-style coordinates. Supports .xls via xlrd and .xlsx via openpyxl.
    """
    # header=None -> all rows treated as data; dtype=str to preserve raw text
    # Note: When sheet_name is None, pandas returns a dict of DataFrames.
    # We want a single DataFrame (the first sheet). Use 0 to pick the first sheet.
    effective_sheet = 0 if sheet_name is None else sheet_name
    return pd.read_excel(path, sheet_name=effective_sheet, header=None, dtype=str)


def _get_cell(df: pd.DataFrame, row_1based: int, col_letter: str) -> Optional[str]:
    col_index = ord(col_letter.upper()) - ord('A')  # A->0, B->1, ...
    row_index = row_1based - 1
    try:
        val = df.iat[row_index, col_index]
    except Exception:
        return None
    if pd.isna(val):
        return None
    return str(val)


def _get_range(df: pd.DataFrame, tl_cell: str, br_cell: str) -> pd.DataFrame:
    """
    Slice a rectangular range like A7:D11. Returns a new DataFrame (no header inference).
    """
    def parse_cell(cell: str) -> Tuple[int, int]:
        # e.g., 'D11' -> (row_index_zero_based, col_index_zero_based)
        cell = cell.strip().upper()
        # Split into letters and numbers
        letters = ''.join([c for c in cell if c.isalpha()])
        numbers = ''.join([c for c in cell if c.isdigit()])
        col = 0
        for ch in letters:
            col = col * 26 + (ord(ch) - ord('A') + 1)
        row = int(numbers)
        return row - 1, col - 1

    r1, c1 = parse_cell(tl_cell)
    r2, c2 = parse_cell(br_cell)
    # Python slice end-exclusive -> add +1
    return df.iloc[r1 : r2 + 1, c1 : c2 + 1].copy()


def load_amex_statement(path: str, sheet_name: Optional[str] = None) -> StatementData:
    """
    Load an AmEx statement from Excel and extract:
    - D3 as statement_name
    - Summary as key-value using A7:A11 (keys) and D7:D11 (values)
    - A13:J78 as transactions (first row in this block treated as header)

    Returns StatementData with raw (string) values preserved; caller can apply
    type conversions (dates, amounts) as needed.
    """
    sheet = _read_sheet(path, sheet_name=sheet_name)

    # Statement name in D3
    statement_name = _get_cell(sheet, 3, 'D')

    # Summary: keys from A7:A11, values from D7:D11
    keys_df = _get_range(sheet, 'A7', 'A11')
    vals_df = _get_range(sheet, 'D7', 'D11')
    keys = keys_df.iloc[:, 0].astype(str).tolist() if not keys_df.empty else []
    vals = vals_df.iloc[:, 0].astype(str).tolist() if not vals_df.empty else []
    # Align lengths in case of ragged data
    n = min(len(keys), len(vals))
    summary = pd.DataFrame({
        'key': keys[:n],
        'value': vals[:n],
    })

    # Transactions A13:J78, first row as headers
    raw_block = _get_range(sheet, 'A13', 'J78')
    if raw_block.empty:
        # Create empty structure with no rows, but predictable columns
        transactions = pd.DataFrame(columns=[])
    else:
        header = raw_block.iloc[0].astype(str).tolist()
        data = raw_block.iloc[1:].reset_index(drop=True)
        data.columns = header
        transactions = data

    return StatementData(statement_name=statement_name, summary=summary, transactions=transactions)
