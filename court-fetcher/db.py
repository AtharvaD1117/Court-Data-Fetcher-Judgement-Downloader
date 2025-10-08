from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
import datetime
import json

Base = declarative_base()
engine = create_engine('sqlite:///data/db.sqlite', echo=False, future=True)
SessionLocal = sessionmaker(bind=engine)

class QueryRecord(Base):
    __tablename__ = 'queries'
    id = Column(Integer, primary_key=True)
    state = Column(String(100))
    district = Column(String(100))
    case_type = Column(String(100))
    case_number = Column(String(100))
    year = Column(String(10))
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    raw_html = Column(Text)           # raw page for debugging
    parsed_json = Column(Text)        # JSON string of parsed fields
    documents = relationship("Document", back_populates="query")

class Document(Base):
    __tablename__ = 'documents'
    id = Column(Integer, primary_key=True)
    query_id = Column(Integer, ForeignKey('queries.id'))
    file_path = Column(String(500))
    source_url = Column(String(1000))
    downloaded_at = Column(DateTime, default=datetime.datetime.utcnow)
    query = relationship("QueryRecord", back_populates="documents")

def init_db():
    Base.metadata.create_all(engine)

def save_query(state, district, case_type, case_number, year, raw_html, parsed):
    session = SessionLocal()
    q = QueryRecord(state=state, district=district, case_type=case_type, case_number=case_number, year=year,
                    raw_html=raw_html, parsed_json=json.dumps(parsed, default=str))
    session.add(q)
    session.commit()
    session.refresh(q)
    session.close()
    return q.id

def save_document(query_id, file_path, source_url):
    session = SessionLocal()
    d = Document(query_id=query_id, file_path=file_path, source_url=source_url)
    session.add(d)
    session.commit()
    session.close()