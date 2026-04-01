from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()


def _split_emails(value: str) -> list[str]:
    return [email.strip() for email in value.split(",") if email.strip()]


APP_CONFIG = {
    "name": os.getenv("APP_NAME", "GL_OPENING_BALANCE_REPORT"),
    "env": os.getenv("APP_ENV", "production"),
    "run_time": os.getenv("RUN_TIME", "08:00"),
    "report_year": os.getenv("REPORT_YEAR", str(datetime.now().year)),
    "report_subject": os.getenv("REPORT_SUBJECT", "GL Opening Balance Report."),
    "report_filename_prefix": os.getenv(
        "REPORT_FILENAME_PREFIX",
        "GL_Opening_Balance_Report",
    ),
    "core_schema": os.getenv("CORE_SCHEMA", "AFCPRODIDC"),
    "gl_account_codes": [
        code.strip()
        for code in os.getenv(
            "GL_ACCOUNT_CODES",
            "141002001,141002002,141002003,141002004,141002005,141002006,141002007",
        ).split(",")
        if code.strip()
    ],
}

ORACLE_CONFIG = {
    "host": os.getenv("ORACLE_HOST"),
    "port": int(os.getenv("ORACLE_PORT", 1521)),
    "sid": os.getenv("ORACLE_SID"),
    "user": os.getenv("ORACLE_USER"),
    "password": os.getenv("ORACLE_PASSWORD"),
}

EMAIL_CONFIG = {
    "from": os.getenv("EMAIL_FROM"),
    "to": _split_emails(os.getenv("EMAIL_TO", "")),
    "cc": _split_emails(os.getenv("EMAIL_CC", "")),
    "smtp_server": os.getenv("SMTP_SERVER"),
    "smtp_port": int(os.getenv("SMTP_PORT", 587)),
    "smtp_username": os.getenv("SMTP_USERNAME", os.getenv("EMAIL_FROM", "")),
    "smtp_password": os.getenv("SMTP_PASSWORD"),
}

OUTPUT_BASE_DIR = Path(os.getenv("OUTPUT_BASE_DIR", "output"))
OUTPUT_BASE_DIR.mkdir(parents=True, exist_ok=True)


def build_output_dir() -> Path:
    run_timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_dir = OUTPUT_BASE_DIR / run_timestamp
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def build_report_filename() -> str:
    date_stamp = datetime.now().strftime("%Y%m%d")
    prefix = APP_CONFIG["report_filename_prefix"]
    return f"{prefix}_{date_stamp}.xlsx"
