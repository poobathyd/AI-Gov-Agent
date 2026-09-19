"""Load the control library (modules + question bank) into the database.

Default: create tables if missing and UPSERT modules/questions from seed_data/.
Never drops users, assessments, responses, leads, or unsubscribes.

Use `python seed.py --force` to wipe ALL data and reseed from scratch.
"""
import json
import pathlib
import sys

from sqlalchemy import inspect

import models
from database import Base, engine, SessionLocal

HERE = pathlib.Path(__file__).parent / "seed_data"


def _schema_outdated() -> bool:
    insp = inspect(engine)
    if "assessments" not in insp.get_table_names():
        return False
    cols = {c["name"] for c in insp.get_columns("assessments")}
    return "user_id" not in cols


def _upsert_row(db, model, pk_key, data):
    existing = db.get(model, data[pk_key])
    if existing is None:
        db.add(model(**data))
        return "insert"
    for k, v in data.items():
        setattr(existing, k, v)
    return "update"


def _upsert_catalog(db):
    inserted = updated = 0
    for mfile in sorted(HERE.glob("modules*.json")):
        for m in json.loads(mfile.read_text(encoding="utf-8")):
            kind = _upsert_row(db, models.Module, "id", m)
            inserted += kind == "insert"
            updated += kind == "update"
    for qfile in sorted(HERE.glob("questions*.json")):
        for q in json.loads(qfile.read_text(encoding="utf-8")):
            kind = _upsert_row(db, models.Question, "qid", q)
            inserted += kind == "insert"
            updated += kind == "update"
    db.commit()
    return inserted, updated


def run(force: bool = False):
    if _schema_outdated():
        print("Old database schema detected — rebuilding (dev mode: data reset).")
        force = True
    if force:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            for mfile in sorted(HERE.glob("modules*.json")):
                for m in json.loads(mfile.read_text(encoding="utf-8")):
                    db.add(models.Module(**m))
            for qfile in sorted(HERE.glob("questions*.json")):
                for q in json.loads(qfile.read_text(encoding="utf-8")):
                    db.add(models.Question(**q))
            db.commit()
            by_sector = {}
            for m in db.query(models.Module).all():
                by_sector[m.sector] = by_sector.get(m.sector, 0) + 1
            print(f"Force-reseeded {db.query(models.Module).count()} modules, "
                  f"{db.query(models.Question).count()} questions "
                  f"across sectors: {by_sector}.")
        finally:
            db.close()
        return

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ins, upd = _upsert_catalog(db)
        by_sector = {}
        for m in db.query(models.Module).all():
            by_sector[m.sector] = by_sector.get(m.sector, 0) + 1
        print(f"Catalog upsert complete (inserted {ins}, updated {upd}). "
              f"{db.query(models.Module).count()} modules, "
              f"{db.query(models.Question).count()} questions "
              f"across sectors: {by_sector}. Users/assessments/leads were not touched.")
    finally:
        db.close()


if __name__ == "__main__":
    run(force="--force" in sys.argv)
