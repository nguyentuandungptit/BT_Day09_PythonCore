from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from typing import Optional

# Setup DB (Dùng SQLite thay cho MySQL để tiện test)
SQLALCHEMY_DATABASE_URL = "sqlite:///./library_db_day9.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# SQLAlchemy Model
class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    author = Column(String)
    price = Column(Float)
    quantity = Column(Integer)

Base.metadata.create_all(bind=engine)

# Pydantic Schemas
class BookCreate(BaseModel):
    title: str
    author: str
    price: float
    quantity: int

class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    price: Optional[float] = None
    quantity: Optional[int] = None

class BookResponse(BookCreate):
    id: int
    class Config:
        from_attributes = True

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dịch vụ CRUD
def create_book_service(db: Session, book_in: BookCreate):
    db_book = Book(**book_in.dict())
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book

def update_book_service(db: Session, book_id: int, book_in: BookUpdate):
    db_book = db.query(Book).filter(Book.id == book_id).first()
    if not db_book:
        return None
    update_data = book_in.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_book, key, value)
    db.commit()
    db.refresh(db_book)
    return db_book

def delete_book_service(db: Session, book_id: int) -> bool:
    db_book = db.query(Book).filter(Book.id == book_id).first()
    if db_book:
        db.delete(db_book)
        db.commit()
        return True
    return False

# Endpoints
@app.post("/books", response_model=BookResponse)
def create_book(book: BookCreate, db: Session = Depends(get_db)):
    return create_book_service(db, book)

@app.put("/books/{id}", response_model=BookResponse)
def update_book(id: int, book: BookUpdate, db: Session = Depends(get_db)):
    updated_book = update_book_service(db, id, book)
    if not updated_book:
        raise HTTPException(status_code=404, detail="Sách không tồn tại trong hệ thống")
    return updated_book

@app.delete("/books/{id}")
def delete_book(id: int, db: Session = Depends(get_db)):
    success = delete_book_service(db, id)
    if not success:
        raise HTTPException(status_code=404, detail="Sách không tồn tại trong hệ thống")
    return {"message": f"Đã xóa thành công sách ID {id}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
