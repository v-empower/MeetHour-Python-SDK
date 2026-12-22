"""Fails if any endpoint in spec/endpoints.json has no SDK method."""

import inspect
import re

from pymeethour import ENDPOINTS, MeetHourClient
from pymeethour import models


def snake(name):
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", name).lower()


def test_catalogue_has_111_endpoints(spec):
    assert len(spec["endpoints"]) == 111
    assert len({e["name"] for e in spec["endpoints"]}) == 111


def test_every_endpoint_has_a_module_method_and_a_flat_method(spec):
    client = MeetHourClient()
    missing = []
    for ep in spec["endpoints"]:
        py = snake(ep["name"])
        module = getattr(client, ep["module"], None)
        if module is None or not callable(getattr(module, py, None)):
            missing.append("{}.{}".format(ep["module"], py))
        if not callable(getattr(client, py, None)):
            missing.append(py)
    assert not missing, "No SDK method for: " + ", ".join(missing)


def test_every_endpoint_has_a_request_dataclass(spec):
    missing = [e["name"] for e in spec["endpoints"]
               if not hasattr(models, e["name"][0].upper() + e["name"][1:] + "Request")]
    assert not missing


def test_runtime_catalogue_matches_spec(spec):
    runtime = {e.name: e for e in ENDPOINTS}
    assert set(runtime) == {e["name"] for e in spec["endpoints"]}
    for ep in spec["endpoints"]:
        r = runtime[ep["name"]]
        assert (r.module, r.http, r.path, r.versioned, r.auth) == (
            ep["module"], ep["http"], ep["path"], ep["versioned"], ep["auth"]), ep["name"]
        assert list(r.required) == ep["required"], ep["name"]
        assert list(r.optional) == ep["optional"], ep["name"]


def test_module_methods_call_their_own_endpoint(spec):
    for ep in spec["endpoints"]:
        source = inspect.getsource(getattr(MeetHourClient, snake(ep["name"])))
        assert '"{}"'.format(ep["name"]) in source
