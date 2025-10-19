import pytest, os, sys, asyncio
from fastapi.testclient import TestClient
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__),'..')))
from main import app
API_KEY = os.getenv('API_KEY','default_dev_key')
client = TestClient(app)

def test_upload_download_delete(tmp_path, monkeypatch):
    # ensure using local storage dir inside tmp_path
    monkeypatch.setenv('LOCAL_STORAGE_DIR', str(tmp_path/'data'))
    monkeypatch.setenv('STORAGE_BACKEND','local')
    headers = {'x-api-key': API_KEY}
    fname = tmp_path / 'foo.txt'
    fname.write_text('hello world')
    with open(fname,'rb') as f:
        resp = client.post('/upload', files={'file': ('foo.txt', f)}, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    file_id = data['file_id']
    # download
    dl = client.get(f'/download/{file_id}', headers=headers)
    assert dl.status_code == 200
    assert dl.content == b'hello world'
    # list
    lst = client.get('/files', headers=headers)
    assert lst.status_code == 200
    assert any(x['file_id']==file_id for x in lst.json())
    # delete
    d = client.delete(f'/files/{file_id}', headers=headers)
    assert d.status_code == 200
