
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from pydantic import BaseModel, model_validator, Field
from typing import Literal

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from logger import logger
from pdf_reader import extract_text_from_pdf, extract_customer_details

# SQLAlchemy imports
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    DateTime,
    func
)

from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError


# ==========================================
# 1. PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

TEMPLATE_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"


# ==========================================
# 2. DATABASE CONNECTION
# ==========================================

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "3306")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(
    DATABASE_URL,
    echo=True,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


# ==========================================
# 3. DATABASE TABLE MODEL
# ==========================================

class InsuranceEnquiry(Base):

    __tablename__ = "insurance_enquiries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(10), nullable=False)
    number_of_children = Column(Integer, nullable=False)
    phone_number = Column(String(10), nullable=False)
    city = Column(String(50), nullable=False)
    state = Column(String(50), nullable=False)
    insurance_wanted = Column(String(20), nullable=False)
    other_insurance_details = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        server_default=func.current_timestamp()
    )


# ==========================================
# 4. DATABASE SESSION
# ==========================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ==========================================
# 5. CREATE FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="General Insurance Enquiry System"
)

logger.info("General Insurance Enquiry System started")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================
# 6. CONNECT STATIC FILES
# ==========================================

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


# ==========================================
# 7. CUSTOMER INFORMATION MODEL
# ==========================================

class InsuranceDetails(BaseModel):

    name: str = Field(min_length=2, max_length=50)

    age: int = Field(gt=0, le=100)

    gender: Literal["Male", "Female", "Other"]

    number_of_children: int = Field(ge=0, le=20)

    phone_number: str = Field(
        pattern=r"^[6-9]\d{9}$"
    )

    city: str = Field(min_length=2, max_length=50)

    state: str

    insurance_wanted: Literal[
        "Health",
        "Life",
        "Automobile",
        "Home",
        "Business",
        "Others"
    ]

    other_insurance_details: str | None = None

    @model_validator(mode="after")
    def check_other_insurance(self):

        if self.insurance_wanted == "Others":

            if (
                not self.other_insurance_details
                or not self.other_insurance_details.strip()
            ):

                raise ValueError(
                    "Please describe your insurance requirement"
                )

        return self



# ==========================================
# 8. WEBSITE PAGES
# ==========================================

@app.get("/")
def home():

    return FileResponse(
        TEMPLATE_DIR / "home.html"
    )


@app.get("/enquiry")
def enquiry_page():

    return FileResponse(
        TEMPLATE_DIR / "index.html"
    )


@app.get("/login")
def login_page():

    return FileResponse(
        TEMPLATE_DIR / "login.html"
    )


@app.get("/register")
def register_page():

    return FileResponse(
        TEMPLATE_DIR / "register.html"
    )



@app.get("/enquiry")
def enquiry_page():

    return FileResponse(
        TEMPLATE_DIR / "index.html"
    )

# ==========================================
# 9. SUBMIT INSURANCE ENQUIRY
# ==========================================

@app.post("/submit")
def submit_insurance(
    data: InsuranceDetails,
    db: Session = Depends(get_db)
):

    logger.info("New insurance enquiry received")

    try:

        new_enquiry = InsuranceEnquiry(
            **data.model_dump()
        )

        db.add(new_enquiry)

        db.commit()

        db.refresh(new_enquiry)

        logger.info(
            f"Insurance enquiry saved successfully. Enquiry ID: {new_enquiry.id}"
        )

        return {
            "message": "Insurance enquiry submitted successfully",
            "enquiry_id": new_enquiry.id,
            "customer_details": data.model_dump()
        }

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Failed to save insurance enquiry"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to save insurance enquiry in database"
        )


# ==========================================
# 10. UPLOAD PDF AND EXTRACT CUSTOMER DETAILS
# ==========================================

@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):

    if file.content_type != "application/pdf":

        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file"
        )

    try:

        pdf_bytes = await file.read()

        extracted_text = extract_text_from_pdf(pdf_bytes)

        customer_details = extract_customer_details(
            extracted_text
        )

        if not extracted_text.strip():

            raise HTTPException(
                status_code=400,
                detail="No readable text found in PDF"
            )

        return {
            "message": "PDF processed successfully",
            "customer_details": customer_details
        }

    finally:

        await file.close()
