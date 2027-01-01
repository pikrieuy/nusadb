import re

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Project, Record, User
from app.schemas import (
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    RecordCreate,
    RecordOut,
)
from app.security import decode_access_token

router = APIRouter(prefix="/api", tags=["projects"])


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    user_id = decode_access_token(auth.split(" ", 1)[1])
    if not user_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    user = db.get(User, int(user_id))
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "project"


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    base = slugify(payload.name)
    slug, n = base, 1
    while db.scalar(select(Project).where(Project.slug == slug)):
        n += 1
        slug = f"{base}-{n}"
    project = Project(owner_id=user.id, name=payload.name, slug=slug,
                      description=payload.description, is_public=payload.is_public)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(Project).where(Project.owner_id == user.id).order_by(Project.id.desc())
    ).all()


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return project


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, payload: ProjectUpdate,
                   user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: int, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    db.delete(project)
    db.commit()


@router.post("/projects/{project_id}/records", response_model=RecordOut, status_code=201)
def create_record(project_id: int, payload: RecordCreate,
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    record = Record(project_id=project_id, key=payload.key, value=payload.value)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/projects/{project_id}/records", response_model=list[RecordOut])
def list_records(project_id: int, limit: int = 50, offset: int = 0,
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return db.scalars(
        select(Record).where(Record.project_id == project_id)
        .order_by(Record.id.desc()).limit(min(limit, 200)).offset(offset)
    ).all()


@router.get("/projects/{project_id}/records/{record_id}", response_model=RecordOut)
def get_record(project_id: int, record_id: int, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    record = db.get(Record, record_id)
    if not record or record.project_id != project_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found")
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found")
    return record


@router.delete("/projects/{project_id}/records/{record_id}", status_code=204)
def delete_record(project_id: int, record_id: int, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    record = db.get(Record, record_id)
    if not record or record.project_id != project_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found")
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found")
    db.delete(record)
    db.commit()


@router.get("/stats")
def stats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    project_count = db.scalar(select(func.count(Project.id)).where(Project.owner_id == user.id))
    record_count = db.scalar(
        select(func.count(Record.id)).join(Project).where(Project.owner_id == user.id)
    )
    return {"projects": project_count or 0, "records": record_count or 0}
