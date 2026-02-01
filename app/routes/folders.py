"""
Folder management routes for CRUD operations.
"""

from typing import Optional, List
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel

from app.database import get_db
from app.auth import get_current_user

router = APIRouter(prefix="/folders", tags=["folders"])


class FolderCreate(BaseModel):
    name: str
    parent_folder_id: Optional[int] = None


class FolderUpdate(BaseModel):
    name: str


class FolderResponse(BaseModel):
    id: int
    name: str
    parent_folder_id: Optional[int]
    created_at: str
    updated_at: str


class FolderContentsResponse(BaseModel):
    id: int
    name: str
    parent_folder_id: Optional[int]
    created_at: str
    updated_at: str
    subfolders: List[dict]
    files: List[dict]


@router.post("", response_model=FolderResponse, status_code=status.HTTP_201_CREATED)
def create_folder(folder: FolderCreate, current_user: dict = Depends(get_current_user)):
    """
    Create a new folder.
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            if folder.parent_folder_id is not None:
                cursor.execute(
                    "SELECT id FROM folders WHERE id = ? AND user_id = ?",
                    (folder.parent_folder_id, current_user["id"])
                )
                if cursor.fetchone() is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Parent folder not found"
                    )
            
            cursor.execute(
                """INSERT INTO folders (name, user_id, parent_folder_id) 
                   VALUES (?, ?, ?)""",
                (folder.name, current_user["id"], folder.parent_folder_id)
            )
            folder_id = cursor.lastrowid
            
            cursor.execute(
                "SELECT id, name, parent_folder_id, created_at, updated_at FROM folders WHERE id = ?",
                (folder_id,)
            )
            row = cursor.fetchone()
            
            return {
                "id": row["id"],
                "name": row["name"],
                "parent_folder_id": row["parent_folder_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.get("/{folder_id}", response_model=FolderContentsResponse)
def get_folder(folder_id: int, current_user: dict = Depends(get_current_user)):
    """
    Get folder metadata and list its contents (files and subfolders).
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                """SELECT id, name, parent_folder_id, created_at, updated_at 
                   FROM folders WHERE id = ? AND user_id = ?""",
                (folder_id, current_user["id"])
            )
            folder_row = cursor.fetchone()
            
            if folder_row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found"
                )
            
            cursor.execute(
                """SELECT id, name, parent_folder_id, created_at, updated_at 
                   FROM folders WHERE parent_folder_id = ? AND user_id = ?""",
                (folder_id, current_user["id"])
            )
            subfolders = [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "parent_folder_id": row["parent_folder_id"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"]
                }
                for row in cursor.fetchall()
            ]
            
            cursor.execute(
                """SELECT id, name, size, mime_type, parent_folder_id, created_at, updated_at 
                   FROM files WHERE parent_folder_id = ? AND user_id = ?""",
                (folder_id, current_user["id"])
            )
            files = [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "size": row["size"],
                    "mime_type": row["mime_type"],
                    "parent_folder_id": row["parent_folder_id"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"]
                }
                for row in cursor.fetchall()
            ]
            
            return {
                "id": folder_row["id"],
                "name": folder_row["name"],
                "parent_folder_id": folder_row["parent_folder_id"],
                "created_at": folder_row["created_at"],
                "updated_at": folder_row["updated_at"],
                "subfolders": subfolders,
                "files": files
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.patch("/{folder_id}", response_model=FolderResponse)
def rename_folder(folder_id: int, folder: FolderUpdate, current_user: dict = Depends(get_current_user)):
    """
    Rename a folder.
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT id FROM folders WHERE id = ? AND user_id = ?",
                (folder_id, current_user["id"])
            )
            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found"
                )
            
            cursor.execute(
                """UPDATE folders SET name = ?, updated_at = CURRENT_TIMESTAMP 
                   WHERE id = ? AND user_id = ?""",
                (folder.name, folder_id, current_user["id"])
            )
            
            cursor.execute(
                "SELECT id, name, parent_folder_id, created_at, updated_at FROM folders WHERE id = ?",
                (folder_id,)
            )
            row = cursor.fetchone()
            
            return {
                "id": row["id"],
                "name": row["name"],
                "parent_folder_id": row["parent_folder_id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_folder(folder_id: int, current_user: dict = Depends(get_current_user)):
    """
    Delete a folder and all its contents (recursive delete).
    """
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT id FROM folders WHERE id = ? AND user_id = ?",
                (folder_id, current_user["id"])
            )
            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found"
                )
            
            def delete_folder_recursive(fid: int):
                cursor.execute(
                    "SELECT id FROM folders WHERE parent_folder_id = ? AND user_id = ?",
                    (fid, current_user["id"])
                )
                child_folders = cursor.fetchall()
                for child in child_folders:
                    delete_folder_recursive(child["id"])
                
                cursor.execute(
                    "DELETE FROM files WHERE parent_folder_id = ? AND user_id = ?",
                    (fid, current_user["id"])
                )
                
                cursor.execute(
                    "DELETE FROM folders WHERE id = ? AND user_id = ?",
                    (fid, current_user["id"])
                )
            
            delete_folder_recursive(folder_id)
            
            return None
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
