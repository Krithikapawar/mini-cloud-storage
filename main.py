from fastapi import FastAPI, File, UploadFile, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from typing import List, Optional
import uuid, os
from storage import StorageBackend, LocalStorage, S3Storage
from auth import require_api_key
from pydantic import BaseModel

app = FastAPI(title='Mini Cloud File Storage API')

# CORS
origins = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "*",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Mini Cloud File Storage API is running"}

# Storage backend selector
def get_storage_backend(name: str) -> StorageBackend:
    if name.lower() == 's3':
        return S3Storage()
    return LocalStorage()

STORAGE_BACKEND = os.getenv('STORAGE_BACKEND', 'local')
storage: StorageBackend = get_storage_backend(STORAGE_BACKEND)

# File metadata model
class FileMeta(BaseModel):
    file_id: str
    filename: str
    content_type: Optional[str]
    size: int

# Upload endpoint
@app.post("/upload")
async def upload_file(file: UploadFile = File(...), user: str = Depends(require_api_key)):
    file_id = str(uuid.uuid4())
    content = await file.read()
    meta = await storage.save(user, file_id, content, file.filename, file.content_type)
    return meta

# List files
@app.get("/files")
async def list_files(user: str = Depends(require_api_key)):
    return await storage.list(user)

# Download file
@app.get("/download/{file_id}")
async def download_file(file_id: str, user: str = Depends(require_api_key)):
    streamer, meta = await storage.get(user, file_id)
    if streamer is None:
        raise HTTPException(status_code=404, detail="File not found")
    return StreamingResponse(
        streamer(),
        media_type=meta.get('content_type') or 'application/octet-stream',
        headers={"Content-Disposition": f"attachment; filename={meta.get('filename')}"}
    )

# Delete file
@app.delete("/files/{file_id}")
async def delete_file(file_id: str, user: str = Depends(require_api_key)):
    success = await storage.delete(user, file_id)
    if not success:
        raise HTTPException(status_code=404, detail="File not found")
    return {"detail": "File deleted successfully"}

# Multipart endpoints
class MultipartInitiateResp(BaseModel):
    upload_id: str
    file_id: str

@app.post('/multipart/initiate', response_model=MultipartInitiateResp)
async def multipart_initiate(
    filename: str,
    content_type: Optional[str] = None,
    user: str = Depends(require_api_key)
):
    upload_id, file_id = await storage.initiate_multipart(user=user, filename=filename, content_type=content_type)
    return MultipartInitiateResp(upload_id=upload_id, file_id=file_id)

@app.post('/multipart/complete')
async def multipart_complete(
    file_id: str,
    upload_id: str,
    parts: List[int],
    user: str = Depends(require_api_key)
):
    ok = await storage.complete_multipart(user=user, file_id=file_id, upload_id=upload_id, parts=parts)
    if not ok:
        raise HTTPException(status_code=400, detail='Multipart complete failed')
    return JSONResponse({'file_id': file_id, 'upload_id': upload_id})
