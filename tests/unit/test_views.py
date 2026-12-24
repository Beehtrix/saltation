"""Delegated view writes map REST failures to saltation errors."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest
import requests
from pyiceberg.catalog.rest import RestCatalog

from saltation.errors import DispatchError
from saltation.iceberg.views import rename_view


def _rest_catalog(status_code: int, body: str) -> RestCatalog:
    catalog = object.__new__(RestCatalog)
    catalog.properties = {"uri": "http://catalog.invalid"}
    catalog.uri = "http://catalog.invalid"
    response = requests.Response()
    response.status_code = status_code
    response.url = "http://catalog.invalid/v1/views/rename"
    response._content = body.encode()
    session = MagicMock()
    session.post.return_value = response
    catalog._session = session
    return catalog


def test_rename_view_conflict_raises_dispatch_error() -> None:
    body = '{"error": {"message": "View already exists", "type": "AlreadyExistsException"}}'
    catalog = _rest_catalog(409, body)

    with pytest.raises(DispatchError, match=r"view rename ns\.v -> ns\.w failed: HTTP 409") as exc:
        rename_view(catalog, ("ns", "v"), ("ns", "w"))

    assert "View already exists" in str(exc.value)
    catalog._session.post.assert_called_once()
    url = catalog._session.post.call_args.args[0]
    assert url.endswith("/v1/views/rename")
    payload = json.loads(catalog._session.post.call_args.kwargs["data"])
    assert payload == {
        "source": {"namespace": ["ns"], "name": "v"},
        "destination": {"namespace": ["ns"], "name": "w"},
    }


def test_rename_view_success_sends_no_error() -> None:
    catalog = _rest_catalog(200, "{}")

    rename_view(catalog, ("ns", "v"), ("ns", "w"))

    catalog._session.post.assert_called_once()
