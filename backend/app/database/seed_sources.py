from app.database.connection import SessionLocal
from app.database.models import Source
def register_sources():
    db=SessionLocal()
    try:
        #Check whether DailyMed is already registered
        existing_source=(
            db.query(Source)
            .filter(Source.name=="DailyMed")
            .first()
        )
        if existing_source:
            print("DailyMed is already registered.")
            return
        #Register DailyMed as our first data source
        dailymed=Source(
            name="DailyMed",
            publisher="National Library of Medicine(NLM)",
            jurisdiction="United States",
            base_url="https://dailymed.nlm.nih.gov/dailymed/",
            access_method="Official public website",
            is_active=True
        )
        db.add(dailymed)
        db.commit()
        print("DailyMed registered successfully!")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

if __name__=="__main__":
    register_sources()
    