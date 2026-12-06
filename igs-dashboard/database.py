import os
import nh3
import pandas as pd
from sqlalchemy import Column, Float, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()
engine = create_engine("sqlite:///igs_data.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


class CensusTract(Base):
    __tablename__ = "census_tracts"

    id = Column(Integer, primary_key=True)
    census_tract = Column(String, unique=True, nullable=False)
    inclusion_score = Column(Float)
    growth_score = Column(Float)
    economy_score = Column(Float)
    community_score = Column(Float)


Base.metadata.create_all(engine)


def load_csv_into_db(csv_path: str, session, existing_tracts: set):
    """Reads a CSV and inserts only unseen census tracts using set membership."""
    if not os.path.exists(csv_path):
        return

    # Ensure census_tract preserves leading zeros (e.g., '06037102107')
    df = pd.read_csv(csv_path, dtype={"census_tract": str})
    seen_in_file = set()

    for _, row in df.iterrows():
        clean_tract = nh3.clean(str(row["census_tract"]).strip())
        if clean_tract not in existing_tracts and clean_tract not in seen_in_file:
            tract = CensusTract(
                census_tract=clean_tract,
                inclusion_score=float(row["inclusion_score"]),
                growth_score=float(row["growth_score"]),
                economy_score=float(row["economy_score"]),
                community_score=float(row["community_score"]),
            )
            session.add(tract)
            seen_in_file.add(clean_tract)

    existing_tracts.update(seen_in_file)


def init_db(primary_csv: str = "igs_data.csv", secondary_csv: str = "igs_data_extra.csv"):
    with SessionLocal() as session:
        existing_tracts = {row.census_tract for row in session.query(CensusTract.census_tract).all()}
        load_csv_into_db(primary_csv, session, existing_tracts)
        load_csv_into_db(secondary_csv, session, existing_tracts)
        session.commit()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    with SessionLocal() as session:
        print([r.census_tract for r in session.query(CensusTract).all()])