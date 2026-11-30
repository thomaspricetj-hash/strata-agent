"""Minimal HTTP API client generated from spec: create a fast api server and generate api client."""
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict


class Client:
    """Full REST client supporting the common HTTP verbs with JSON handling."""

    def __init__(self, base_url: str, api_key: str = ""):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _url(self, path: str, params: Dict[str, Any] = None) -> str:
        url = f"{self.base_url}/{path.lstrip('/')}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        return url

    def _request(self, method: str, path: str, json_body: Dict[str, Any] = None, data: Dict[str, Any] = None, params: Dict[str, Any] = None, timeout: float = 30.0) -> Any:
        body = None
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
        elif data is not None:
            body = json.dumps(data).encode("utf-8")
        url = self._url(path, params)
        req = urllib.request.Request(url, data=body, headers=self._headers(), method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
        except (urllib.error.HTTPError, urllib.error.URLError, OSError) as e:
            status = getattr(e, "code", None) or getattr(e, "status", None)
            reason = getattr(e, "reason", None) or str(e)
            raise RuntimeError(f"API request failed: {method} {url} -> {status or 'error'} {reason}") from e
        if not raw:
            return None
        return json.loads(raw)

    def get(self, path: str, params: Dict[str, Any] = None) -> Any:
        return self._request("GET", path, params=params)

    def post(self, path: str, json_body: Dict[str, Any] = None, data: Dict[str, Any] = None) -> Any:
        return self._request("POST", path, json_body=json_body, data=data)

    def put(self, path: str, json_body: Dict[str, Any] = None) -> Any:
        return self._request("PUT", path, json_body=json_body)

    def delete(self, path: str) -> Any:
        return self._request("DELETE", path)

    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        """Generic request passthrough supporting arbitrary methods/options."""
        return self._request(method.upper(), path, **kwargs)
