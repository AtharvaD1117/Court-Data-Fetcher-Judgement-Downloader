# ecourts_api.py
import requests
import time
from typing import Optional, Dict, Any

DEFAULT_BASE = "https://apis.akshit.net/eciapi/17"

class ECourtsAPI:
    def __init__(self, base_url: str = DEFAULT_BASE, api_key: Optional[str] = None, timeout: int = 10):
        """
        base_url: provider base URL (example: https://apis.akshit.net/eciapi/17)
        api_key: optional API key or bearer token the provider might require
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.api_key = api_key

    def _headers(self):
        h = {"Content-Type": "application/json", "User-Agent": "CourtFetcher/1.0"}
        if self.api_key:
            # adjust header name according to provider (Authorization: Bearer ... or X-API-KEY)
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def fetch_by_cnr(self, cnr: str) -> Dict[str, Any]:
        """
        POST to district-court/case endpoint with JSON body {"cnr": "..."}
        Returns parsed JSON (raises requests.HTTPError on bad HTTP status).
        """
        url = f"{self.base_url}/district-court/case"
        payload = {"cnr": cnr}
        resp = self.session.post(url, json=payload, headers=self._headers(), timeout=self.timeout)
        # raise on 4xx/5xx
        resp.raise_for_status()
        return resp.json()

    def fetch_by_case(self, state: str, district: str, case_type: str, case_number: str, year: str) -> Dict[str, Any]:
        """
        Some providers expose case search via other endpoints. This is an example.
        Check provider docs; adapt payload and URL.
        """
        url = f"{self.base_url}/caseSearch"
        payload = {
            "state": state,
            "district": district,
            "case_type": case_type,
            "case_number": case_number,
            "year": year
        }
        resp = self.session.post(url, json=payload, headers=self._headers(), timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def download_file(self, url: str, dest_path: str, chunk_size: int = 1024*8, max_retries: int = 3):
        """
        Downloads a file (PDF) to dest_path using the session. Retries a few times for transient errors.
        """
        attempt = 0
        while attempt < max_retries:
            try:
                r = self.session.get(url, headers={"User-Agent": "CourtFetcher/1.0"}, stream=True, timeout=self.timeout)
                r.raise_for_status()
                with open(dest_path, "wb") as fh:
                    for chunk in r.iter_content(chunk_size):
                        if chunk:
                            fh.write(chunk)
                return True
            except requests.RequestException as e:
                attempt += 1
                if attempt >= max_retries:
                    raise
                time.sleep(1.0 * attempt)
