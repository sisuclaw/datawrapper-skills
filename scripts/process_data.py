#!/usr/bin/env python3
"""
Data Processing Utilities for Datawrapper

Handles CSV/Excel file processing, data preparation, and transformation
"""

import pandas as pd
import io
import logging
import re
import os
import sys

logger = logging.getLogger(__name__)


def detect_delimiter(content_preview):
    """
    Auto-detect CSV delimiter

    Args:
        content_preview (str): First 1000 chars of file

    Returns:
        str: Detected delimiter (;, \t, or ,)
    """
    if content_preview.count(';') > content_preview.count(','):
        return ';'
    if content_preview.count('\t') > content_preview.count(','):
        return '\t'
    return ','


def load_csv_from_bytes(file_bytes):
    """
    Load CSV from bytes

    Args:
        file_bytes (bytes): CSV file content

    Returns:
        pandas.DataFrame: Loaded dataframe
    """
    content_preview = file_bytes[:1000].decode('utf-8', errors='ignore')
    delimiter = detect_delimiter(content_preview)
    logger.info(f"Detected delimiter: '{delimiter}'")

    df = pd.read_csv(io.BytesIO(file_bytes), delimiter=delimiter)
    return df


def load_excel_from_bytes(file_bytes):
    """
    Load Excel from bytes

    Args:
        file_bytes (bytes): Excel file content

    Returns:
        pandas.DataFrame: Loaded dataframe (first sheet)
    """
    df = pd.read_excel(io.BytesIO(file_bytes))

    if len(df.sheet_names) > 1:
        logger.warning(f"Excel has {len(df.sheet_names)} sheets, using first sheet")

    return df


def load_dataframe(file_path, file_bytes=None):
    """
    Load dataframe from file path or bytes

    Args:
        file_path (str): File path
        file_bytes (bytes, optional): File content in bytes

    Returns:
        pandas.DataFrame: Loaded dataframe
    """
    if file_bytes:
        return _load_from_bytes(file_path, file_bytes)
    else:
        return _load_from_file(file_path)


def _load_from_bytes(file_path, file_bytes):
    """Load from bytes (for Telegram file uploads)"""
    filename = os.path.basename(file_path).lower()

    if filename.endswith('.xlsx') or filename.endswith('.xls'):
        return load_excel_from_bytes(file_bytes)
    else:
        return load_csv_from_bytes(file_bytes)


def _load_from_file(file_path):
    """Load from file path (local files)"""
    filename = os.path.basename(file_path).lower()

    if filename.endswith('.xlsx') or filename.endswith('.xls'):
        return pd.read_excel(file_path)
    elif filename.endswith('.csv') or filename.endswith('.txt'):
        with open(file_path, 'r', encoding='utf-8') as f:
            preview = f.read(1000)
        delimiter = detect_delimiter(preview)
        return pd.read_csv(file_path, delimiter=delimiter)
    else:
        raise ValueError(f"Unsupported file format: {filename}")


def transpose_data(df, label_col=None):
    """
    Transpose dataframe (swap rows/columns)

    Args:
        df (pandas.DataFrame): Input dataframe
        label_col (str, optional): Column to use as index before transpose

    Returns:
        pandas.DataFrame: Transposed dataframe
    """
    if label_col and label_col in df.columns:
        df_transposed = df.set_index(label_col).T.reset_index()
    else:
        # Use first column as index
        df_transposed = df.set_index(df.columns[0]).T.reset_index()

    df_transposed.index.name = 'Bulan'
    df_transposed = df_transposed.reset_index(drop=False)

    logger.info("Data transposed successfully")
    return df_transposed


def reorder_columns_for_scatter(df, x_col, y_col, label_col=None):
    """
    Reorder columns for scatter plot: [Label, X, Y]

    Args:
        df (pandas.DataFrame): Input dataframe
        x_col (str): X-axis column name
        y_col (str): Y-axis column name
        label_col (str, optional): Label column name

    Returns:
        pandas.DataFrame: Dataframe with reordered columns
    """
    all_cols = list(df.columns)
    new_order = []

    # 1. Add label column if specified and exists
    if label_col and label_col in all_cols and label_col not in [x_col, y_col]:
        new_order.append(label_col)

    # 2. Add X column
    if x_col in all_cols:
        new_order.append(x_col)

    # 3. Add Y column
    if y_col in all_cols:
        new_order.append(y_col)

    # 4. Add remaining columns
    for col in all_cols:
        if col not in new_order:
            new_order.append(col)

    df_reordered = df[new_order]
    logger.info(f"Reordered columns: {new_order}")

    return df_reordered


def filter_columns(df, columns_to_keep):
    """
    Filter dataframe to keep only specified columns

    Args:
        df (pandas.DataFrame): Input dataframe
        columns_to_keep (list): Column names to keep

    Returns:
        pandas.DataFrame: Filtered dataframe
    """
    valid_cols = [col for col in columns_to_keep if col in df.columns]

    if len(valid_cols) < len(columns_to_keep):
        missing = set(columns_to_keep) - set(valid_cols)
        logger.warning(f"Some columns not found: {missing}")

    return df[valid_cols]


def get_column_info(df):
    """
    Get information about dataframe columns

    Args:
        df (pandas.DataFrame): Input dataframe

    Returns:
        dict: Column information
    """
    return {
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "shape": df.shape,
        "sample": df.head(3).to_dict('records')
    }


def clean_column_names(df):
    """
    Normalize column names (lowercase, spaces to underscores)

    Args:
        df (pandas.DataFrame): Input dataframe

    Returns:
        pandas.DataFrame: Dataframe with cleaned column names
    """
    df = df.copy()
    df.columns = df.columns.str.lower()
    df.columns = df.columns.str.replace(' ', '_', regex=False)
    return df


def clean_label_text(text):
    """
    Clean label text for charts

    Args:
        text (str): Input text

    Returns:
        str: Cleaned text
    """
    if not text:
        return ""

    # Remove common labels
    cleaned = re.sub(r'\s*:\s*', '', str(text), flags=re.IGNORECASE)

    return cleaned.strip()


def normalize_dw_variable(text):
    """
    Normalize variable name for Datawrapper (lowercase, space/dash -> underscore)

    Args:
        text (str): Input text

    Returns:
        str: Normalized variable name
    """
    s = str(text).lower()
    s = re.sub(r'[^a-z0-9_]', '_', s)
    s = re.sub(r'_+', '_', s)
    return s.strip('_')


def create_sample_for_ai(df, caption_text=""):
    """
    Create sample data string for AI analysis

    Args:
        df (pandas.DataFrame): Input dataframe
        caption_text (str): User caption/instructions

    Returns:
        str: Sample string for AI
    """
    sample = f"KOLOM: {list(df.columns)}\n\nDATA SAMPLE:\n{df.head(5).to_string()}\n"
    return sample
