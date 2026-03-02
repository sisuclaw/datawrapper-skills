#!/usr/bin/env python3
"""
Datawrapper API Client

Provides Python interface for Datawrapper API v3
"""

import requests
import time
import logging

logger = logging.getLogger(__name__)


class DatawrapperAPI:
    """Datawrapper API client for creating and managing charts"""

    def __init__(self, api_token):
        """
        Initialize Datawrapper API client

        Args:
            api_token (str): Datawrapper API access token
        """
        self.token = api_token
        self.base_url = "https://api.datawrapper.de/v3"
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }

    def create_chart(self, title, chart_type="d3-bars"):
        """
        Create new chart

        Args:
            title (str): Chart title
            chart_type (str): Datawrapper chart type code

        Returns:
            str: Chart ID
        """
        response = requests.post(
            f"{self.base_url}/charts",
            headers=self.headers,
            json={"title": title, "type": chart_type}
        )

        if response.status_code not in [200, 201]:
            raise Exception(f"Failed to create chart: {response.status_code} - {response.text}")

        chart_id = response.json()["id"]
        logger.info(f"Created chart: {chart_id}")
        return chart_id

    def upload_data(self, chart_id, df):
        """
        Upload CSV data to chart

        Args:
            chart_id (str): Chart ID
            df (pandas.DataFrame): DataFrame to upload

        Returns:
            requests.Response: Upload response
        """
        data_headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "text/csv"
        }

        response = requests.put(
            f"{self.base_url}/charts/{chart_id}/data",
            headers=data_headers,
            data=df.to_csv(index=False)
        )

        if response.status_code != 200:
            raise Exception(f"Failed to upload data: {response.status_code} - {response.text}")

        logger.info(f"Data uploaded to chart {chart_id}")
        return response

    def update_metadata(self, chart_id, metadata):
        """
        Update chart metadata

        Args:
            chart_id (str): Chart ID
            metadata (dict): Metadata object (describe, annotate, visualize, publish)

        Returns:
            requests.Response: Update response
        """
        payload = {"metadata": metadata}

        response = requests.patch(
            f"{self.base_url}/charts/{chart_id}",
            headers=self.headers,
            json=payload
        )

        if response.status_code != 200:
            raise Exception(f"Failed to update metadata: {response.status_code} - {response.text}")

        logger.info(f"Metadata updated for chart {chart_id}")
        return response

    def publish_chart(self, chart_id, retries=3):
        """
        Publish chart with retry logic

        Args:
            chart_id (str): Chart ID
            retries (int): Number of retry attempts

        Returns:
            bool: True if published successfully
        """
        for attempt in range(1, retries + 1):
            try:
                response = requests.post(
                    f"{self.base_url}/charts/{chart_id}/publish",
                    headers=self.headers
                )

                if response.status_code == 200:
                    logger.info(f"Chart {chart_id} published successfully")
                    return True
                else:
                    logger.warning(f"Publish attempt {attempt} failed: {response.status_code}")

            except Exception as e:
                logger.warning(f"Publish attempt {attempt} error: {e}")

            if attempt < retries:
                time.sleep(2)

        raise Exception(f"Failed to publish chart after {retries} attempts")

    def get_chart_info(self, chart_id):
        """
        Get chart information

        Args:
            chart_id (str): Chart ID

        Returns:
            dict: Chart information
        """
        response = requests.get(
            f"{self.base_url}/charts/{chart_id}",
            headers=self.headers
        )

        if response.status_code != 200:
            raise Exception(f"Failed to get chart info: {response.status_code}")

        return response.json()

    @staticmethod
    def get_chart_urls(chart_id):
        """
        Generate chart URLs

        Args:
            chart_id (str): Chart ID

        Returns:
            dict: URLs (public, embed, edit, png)
        """
        return {
            "public": f"https://www.datawrapper.de/_/{chart_id}/",
            "embed": f"https://datawrapper.dwcdn.net/{chart_id}/1/",
            "edit": f"https://app.datawrapper.de/chart/{chart_id}/publish",
            "png": f"https://datawrapper.dwcdn.net/{chart_id}/full.png"
        }

    def download_png(self, chart_id, output_path):
        """
        Download PNG preview of chart

        Args:
            chart_id (str): Chart ID
            output_path (str): Path to save PNG

        Returns:
            bool: True if downloaded successfully
        """
        urls = self.get_chart_urls(chart_id)
        png_url = urls["png"]

        try:
            response = requests.get(png_url, timeout=15)

            if response.status_code == 200 and len(response.content) > 1000:
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                logger.info(f"PNG downloaded to {output_path}")
                return True
            else:
                logger.warning(f"PNG download failed: status={response.status_code}, size={len(response.content)}")
                return False

        except Exception as e:
            logger.error(f"PNG download error: {e}")
            return False


def get_api_token():
    """Get Datawrapper API token from environment"""
    import os
    return os.environ.get("DW_TOKEN")
