---
name: datawrapper
description: Create and manage data visualizations using Datawrapper API. Use when user sends CSV/Excel files via Telegram and wants to generate charts (line, bar, column, pie, scatter, area, etc.) with custom styling. Automatically analyzes data, configures visualization, and publishes chart links.
---

# Datawrapper

## Overview

This skill enables automatic creation of professional data visualizations using Datawrapper API. When a user uploads a CSV or Excel file with instructions, the system analyzes the data, selects appropriate chart type, applies custom styling, and returns a published chart link.

## Workflow

### 1. Receive Data and Instructions

User uploads file via Telegram with caption containing instructions:

```
Jenis Grafik: Lines
Judul: Andil Inflasi Menurut Kelompok Pengeluaran di DIY
Deskripsi: Grafik ini menunjukkan kontribusi sejumlah kelompok pengeluaran terhadap inflasi...
Warna: Merah
Sumber: BPS DIY
Byline: Kompas/Haris Firdaus
Tampilkan Preview: Ya
TRANSPOSE DATA
```

**Supported file formats:** CSV, Excel (.xlsx, .xls)

**Key instruction parameters:**
- `Jenis Grafik` - Chart type (Lines, Bar, Column, Scatter, Pie, etc.)
- `Judul` - Chart title
- `Deskripsi` - Chart description
- `Warna` - Color name or hex code
- `Sumber` - Source attribution
- `Byline` - Credit/author
- `Tampilkan Preview` - Yes/No for PNG preview
- `TRANSPOSE DATA` - Transpose data (swap rows/columns)

### 2. Process Data

1. Parse CSV/Excel file
2. Detect delimiter (comma, semicolon, tab)
3. Handle Excel multi-sheet (use first sheet)
4. Prepare dataframe for Datawrapper API

### 3. Generate AI Decision

Use AI to parse instructions and determine:
- Chart type (Datawrapper type code)
- Data columns to use
- Column ordering (for scatter/line charts)
- Custom colors
- Metadata (title, description, source, byline, notes)
- Tooltip configuration
- Scatter plot settings (x-axis, y-axis columns)

### 4. Create Chart via Datawrapper API

```python
import requests

# Create chart
headers = {"Authorization": f"Bearer {DW_TOKEN}"}
chart_data = {"title": title, "type": chart_type}
response = requests.post(
    "https://api.datawrapper.de/v3/charts",
    headers=headers,
    json=chart_data
)
chart_id = response.json()["id"]

# Upload CSV data
data_headers = {
    "Authorization": f"Bearer {DW_TOKEN}",
    "Content-Type": "text/csv"
}
requests.put(
    f"https://api.datawrapper.de/v3/charts/{chart_id}/data",
    headers=data_headers,
    data=df.to_csv(index=False)
)

# Apply metadata
metadata = {...}
requests.patch(
    f"https://api.datawrapper.de/v3/charts/{chart_id}",
    headers=headers,
    json={"metadata": metadata}
)

# Publish
requests.post(
    f"https://api.datawrapper.de/v3/charts/{chart_id}/publish",
    headers=headers
)
```

### 5. Return Results

Send user:
- Chart URL: `https://www.datawrapper.de/_/{chart_id}/`
- Embed URL: `https://datawrapper.dwcdn.net/{chart_id}/1/`
- Edit URL: `https://app.datawrapper.de/chart/{chart_id}/publish`
- PNG preview (if requested): Download and send as photo

## Supported Chart Types

| Type | Datawrapper Code |
|------|-----------------|
| Bar (horizontal) | d3-bars, d3-bars-stacked, d3-bars-split, bullet-bars |
| Column (vertical) | column-chart, stacked-column-chart, grouped-column-chart, multiple-columns |
| Line | d3-lines, multiple-lines |
| Area | d3-area |
| Pie/Donut | d3-pie, d3-donuts |
| Scatter | d3-scatter-plot, d3-dot-plot |

## Datawrapper API Integration

### Required Scopes

For this skill to work, the Datawrapper API token needs these scopes:
- `chart:read` - Read chart information
- `chart:write` - Create and modify charts
- `folder:read` - Access folder for organization

### API Endpoints Used

- `POST /v3/charts` - Create new chart
- `PUT /v3/charts/{id}/data` - Upload CSV data
- `PATCH /v3/charts/{id}` - Update metadata
- `POST /v3/charts/{id}/publish` - Publish chart
- `GET https://datawrapper.dwcdn.net/{id}/full.png` - Download PNG preview

## Color Options

Common color names supported:
- Merah: #ef4444
- Hijau: #22c55e
- Biru: #3b82f6
- Kuning: #eab308
- Ungu: #a855f7
- Oranye: #f97316

Custom hex codes also supported.

## Scripts

### scripts/datawrapper_api.py

Python module for Datawrapper API interactions:

```python
import requests
import pandas as pd

class DatawrapperAPI:
    def __init__(self, api_token):
        self.token = api_token
        self.headers = {"Authorization": f"Bearer {api_token}"}

    def create_chart(self, title, chart_type):
        """Create new chart"""
        response = requests.post(
            "https://api.datawrapper.de/v3/charts",
            headers=self.headers,
            json={"title": title, "type": chart_type}
        )
        return response.json()["id"]

    def upload_data(self, chart_id, df):
        """Upload CSV data to chart"""
        data_headers = self.headers.copy()
        data_headers["Content-Type"] = "text/csv"
        response = requests.put(
            f"https://api.datawrapper.de/v3/charts/{chart_id}/data",
            headers=data_headers,
            data=df.to_csv(index=False)
        )
        return response

    def update_metadata(self, chart_id, metadata):
        """Update chart metadata"""
        response = requests.patch(
            f"https://api.datawrapper.de/v3/charts/{chart_id}",
            headers=self.headers,
            json={"metadata": metadata}
        )
        return response

    def publish_chart(self, chart_id):
        """Publish chart"""
        response = requests.post(
            f"https://api.datawrapper.de/v3/charts/{chart_id}/publish",
            headers=self.headers
        )
        return response
```

### scripts/process_data.py

Utility functions for data processing:

```python
import pandas as pd

def detect_delimiter(content_preview):
    """Auto-detect CSV delimiter"""
    if content_preview.count(';') > content_preview.count(','):
        return ';'
    if content_preview.count('\t') > content_preview.count(','):
        return '\t'
    return ','

def prepare_dataframe(file_path, is_excel=False):
    """Load and prepare dataframe"""
    if is_excel:
        df = pd.read_excel(file_path)
    else:
        # Detect delimiter
        with open(file_path, 'r', encoding='utf-8') as f:
            preview = f.read(1000)
        delimiter = detect_delimiter(preview)
        df = pd.read_csv(file_path, delimiter=delimiter)

    return df

def transpose_data(df):
    """Transpose dataframe"""
    return df.set_index(df.columns[0]).T.reset_index()
```

## Environment Variables Required

- `DW_TOKEN` - Datawrapper API token (from app.datawrapper.de/account/api-tokens)
- Optional: `OPENAI_API_KEY` - For AI-powered instruction parsing

## Usage Example

When user sends CSV file with caption:

```
Jenis Grafik: Scatter Plot
Judul: Hubungan Kemiskinan dan Pendidikan
Sumbu X: Rata-rata Lama Sekolah
Sumbu Y: Persentase Kemiskinan
Warna: Biru
Sumber: BPS
Byline: Kompas Data
```

The skill will:
1. Parse CSV file
2. Reorder columns: [Label Column, X-axis, Y-axis]
3. Create scatter plot chart
4. Upload data
5. Apply styling
6. Publish chart
7. Return links to user

## Error Handling

Common issues:
- **Invalid CSV format** - Check delimiter and encoding
- **Wrong chart type** - Verify Datawrapper type code
- **API authentication** - Ensure token has correct scopes
- **Publish failure** - Retry up to 3 times with 2s delay

## Integration with Telegram

When user uploads file via Telegram:
1. Save file to `/tmp/`
2. Read file content
3. Parse instructions from caption
4. Execute workflow
5. Send response with chart links and optional PNG preview
