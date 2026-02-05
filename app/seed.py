"""Seed the watchlist with ~25 small-cap stocks in relevant sectors."""

from app.database import SessionLocal, Base, engine
from app.models.stock import Stock

SEED_STOCKS = [
    ("SOFI", "SoFi Technologies", "Financial Technology"),
    ("PLTR", "Palantir Technologies", "Technology"),
    ("IONQ", "IonQ", "Quantum Computing"),
    ("RKLB", "Rocket Lab USA", "Aerospace & Defense"),
    ("STEM", "Stem Inc", "Clean Energy"),
    ("QS", "QuantumScape", "Battery Technology"),
    ("DNA", "Ginkgo Bioworks", "Biotechnology"),
    ("ASTS", "AST SpaceMobile", "Telecommunications"),
    ("GSAT", "Globalstar", "Telecommunications"),
    ("AEHR", "Aehr Test Systems", "Semiconductor Equipment"),
    ("BEEM", "Beam Global", "Clean Energy"),
    ("MVST", "Microvast Holdings", "Battery Technology"),
    ("RDW", "Redwire Corporation", "Aerospace & Defense"),
    ("ARQQ", "Arqit Quantum", "Cybersecurity"),
    ("MP", "MP Materials", "Materials / Rare Earth"),
    ("OPEN", "Opendoor Technologies", "Technology"),
    ("BITF", "Bitfarms", "Technology / Blockchain"),
    ("EVGO", "EVgo", "Electric Vehicle Infrastructure"),
    ("CHPT", "ChargePoint Holdings", "Electric Vehicle Infrastructure"),
    ("SOUN", "SoundHound AI", "Artificial Intelligence"),
    ("BBAI", "BigBear.ai", "Artificial Intelligence"),
    ("NNOX", "Nano-X Imaging", "Healthcare Technology"),
    ("VNET", "VNET Group", "Cloud Computing"),
    ("SLDP", "Solid Power", "Battery Technology"),
    ("GRAB", "Grab Holdings", "Technology"),
]


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = {s.ticker for s in db.query(Stock.ticker).all()}
        added = 0
        for ticker, name, sector in SEED_STOCKS:
            if ticker not in existing:
                db.add(Stock(ticker=ticker, name=name, sector=sector))
                added += 1
        db.commit()
        total = db.query(Stock).count()
        print(f"Seed complete: {added} new stocks added ({total} total)")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
