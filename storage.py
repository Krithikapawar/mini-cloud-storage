import os, aiofiles, asyncio, uuid, boto3, botocore
from typing import Tuple, Optional, List, Dict, Any
from abc import ABC, abstractmethod

STORAGE_DIR = os.getenv('LOCAL_STORAGE_DIR', './cloud_storage')
os.makedirs(STORAGE_DIR, exist_ok=True)
USE_S3 = os.getenv('USE_S3', 'false').lower() == 'true'

# ---------------- STORAGE BACKENDS ----------------
class StorageBackend:
    async def save(self, user: str, file_id: str, content: bytes, filename: str, content_type: str) -> Dict[str, Any]:
        raise NotImplementedError

    async def get(self, user: str, file_id: str) -> Tuple[Optional[bytes], Optional[Dict]]:
        raise NotImplementedError

    async def list(self, user: str) -> List[Dict]:
        raise NotImplementedError

    async def delete(self, user: str, file_id: str) -> bool:
        raise NotImplementedError

# -------- LOCAL STORAGE --------
class LocalStorage(StorageBackend):
    def __init__(self):
        self.dir = STORAGE_DIR

    async def save(self, user, file_id, content, filename, content_type):
        user_dir = os.path.join(self.dir, user)
        os.makedirs(user_dir, exist_ok=True)
        path = os.path.join(user_dir, file_id)
        async with aiofiles.open(path, 'wb') as f:
            await f.write(content)
        meta = {'file_id': file_id, 'filename': filename, 'content_type': content_type, 'size': len(content)}
        meta_path = path + '.meta'
        async with aiofiles.open(meta_path, 'w') as mf:
            await mf.write(str(meta))
        return meta

    async def get(self, user, file_id):
        path = os.path.join(self.dir, user, file_id)
        if not os.path.exists(path):
            return None, None

        async def streamer():
            async with aiofiles.open(path, 'rb') as f:
                chunk = await f.read(8192)
                while chunk:
                    yield chunk
                    chunk = await f.read(8192)

        meta_path = path + '.meta'
        meta = {}
        if os.path.exists(meta_path):
            async with aiofiles.open(meta_path, 'r') as mf:
                content = await mf.read()
                try:
                    meta = eval(content)
                except:
                    meta = {}
        return streamer(), meta

    async def list(self, user):
        res = []
        user_dir = os.path.join(self.dir, user)
        os.makedirs(user_dir, exist_ok=True)
        for fname in os.listdir(user_dir):
            if fname.endswith('.meta'):
                continue
            path = os.path.join(user_dir, fname)
            meta_path = path + '.meta'
            meta = {}
            if os.path.exists(meta_path):
                async with aiofiles.open(meta_path, 'r') as mf:
                    try:
                        content = await mf.read()
                        meta = eval(content)
                    except:
                        meta = {}
            else:
                stat = os.stat(path)
                meta = {'file_id': fname, 'filename': fname, 'content_type': None, 'size': stat.st_size}
            res.append(meta)
        return res

    async def delete(self, user, file_id):
        path = os.path.join(self.dir, user, file_id)
        if os.path.exists(path):
            os.remove(path)
        meta_path = path + '.meta'
        if os.path.exists(meta_path):
            os.remove(meta_path)
        return True

# -------- S3 STORAGE (optional) --------
class S3Storage(StorageBackend):
    def __init__(self):
        self.client = boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION')
        )
        self.bucket = os.getenv('S3_BUCKET')

    async def save(self, user, file_id, content, filename, content_type):
        loop = asyncio.get_event_loop()
        key = f"{user}/{file_id}"
        def _put():
            extra = {'ContentType': content_type} if content_type else {}
            self.client.put_object(Bucket=self.bucket, Key=key, Body=content, **extra)
        await loop.run_in_executor(None, _put)
        meta = {'file_id': file_id, 'filename': filename, 'content_type': content_type, 'size': len(content)}
        return meta

    async def get(self, user, file_id):
        loop = asyncio.get_event_loop()
        key = f"{user}/{file_id}"
        def _get():
            try:
                resp = self.client.get_object(Bucket=self.bucket, Key=key)
                return resp
            except botocore.exceptions.ClientError:
                return None
        resp = await loop.run_in_executor(None, _get)
        if resp is None:
            return None, None
        def streamer():
            for chunk in resp['Body'].iter_chunks(8192):
                yield chunk
        meta = {'filename': file_id, 'content_type': resp.get('ContentType'), 'size': resp.get('ContentLength')}
        return streamer(), meta

    async def list(self, user):
        loop = asyncio.get_event_loop()
        prefix = f"{user}/"
        def _list():
            objs = self.client.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
            items = []
            for o in objs.get('Contents', []):
                key = o['Key']
                items.append({'file_id': key.split('/',1)[1], 'filename': key.split('/',1)[1], 'content_type': None, 'size': o['Size']})
            return items
        return await loop.run_in_executor(None, _list)

    async def delete(self, user, file_id):
        loop = asyncio.get_event_loop()
        key = f"{user}/{file_id}"
        def _del():
            try:
                self.client.delete_object(Bucket=self.bucket, Key=key)
                return True
            except:
                return False
        return await loop.run_in_executor(None, _del)

# ---------------- STORAGE SELECTOR ----------------
storage: StorageBackend = S3Storage() if USE_S3 else LocalStorage()
