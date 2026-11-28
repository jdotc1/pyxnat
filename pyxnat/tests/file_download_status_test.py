"""Offline checks that HTTP error bodies cannot replace downloaded files."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests

from pyxnat.core.resources import File


def make_file(status):
    response = requests.Response()
    response.status_code = status
    response.url = 'https://xnat.example.invalid/files/image.dcm'
    response._content = b'synthetic response'
    response._content_consumed = True
    response.close = Mock()
    resource = File.__new__(File)
    resource._uri = '/files/image.dcm'
    resource._absuri = resource._uri
    resource._intf = SimpleNamespace(get=Mock(return_value=response))
    return resource, response


@pytest.mark.parametrize('status', [401, 403, 404, 500])
@pytest.mark.parametrize('existing', [True, False])
def test_file_download_rejects_http_error(tmp_path, status, existing):
    destination = tmp_path / 'image.dcm'
    if existing:
        destination.write_bytes(b'previous download')
    resource, response = make_file(status)

    with pytest.raises(requests.HTTPError):
        resource.get(str(destination))

    if existing:
        assert destination.read_bytes() == b'previous download'
    else:
        assert not destination.exists()
    response.close.assert_called_once_with()


def test_file_download_success(tmp_path):
    destination = tmp_path / 'image.dcm'
    resource, response = make_file(200)
    assert resource.get(str(destination)) == str(destination)
    assert destination.read_bytes() == b'synthetic response'
    resource._intf.get.assert_called_once_with('/files/image.dcm', stream=True)
    response.close.assert_called_once_with()
