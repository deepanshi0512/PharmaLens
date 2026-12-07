from datetime import datetime,timezone
from sqlalchemy import(
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    Index
)
from sqlalchemy.orm import relationship
from app.database.connection import Base
def utc_now():
    return datetime.now(timezone.utc)
#1. Sources table
class Source(Base):
    __tablename__="sources"
    id=Column(Integer,primary_key=True,index=True)
    name=Column(String(100),nullable=False,unique=True)
    publisher=Column(String(100),nullable=False)
    jurisdiction=Column(String(100),nullable=False)
    base_url=Column(String(500),nullable=False)
    access_method=Column(String(100))
    is_active=Column(Boolean,default=True)
    crawl_runs=relationship("CrawlRun",back_populates="source")
    drug_records=relationship("DrugRecord",back_populates="source")
#2. Crawl runs table
class CrawlRun(Base):
    __tablename__="crawl_runs"
    id=Column(Integer,primary_key=True,index=True)
    source_id=Column(Integer,ForeignKey("sources.id"),nullable=False)
    started_at=Column(DateTime(timezone=True),default=utc_now)
    completed_at=Column(DateTime(timezone=True))
    status=Column(String(50),default="running")
    pages_discovered=Column(Integer,default=0)
    pages_succeeded=Column(Integer,default=0)
    pages_failed=Column(Integer,default=0)
    source=relationship("Source",back_populates="crawl_runs")
    errors=relationship("CrawlError",back_populates="crawl_run")
#3. Drug Records table
class DrugRecord(Base):
    __tablename__="drug_records"
    id=Column(Integer,primary_key=True,index=True)
    source_id=Column(Integer,ForeignKey("sources.id"),nullable=False)
    crawl_run_id=Column(Integer,ForeignKey("crawl_runs.id"))
    source_identifier=Column(String(200))
    label_title=Column(String(500))
    product_classification = Column(String(100))
    is_human = Column(Boolean)
    generic_name=Column(String(500))
    brand_name=Column(String(500))
    active_ingredients=Column(Text)
    inactive_ingredients = Column(Text)
    dosage_forms=Column(Text)
    strengths=Column(Text)
    source_url=Column(String(1000),nullable=False)
    publisher=Column(String(200),nullable=False)
    jurisdiction=Column(String(100),nullable=False)
    retrieved_at=Column(DateTime(timezone=True),default=utc_now)
    effective_date=Column(String(100))
    content_hash=Column(String(64),nullable=False)
    extraction_status=Column(String(50),default="pending")
    #Historical version tracking
    version_number=Column(Integer,default=1)
    previous_version_id=Column(Integer,ForeignKey("drug_records.id"))
    is_current=Column(Boolean,default=True)
    source=relationship("Source",back_populates="drug_records")
    sections=relationship(
        "DrugSection",
        back_populates="drug",
        cascade="all,delete-orphan"
    )
    previous_version=relationship(
        "DrugRecord",
        remote_side=[id],
        foreign_keys=[previous_version_id]
    )
    __table_args__=(
        UniqueConstraint(
            "source_id",
            "source_identifier",
            "content_hash",
            name="uq_source_identifier_hash"
        ),
        Index("idx_drug_generic_name","generic_name"),
        Index("idx_drug_content_hash","content_hash"),
    )
#4. Drug secytions table
class DrugSection(Base):
    __tablename__="drug_sections"
    id=Column(Integer,primary_key=True,index=True)
    drug_id=Column(
        Integer,
        ForeignKey("drug_records.id"),
        nullable=False
    )
    section_code=Column(String(100))
    section_name=Column(String(200),nullable=False)
    original_text=Column(Text)
    normalized_text=Column(Text)
    drug=relationship("DrugRecord",back_populates="sections")
    __table_args__ = (
    Index("idx_section_name", "section_name"),
    Index("idx_section_drug_id", "drug_id"),
    )
#5. Search synonyms table
class SearchSynonym(Base):
    __tablename__="search_synonyms"
    id=Column(Integer,primary_key=True,index=True)
    condition_name=Column(String(200),nullable=False)
    synonym=Column(String(200),nullable=False)
    __table_args__=(
        UniqueConstraint(
            "condition_name",
            "synonym",
            name="uq_condition_synonym"
        ),
    )
#6. Crawl errors table
class CrawlError(Base):
    __tablename__="crawl_errors"
    id=Column(Integer,primary_key=True,index=True)
    crawl_run_id=Column(
        Integer,
        ForeignKey("crawl_runs.id"),
        nullable=False
    )
    page_url=Column(String(1000))
    error_type=Column(String(200))
    error_message=Column(Text)
    occurred_at=Column(DateTime(timezone=True),default=utc_now)
    crawl_run=relationship("CrawlRun",back_populates="errors")
    
    