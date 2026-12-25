
import os
import secrets
import time
from pathlib import Path

import razorpay

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel


# ==============================
# CONFIGURATION
# ==============================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / "backend" / ".env")

KEY_ID = os.getenv("RAZORPAY_KEY_ID")
KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")

if not KEY_ID or not KEY_SECRET:
    raise RuntimeError("Razorpay API keys are missing from .env")

client = razorpay.Client(auth=(KEY_ID, KEY_SECRET))

PDF_PATH = BASE_DIR / "private" / "The_Rap_Within_Me.pdf"

BOOK_PRICE = 24900  # ₹249 in paise
TOKEN_VALIDITY = 15 * 60  # 15 minutes

# Temporary in-memory download tokens
download_tokens = {}


# ==============================
# FASTAPI APP
# ==============================

app = FastAPI(title="Dib Portfolio Payment API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://dibyanshu-sharma186.github.io",
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


# ==============================
# REQUEST MODEL
# ==============================

class VerifyPayment(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


# ==============================
# HOME
# ==============================

@app.get("/")
def home():
    return {
        "message": "Payment API is running"
    }


# ==============================
# CREATE PAYMENT ORDER
# ==============================

@app.post("/create-order")
def create_order():

    try:
        order = client.order.create({
            "amount": BOOK_PRICE,
            "currency": "INR",
            "receipt": "book_order"
        })

        return {
            "order_id": order["id"],
            "amount": order["amount"],
            "currency": order["currency"],
            "key_id": KEY_ID
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not create payment order"
        )


# ==============================
# VERIFY PAYMENT
# ==============================

@app.post("/verify-payment")
def verify_payment(data: VerifyPayment):

    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": data.razorpay_order_id,
            "razorpay_payment_id": data.razorpay_payment_id,
            "razorpay_signature": data.razorpay_signature
        })

        payment = client.payment.fetch(
            data.razorpay_payment_id
        )

        if payment["order_id"] != data.razorpay_order_id:
            raise HTTPException(
                status_code=400,
                detail="Payment order mismatch"
            )

        if payment["status"] != "captured":
            raise HTTPException(
                status_code=400,
                detail="Payment is not captured"
            )

        if payment["amount"] != BOOK_PRICE:
            raise HTTPException(
                status_code=400,
                detail="Incorrect payment amount"
            )

        if payment["currency"] != "INR":
            raise HTTPException(
                status_code=400,
                detail="Incorrect payment currency"
            )

        # Generate a temporary download token
        token = secrets.token_urlsafe(32)

        download_tokens[token] = (
            time.time() + TOKEN_VALIDITY
        )

        return {
            "success": True,
            "message": "Payment verified successfully",
            "download_token": token
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Payment verification failed"
        )


# ==============================
# SECURE PDF DOWNLOAD
# ==============================

@app.get("/download-book")
def download_book(token: str):

    expiry = download_tokens.get(token)

    if expiry is None:
        raise HTTPException(
            status_code=403,
            detail="Invalid or already used download token"
        )

    if time.time() > expiry:
        download_tokens.pop(token, None)

        raise HTTPException(
            status_code=403,
            detail="Download token has expired"
        )

    if not PDF_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="Book PDF not found"
        )

    # One-time token
    download_tokens.pop(token, None)

    return FileResponse(
        path=PDF_PATH,
        media_type="application/pdf",
        filename="The_Rap_Within_Me.pdf"
    )
