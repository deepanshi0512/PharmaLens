from app.database.connection import engine,Base
#Import models so SQLAlchemy knows about all six tables
from app.database import models
def initialize_database():
    Base.metadata.create_all(bind=engine)
    print("Database initialized succesfully!")
    print("\nTables created:")
    for table_name in Base.metadata.tables:
        print(f"-{table_name}")

if __name__=="__main__":
    initialize_database()
    