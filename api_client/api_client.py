import requests
from typing import List
from requests.exceptions import RequestException, Timeout
import logging

logger = logging.getLogger(__name__)

class APIClient:
    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get_pharmacies(self) -> List[dict]:
        url = f"{self.base_url}"
        try:
            resp = requests.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            if not isinstance(data, list):
                raise ValueError("API returned not a list")
            logger.info("Fetched %d pharmacies from API", len(data))
            return data
        except Timeout:
            logger.error("API request timed out")
            return []
        except RequestException as e:
            logger.error("API request failed: %s", e)
            return []
