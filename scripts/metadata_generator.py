#!/usr/bin/env python3
"""
Metadata Generator for Datawrapper

Generates Datawrapper metadata (describe, annotate, visualize, publish) from AI decision
"""

import logging
import re

logger = logging.getLogger(__name__)


def build_full_metadata(chart_id, ai_decision):
    """
    Build complete metadata object for Datawrapper API

    Args:
        chart_id (str): Chart ID
        ai_decision (dict): AI decision dictionary

    Returns:
        dict: Complete metadata object
    """
    import os
    import requests

    headers = {
        "Authorization": f"Bearer {os.environ.get('DW_TOKEN')}",
        "Content-Type": "application/json"
    }

    # Build metadata payload - HANDY only fields that matter
    # Ini tidak menambahkan overwrite field yang sudah ada sehingga tetap aman saat revisi
    describe = {}
    if ai_decision.get('source_name'):
        describe["source-name"] = clean_label(ai_decision.get('source_name'))
    if ai_decision.get('description'):
        describe["intro"] = ai_decision.get('description')
    if ai_decision.get('byline'):
        describe["byline"] = ai_decision.get('byline')

    annotate = {}
    if ai_decision.get('notes'):
        annotate["notes"] = ai_decision.get('notes')

    metadata = {
        "visualize": {},
        "publish": {
            "blocks": {
                "get-the-data": False
            }
        }
    }

    # Hanya tambahkan describe/annotate jika isinya tidak kosong
    if describe:
        metadata["describe"] = describe
    if annotate:
        metadata["annotate"] = annotate

    # Custom colors - gunakan format yang sesuai tiap chart type
    # multiple-columns hanya pakai color-category.map (custom-colors tidak bekerja)
    # Chart lain (multiple-lines) bisa pakai custom-colors
    if ai_decision.get('custom_colors'):
        chart_type = ai_decision.get('chart_type', '')

        # HANYA multiple-columns yang perlu color-category.map
        if chart_type == 'multiple-columns':
            color_category = {
                "map": ai_decision.get('custom_colors'),
                "palette": [],
                "categoryOrder": [],
                "categoryLabels": {},
                "excludeFromKey": []
            }
            metadata["visualize"]["color-category"] = color_category
            logger.info(f"Color-category applied for {chart_type}: {ai_decision.get('custom_colors')}")
        else:
            # Chart lain (multiple-lines) mengenakan custom-colors
            metadata["visualize"]["custom-colors"] = ai_decision.get('custom_colors')
            logger.info(f"Custom colors applied: {ai_decision.get('custom_colors')}")

    # Base color untuk line charts (d3-lines, multiple-lines) - HANYA jika tidak ada custom_colors
    if ai_decision.get('base_color') and not ai_decision.get('custom_colors'):
        chart_type = ai_decision.get('chart_type', '')
        if 'line' in chart_type.lower():
            metadata["visualize"]["base-color"] = ai_decision.get('base_color')
            logger.info(f"Base color applied for line chart: {ai_decision.get('base_color')}")

    # Show/hide color legend
    if ai_decision.get('show_legend') is not None:
        metadata["visualize"]["show-color-key"] = ai_decision.get('show_legend')

    # Tooltip configuration
    if ai_decision.get('tooltip'):
        tooltip_config = ai_decision.get('tooltip')

        raw_title = tooltip_config.get('title', '')
        raw_body = tooltip_config.get('body', '')

        # Regex callback to normalize {{Variable Name}} -> {{variable_name}}
        def fix_vars(match):
            # match.group(1) adalah isi di dalam {{...}}
            # Convert: "Rata-rata Lama Sekolah" -> "rata_rata_lama_sekolah"
            return "{{" + normalize_dw_variable(match.group(1)) + "}}"

        final_title = re.sub(r'\{\{(.+?)\}\}', fix_vars, raw_title)
        final_body = re.sub(r'\{\{(.+?)\}\}', fix_vars, raw_body)

        # Hanya tambahkan tooltip jika isinya valid
        if final_title or final_body:
            metadata["visualize"]["tooltip"] = {
                "enabled": tooltip_config.get('enabled', True),
                "body": final_body,
                "title": final_title
            }

    # Scatter plot configuration (dot size & color)
    if ai_decision.get('scatter_config'):
        scatter_config = ai_decision.get('scatter_config')
        # Warna dasar untuk semua points
        if scatter_config.get('base_color'):
            metadata["visualize"]["base-color"] = scatter_config.get('base_color')
        # Ukuran dot (fixed size)
        if scatter_config.get('fixed_size'):
            metadata["visualize"]["fixed-size"] = scatter_config.get('fixed_size')
        # Ukuran berdasarkan kolom (bubble chart)
        if scatter_config.get('size_column'):
            metadata["visualize"]["size-column"] = normalize_dw_variable(scatter_config.get('size_column'))
        # Ukuran maksimum bubble
        if scatter_config.get('max_size'):
            metadata["visualize"]["max-size"] = scatter_config.get('max_size')
        # Skala ukuran (linear, sqrt, dll)
        if scatter_config.get('size_scale'):
            metadata["visualize"]["size-scale"] = scatter_config.get('size_scale')

    # Mapping Sumbu X dan Y (PENTING untuk Scatter Plot)
    # REVISI: Gunakan 'x-column' dan 'y-column' (bukan x-axis/y-axis).
    # REVISI: Jangan di-normalize! Harus persis nama header di CSV.
    if ai_decision.get('x_axis_column'):
        metadata["visualize"]["x-column"] = ai_decision.get('x_axis_column')

    if ai_decision.get('y_axis_column'):
        metadata["visualize"]["y-column"] = ai_decision.get('y_axis_column')

    # Cek apakah ada metadata yang berubah selain describe/annotate
    # Jika visualize kosong, skip API call
    has_visualize_content = len(metadata.get("visualize", {})) > 0
    has_describe_content = "describe" in metadata
    has_annotate_content = "annotate" in metadata

    if not has_visualize_content and not has_describe_content and not has_annotate_content:
        logger.info("No metadata changes to apply, skipping API call")
        return

    # Hapus visualize daripada payload jikan kosong (untuk reset warning)
    if not has_visualize_content:
        del metadata["visualize"]

    payload = {"metadata": metadata}
    logger.info(f"Applying metadata via API: {payload}")

    try:
        response = requests.patch(
            f"https://api.datawrapper.de/v3/charts/{chart_id}",
            headers=headers,
            json=payload
        )
        logger.info(f"API Response: {response.status_code} - {response.text[:200] if response.text else 'OK'}")
    except Exception as e:
        logger.warning(f"Metadata update failed: {e}")


def clean_label(text):
    """Remove common labels from text"""
    if not text:
        return ""
    clean = re.sub(r'\s*:\s*', '', str(text), flags=re.IGNORECASE)
    return clean.strip()


def normalize_dw_variable(text):
    """Normalize variable name for Datawrapper (lowercase, space/dash -> underscore)"""
    # 1. Lowercase
    s = str(text).lower()
    # 2. Ganti semua non-alphanumeric dengan underscore (kecuali garis bawah)
    s = re.sub(r'[^a-z0-9_]', '_', s)
    # 3. Hapus underscore berlebih (jadi __ jadi _)
    s = re.sub(r'_+', '_', s)
    return s.strip('_')


async def get_ai_decision(sample_data, user_instruction, is_revision=False):
    """
    Get AI decision for chart configuration

    Args:
        sample_data (str): Sample data string
        user_instruction (str): User's caption/instructions
        is_revision (bool): Whether this is a revision request

    Returns:
        dict: AI decision with chart configuration
    """
    # For now, return a simple structure
    # In production, this would call OpenAI API

    system_prompt = (
        "Analisa data & instruksi user menggunakan API Datawrapper v3. Analisis data "
        "dan instruksi user.\n"
    )

    if is_revision:
        system_prompt += "\nUSER REVISION: Haranya isi (keys) yang kamu ubah/diminta. "
        "Konsongkan yang lain."

    # TODO: Integrate with OpenAI API for actual AI decision
    # For now, return a mock decision for testing

    return {
        "chart_type": "d3-bars",
        "title": "Sample Chart",
        "description": "Sample description",
        "source_name": "BPS",
        "byline": "Author",
        "custom_colors": None,
        "base_color": None,
        "show_legend": True,
        "tooltip": None,
        "scatter_config": None,
        "x_axis_column": None,
        "y_axis_column": None,
        "label_column": None,
        "data_columns": [],
        "transpose_data": False
    }
