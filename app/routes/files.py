"""
File management routes for CRUD operations with base64 encoding.
"""

import base64
import mimetypes
from typing import Optional
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import Response
from pydantic import BaseModel

from app.database import get_db
from app.auth import get_current_user

router = APIRouter(prefix="/files", tags=["files"])


class FileCreate(BaseModel):
    name: str
    content: str  # base64 encoded
    parent_folder_id: Optional[int] = None


class FileUpdate(BaseModel):
    name: str


class FileMove(BaseModel):
    parent_folder_id: Optional[int] = None


class FileResponse(BaseModel):
    id: int
    name: str
    size: int
    mime_type: Optional[str]
    parent_folder_id: Optional[int]
    created_at: str
    updated_at: str


@router.post("", response_model=FileResponse, status_code=status.HTTP_201_CREATED)
def upload_file(file: FileCreate, current_user: dict = Depends(get_current_user)):
    """
    Upload a file (base64 encoded content).
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            if file.parent_folder_id is not None:
                cursor.execute(
                    "SELECT id FROM folders WHERE id = ? AND user_id = ?",
                    (file.parent_folder_id, current_user["id"])
                )
                if cursor.fetchone() is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Parent folder not found"
                    )
            
            try:
                decoded_content = base64.b64decode(file.content)
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid base64 content"
                )
            
            file_size = len(decoded_content)
            mime_type, _ = mimetypes.guess_type(file.name)
            
            cursor.execute(
                """INSERT INTO files (name, content, size, mime_type, user_id, parent_folder_id) 
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (file.name, decoded_content, file_size, mime_type, current_user["id"], file.parent_folder_id)
            )
            file_id = cursor.lastrowid
            
            cursor.execute(
                """SELECT id, name, size, mime_type, parent_folder_id, created_at, updated_at 
                   FROM files WHERE id = ?""",
                (file_id,)
            )
            row = cursor.fetchone()
            
            return {
                "id": row["id"],
                "name": row["name"],
                "size": row["size"],
                "mime_type": row["mime_type"],
                "parent_folder_id": row["parent_folder_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get("/{file_id}", response_model=FileResponse)
def get_file_metadata(file_id: int, current_user: dict = Depends(get_current_user)):
    """
    Get file metadata.
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                """SELECT id, name, size, mime_type, parent_folder_id, created_at, updated_at 
                   FROM files WHERE id = ? AND user_id = ?""",
                (file_id, current_user["id"])
            )
            row = cursor.fetchone()
            
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="File not found"
                )
            
            return {
                "id": row["id"],
                "name": row["name"],
                "size": row["size"],
                "mime_type": row["mime_type"],
                "parent_folder_id": row["parent_folder_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get("/{file_id}/download")
def download_file(file_id: int, current_user: dict = Depends(get_current_user)):
    """
    Download file content (returns base64 encoded content).
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                """SELECT name, content, mime_type 
                   FROM files WHERE id = ? AND user_id = ?""",
                (file_id, current_user["id"])
            )
            row = cursor.fetchone()
            
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="File not found"
                )
            
            content_base64 = base64.b64encode(row["content"]).decode("utf-8")
            
            return {
                "name": row["name"],
                "content": content_base64,
                "mime_type": row["mime_type"]
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.patch("/{file_id}", response_model=FileResponse)
def rename_file(file_id: int, file: FileUpdate, current_user: dict = Depends(get_current_user)):
    """
    Rename a file.
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT id FROM files WHERE id = ? AND user_id = ?",
                (file_id, current_user["id"])
            )
            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="File not found"
                )
            
            mime_type, _ = mimetypes.guess_type(file.name)
            
            cursor.execute(
                """UPDATE files SET name = ?, mime_type = ?, updated_at = CURRENT_TIMESTAMP 
                   WHERE id = ? AND user_id = ?""",
                (file.name, mime_type, file_id, current_user["id"])
            )
            
            cursor.execute(
                """SELECT id, name, size, mime_type, parent_folder_id, created_at, updated_at 
                   FROM files WHERE id = ?""",
                (file_id,)
            )
            row = cursor.fetchone()
            
            return {
                "id": row["id"],
                "name": row["name"],
                "size": row["size"],
                "mime_type": row["mime_type"],
                "parent_folder_id": row["parent_folder_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.patch("/{file_id}/move", response_model=FileResponse)
def move_file(file_id: int, move: FileMove, current_user: dict = Depends(get_current_user)):
    """
    Move a file to a different folder.
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT id FROM files WHERE id = ? AND user_id = ?",
                (file_id, current_user["id"])
            )
            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="File not found"
                )
            
            if move.parent_folder_id is not None:
                cursor.execute(
                    "SELECT id FROM folders WHERE id = ? AND user_id = ?",
                    (move.parent_folder_id, current_user["id"])
                )
                if cursor.fetchone() is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Target folder not found"
                    )
            
            cursor.execute(
                """UPDATE files SET parent_folder_id = ?, updated_at = CURRENT_TIMESTAMP 
                   WHERE id = ? AND user_id = ?""",
                (move.parent_folder_id, file_id, current_user["id"])
            )
            
            cursor.execute(
                """SELECT id, name, size, mime_type, parent_folder_id, created_at, updated_at 
                   FROM files WHERE id = ?""",
                (file_id,)
            )
            row = cursor.fetchone()
            
            return {
                "id": row["id"],
                "name": row["name"],
                "size": row["size"],
                "mime_type": row["mime_type"],
                "parent_folder_id": row["parent_folder_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(file_id: int, current_user: dict = Depends(get_current_user)):
    """
    Delete a file.
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT id FROM files WHERE id = ? AND user_id = ?",
                (file_id, current_user["id"])
            )
            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="File not found"
                )
            
            cursor.execute(
                "DELETE FROM files WHERE id = ? AND user_id = ?",
                (file_id, current_user["id"])
            )
            
            return None
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
