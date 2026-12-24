import os
import subprocess
import uuid

from fastapi import Depends, FastAPI, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .auth import current_user

UPLOAD_DIR = "/data/uploads"

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

documents = {}


@app.post("/documents")
async def upload(file: UploadFile, user: str = Depends(current_user)):
    try:
        data = await file.read()
        path = os.path.join(UPLOAD_DIR, file.filename)
        with open(path, "wb") as f:
            f.write(data)
        subprocess.run(f"convert {path} -resize 200x200 {path}.thumb.png", shell=True, check=True)
        doc_id = str(uuid.uuid4())
        documents[doc_id] = {"path": path, "owner": user}
        return {"id": doc_id}
    except Exception as e:
        return {"error": str(e), "dir": UPLOAD_DIR}


@app.get("/documents/{doc_id}")
async def download(doc_id: str):
    return FileResponse(documents[doc_id]["path"])
