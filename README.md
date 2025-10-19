# Mini Cloud File Storage API (FastAPI)

Minimal S3-like file storage API built with FastAPI.

Features
- Upload single files (local storage or AWS S3)
- Download files by ID / key
- List files & metadata
- Delete files
- Simple API Key authentication
- Configurable backend: local filesystem (default) or AWS S3 via boto3
- Example client scripts and pytest tests included

Requirements
- Python 3.10+
- Install: `pip install -r requirements.txt`

Run (local storage):
```bash
export STORAGE_BACKEND=local
export API_KEY=your_api_key_here
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Run (AWS S3):
```bash
export STORAGE_BACKEND=s3
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
export AWS_REGION=...
export S3_BUCKET=my-bucket
export API_KEY=your_api_key_here
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Endpoints
- POST /upload  (form file -> returns file_id/key)
- GET /download/{file_id}
- GET /files
- DELETE /files/{file_id}
- POST /multipart/initiate  (for S3 multipart)
- POST /multipart/complete

Notes
- This is a minimal, educational implementation. For production: add proper auth, rate-limiting, monitoring, transactional DB for metadata, background tasks, and robust multipart handling.
