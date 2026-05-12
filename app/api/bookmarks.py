from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.bookmark import Bookmark
from app.models.user import User
from app.services.ai_service import classify_bookmark
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/bookmarks", tags=["bookmarks"])


class BookmarkCreate(BaseModel):
    url: str
    title: str
    description: str = ""


class BookmarkResponse(BaseModel):
    id: int
    url: str
    title: str
    description: str
    summary: str
    tags: list[str]

    model_config = {"from_attributes": True}


class BookmarkListResponse(BaseModel):
    items: list[BookmarkResponse]
    total: int


@router.post("", response_model=BookmarkResponse, status_code=201)
def create_bookmark(
    req: BookmarkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """添加书签，AI 自动打标签并生成摘要。"""
    # 去重
    existing = db.query(Bookmark).filter(
        Bookmark.url == req.url, Bookmark.owner_id == current_user.id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="你已经收藏过这个链接")

    # AI 分类
    result = classify_bookmark(req.url, req.title, req.description)

    bookmark = Bookmark(
        url=req.url,
        title=req.title,
        description=req.description,
        summary=result["summary"],
        tags=result["tags"],
        owner_id=current_user.id,
    )
    db.add(bookmark)
    db.commit()
    db.refresh(bookmark)
    return bookmark


@router.get("", response_model=BookmarkListResponse)
def list_bookmarks(
    keyword: str = Query("", description="搜索标签或标题"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """列出当前用户的所有书签，可按标签或标题搜索。"""
    query = db.query(Bookmark).filter(Bookmark.owner_id == current_user.id)

    if keyword:
        query = query.filter(
            Bookmark._tags.contains(keyword) | Bookmark.title.contains(keyword)
        )

    items = query.order_by(Bookmark.created_at.desc()).all()
    return BookmarkListResponse(items=items, total=len(items))


@router.get("/{bookmark_id}", response_model=BookmarkResponse)
def get_bookmark(
    bookmark_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bookmark = db.query(Bookmark).filter(
        Bookmark.id == bookmark_id, Bookmark.owner_id == current_user.id
    ).first()
    if not bookmark:
        raise HTTPException(status_code=404, detail="书签不存在")
    return bookmark


@router.delete("/{bookmark_id}", status_code=204)
def delete_bookmark(
    bookmark_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bookmark = db.query(Bookmark).filter(
        Bookmark.id == bookmark_id, Bookmark.owner_id == current_user.id
    ).first()
    if not bookmark:
        raise HTTPException(status_code=404, detail="书签不存在")
    db.delete(bookmark)
    db.commit()
