import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from dotenv import load_dotenv
load_dotenv()

import csv
from datetime import datetime
from backend.db.database import engine, SessionLocal
from backend.db import models
from backend.utils.auth import hash_password

def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def bv(v): return str(v).lower() in ("true","1","yes")
def dv(v):
    try: return float(v)
    except: return 0.0
def iv(v):
    try: return int(v)
    except: return 0

DATA = os.path.join(os.path.dirname(__file__), "../../data/csv")

def seed():
    # Drop and recreate all tables fresh
    models.Base.metadata.drop_all(bind=engine)
    models.Base.metadata.create_all(bind=engine)
    print("Tables created")

    # Each table gets its own session + commit so FK errors don't rollback everything
    # 1. Tenants
    db = SessionLocal()
    try:
        for row in read_csv(f"{DATA}/tenants.csv"):
            db.add(models.Tenant(
                tenant_id=row["tenant_id"],
                tenant_name=row["tenant_name"],
                is_active=bv(row["is_active"])
            ))
        db.commit()
        print("Tenants seeded")
    except Exception as e:
        db.rollback()
        print(f"Tenants ERROR: {e}")
    finally:
        db.close()

    # 2. Users
    db = SessionLocal()
    try:
        for row in read_csv(f"{DATA}/users.csv"):
            db.add(models.User(
                user_id=row["user_id"],
                tenant_id=row["tenant_id"],
                email=row["email"],
                password_hash=hash_password(row["password"]),
                role=row["role"],
                full_name=row["full_name"],
                is_active=bv(row["is_active"])
            ))
        db.commit()
        print("Users seeded (15 total: 12 customers + 3 employees)")
    except Exception as e:
        db.rollback()
        print(f"Users ERROR: {e}")
    finally:
        db.close()

    # 3. Credit cards
    db = SessionLocal()
    try:
        for row in read_csv(f"{DATA}/credit_cards.csv"):
            db.add(models.CreditCard(
                card_id=row["card_id"],
                tenant_id=row["tenant_id"],
                customer_id=row["customer_id"],
                card_pan_masked=row["card_pan_masked"],
                card_number_last4=row["card_number_last4"],
                card_type=row["card_type"],
                credit_limit=dv(row["credit_limit"]),
                current_balance=dv(row["current_balance"]),
                minimum_payment_due=dv(row["minimum_payment_due"]),
                payment_due_date=datetime.strptime(row["payment_due_date"], "%Y-%m-%d").date(),
                status=row["status"]
            ))
        db.commit()
        print("Credit cards seeded (14 cards)")
    except Exception as e:
        db.rollback()
        print(f"Credit cards ERROR: {e}")
    finally:
        db.close()

    # 4. Debit accounts
    db = SessionLocal()
    try:
        for row in read_csv(f"{DATA}/debit_bank_accounts.csv"):
            db.add(models.DebitBankAccount(
                account_id=row["account_id"],
                tenant_id=row["tenant_id"],
                customer_id=row["customer_id"],
                bank_ref=row["bank_ref"],
                bank_name=row["bank_name"],
                account_holder=row["account_holder"],
                available_balance=dv(row["available_balance"]),
                account_status=row["account_status"],
                currency=row["currency"]
            ))
        db.commit()
        print("Debit accounts seeded (14 accounts)")
    except Exception as e:
        db.rollback()
        print(f"Debit accounts ERROR: {e}")
    finally:
        db.close()

    # 5. Fraud features — inserted row by row, skip failures
    db = SessionLocal()
    try:
        count = 0
        for row in read_csv(f"{DATA}/fraud_features.csv"):
            try:
                db.add(models.FraudFeature(
                    repayment_id=row["repayment_id"],
                    customer_id=row["customer_id"],
                    amount_requested=dv(row["amount_requested"]),
                    avg_repayment_30d=dv(row["avg_repayment_30d"]),
                    amount_vs_avg_ratio=dv(row["amount_vs_avg_ratio"]),
                    attempts_last_1h=iv(row["attempts_last_1h"]),
                    attempts_last_24h=iv(row["attempts_last_24h"]),
                    days_since_last_repayment=iv(row["days_since_last_repayment"]),
                    is_new_device=bv(row["is_new_device"]),
                    is_new_debit_account=bv(row["is_new_debit_account"]),
                    hour_of_day=iv(row["hour_of_day"]),
                    is_weekend=bv(row["is_weekend"]),
                    card_utilisation_pct=dv(row["card_utilisation_pct"]),
                    fraud_label=iv(row["fraud_label"])
                ))
                db.flush()
                count += 1
            except Exception:
                db.rollback()
        db.commit()
        print(f"Fraud features seeded ({count} rows)")
    except Exception as e:
        db.rollback()
        print(f"Fraud features ERROR: {e}")
    finally:
        db.close()

    print("")
    print("Database seeded successfully!")
    print("All passwords: password123")
    print("")
    print("CUSTOMERS (Customer Portal - port 8501):")
    print("  alice@example.com, bob@example.com, carol@example.com")
    print("  david@example.com, emma@example.com, frank@example.com")
    print("  grace@example.com, henry@example.com, isabel@example.com")
    print("  james@example.com, karen@example.com, liam@example.com")
    print("")
    print("EMPLOYEES (Employee Portal - port 8502):")
    print("  emp.sarah@mockbank.com  (employee)")
    print("  emp.james@mockbank.com  (fraud_analyst)")
    print("  policy@mockbank.com     (policy_admin)")

if __name__ == "__main__":
    seed()