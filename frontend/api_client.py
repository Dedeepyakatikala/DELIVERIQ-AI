import os

import requests
import streamlit as st


class ApiClient:
    def __init__(self, base_url: str | None = None):
        secret_url = None
        try:
            secret_url = st.secrets.get('API_BASE_URL')
        except Exception:
            secret_url = None
        configured_url = (base_url or secret_url or os.getenv('API_BASE_URL', 'http://127.0.0.1:8000')).strip()
        if configured_url and not configured_url.startswith(('http://', 'https://')):
            configured_url = f'https://{configured_url}'
        self.base_url = configured_url.rstrip('/')
        self._stale_tunnel = any(host in self.base_url.lower() for host in ('localhost.run', '.lhr.life'))

    def get(self, path: str, timeout: int = 10):
        return self._request('GET', path, timeout=timeout)

    def post(self, path: str, payload: dict):
        return self._request('POST', path, payload=payload, timeout=15)

    def _request(self, method: str, path: str, payload: dict | None = None, timeout: int = 10):
        request = requests.get if method == 'GET' else requests.post
        try:
            response = request(f'{self.base_url}{path}', json=payload, timeout=timeout) if method == 'POST' else request(f'{self.base_url}{path}', timeout=timeout)
        except requests.RequestException as exc:
            if self._stale_tunnel:
                return self._try_local_fallback(method, path, payload, timeout, str(exc))
            raise RuntimeError(f'Cannot reach the DeliverIQ API at {self.base_url}. Check API_BASE_URL and confirm FastAPI is running. ({exc})') from exc

        if self._stale_tunnel and response.status_code in (502, 503, 504):
            return self._try_local_fallback(method, path, payload, timeout, f'HTTP {response.status_code}')
        if not response.ok:
            raise RuntimeError(self._error_message(response))
        try:
            return response.json()
        except ValueError as exc:
            raise RuntimeError(f'The API at {self.base_url} returned a non-JSON response. Check that API_BASE_URL points to FastAPI.') from exc

    def _try_local_fallback(self, method: str, path: str, payload: dict | None, timeout: int, reason: str):
        local_url = f'http://127.0.0.1:8000{path}'
        request = requests.get if method == 'GET' else requests.post
        try:
            response = request(local_url, json=payload, timeout=timeout) if method == 'POST' else request(local_url, timeout=timeout)
            self.base_url = 'http://127.0.0.1:8000'
            self._stale_tunnel = False
            if not response.ok:
                raise RuntimeError(self._error_message(response))
            return response.json()
        except (requests.RequestException, ValueError):
            pass
        raise RuntimeError(
            'The configured localhost.run API tunnel is unavailable and no local FastAPI server responded. '
            'Start FastAPI at http://127.0.0.1:8000, or update API_BASE_URL to an active, publicly reachable API URL. '
            f'Tunnel response: {reason}.'
        )

    @staticmethod
    def _error_message(response: requests.Response) -> str:
        try:
            payload = response.json()
            detail = payload.get('detail', payload)
            return f'API request failed (HTTP {response.status_code}): {detail}'
        except ValueError:
            body = response.text.lower()
            if 'no tunnel here' in body:
                return 'The configured localhost.run API tunnel has expired. Start FastAPI locally or set API_BASE_URL to an active API URL.'
            excerpt = response.text[:240].replace('\n', ' ').strip()
            return f'API request failed (HTTP {response.status_code}): {excerpt or "non-JSON response"}'
