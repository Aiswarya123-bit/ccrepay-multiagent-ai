from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.db.models import CreditCard, DebitBankAccount
from backend.utils.auth import get_current_user
from backend.api.schemas.schemas import CreditCardOut, DebitAccountOut
from typing import List

router = APIRouter()


@router.get("/my-cards", response_model=List[CreditCardOut])
def get_my_cards(
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return all credit cards belonging to the authenticated customer."""
    if user["role"] != "customer":
        raise HTTPException(status_code=403, detail="Customers only")
    cards = db.query(CreditCard).filter(
        CreditCard.customer_id == user["sub"],
        CreditCard.status != "cancelled"
    ).all()
    return [CreditCardOut(
        card_id=c.card_id,
        card_pan_masked=c.card_pan_masked,
        card_network=c.card_network,
        issuing_bank=c.issuing_bank,
        credit_limit=float(c.credit_limit),
        current_balance=float(c.current_balance),
        minimum_payment_due=float(c.minimum_payment_due),
        payment_due_date=str(c.payment_due_date),
        delinquency_days=c.delinquency_days or 0,
        status=c.status
    ) for c in cards]


@router.get("/my-debit-accounts", response_model=List[DebitAccountOut])
def get_my_debit_accounts(
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return all saved debit bank accounts for the authenticated customer."""
    if user["role"] != "customer":
        raise HTTPException(status_code=403, detail="Customers only")
    accounts = db.query(DebitBankAccount).filter(
        DebitBankAccount.customer_id == user["sub"],
        DebitBankAccount.is_saved == True,
        DebitBankAccount.account_status == "active"
    ).all()
    return [DebitAccountOut(
        account_id=a.account_id,
        bank_ref=a.bank_ref,
        bank_name=a.bank_name,
        account_holder=a.account_holder,
        available_balance=float(a.available_balance),
        account_status=a.account_status,
        currency=a.currency
    ) for a in accounts]


@router.get("/card/{card_id}", response_model=CreditCardOut)
def get_card_detail(
    card_id: str,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a single card — ensures it belongs to this customer."""
    card = db.query(CreditCard).filter(
        CreditCard.card_id == card_id,
        CreditCard.customer_id == user["sub"]
    ).first()
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")
    return CreditCardOut(
        card_id=card.card_id,
        card_pan_masked=card.card_pan_masked,
        card_network=card.card_network,
        issuing_bank=card.issuing_bank,
        credit_limit=float(card.credit_limit),
        current_balance=float(card.current_balance),
        minimum_payment_due=float(card.minimum_payment_due),
        payment_due_date=str(card.payment_due_date),
        delinquency_days=card.delinquency_days or 0,
        status=card.status
    )
