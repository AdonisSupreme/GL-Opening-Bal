from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from email.message import EmailMessage
from html import escape
from pathlib import Path
import smtplib
import time

import pandas as pd
import schedule
from rich.console import Console
from rich.panel import Panel

from config import APP_CONFIG, EMAIL_CONFIG, build_output_dir, build_report_filename
from db import get_connection
from exporter import export_to_excel
from logger import setup_logger
from queries import GL_OPENING_BALANCE_QUERY

console = Console()
logger = setup_logger()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Core GL Opening Balance extraction pipeline"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate scheduler and trigger a run about 2 minutes after startup",
    )
    parser.add_argument(
        "--run-now",
        action="store_true",
        help="Run pipeline immediately without waiting for the daily scheduler",
    )
    return parser.parse_args()


def banner():
    console.print(
        Panel.fit(
            "[bold cyan]CORE GL OPENING BALANCE REPORT[/bold cyan]\n"
            "[dim]Automated extraction, styled delivery, 08:00 ready.[/dim]"
        )
    )


def build_email_html(df: pd.DataFrame, generated_at: datetime) -> str:
    row_count = len(df)
    branch_count = df["BRANCH_CODE"].nunique() if "BRANCH_CODE" in df.columns and not df.empty else 0
    currencies = ", ".join(df["CURRENCY"].dropna().astype(str).unique()) if "CURRENCY" in df.columns else ""
    total_balance = pd.to_numeric(df["TODAY_BALANCE"], errors="coerce").fillna(0).sum() if "TODAY_BALANCE" in df.columns else 0

    preview_rows = []
    for _, row in df.head(6).fillna("").iterrows():
        preview_rows.append(
            "<tr>"
            f"<td>{escape(str(row.get('BRANCH_CODE', '')))}</td>"
            f"<td>{escape(str(row.get('BRANCH', '')))}</td>"
            f"<td>{escape(str(row.get('CURRENCY', '')))}</td>"
            f"<td>{escape(str(row.get('GL_HEAD', '')))}</td>"
            f"<td style='text-align:right;'>{escape(str(row.get('TODAY_BALANCE', '')))}</td>"
            "</tr>"
        )

    preview_html = "".join(preview_rows) or (
        "<tr><td colspan='5' style='padding:16px;text-align:center;color:#94a3b8;'>"
        "No rows were returned for this run."
        "</td></tr>"
    )

    return f"""
<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#020617;font-family:Segoe UI,Arial,sans-serif;color:#e2e8f0;">
  <div style="max-width:900px;margin:0 auto;padding:32px 18px;">
    <div style="background:linear-gradient(135deg,#0f172a 0%,#111827 45%,#0f766e 100%);border:1px solid #1e293b;border-radius:24px;overflow:hidden;box-shadow:0 24px 80px rgba(15,23,42,0.45);">
      <div style="padding:28px 30px 16px 30px;border-bottom:1px solid rgba(148,163,184,0.16);">
        <div style="display:inline-block;padding:8px 14px;border-radius:999px;background:rgba(45,212,191,0.12);color:#99f6e4;font-size:12px;letter-spacing:1.6px;text-transform:uppercase;">Core Banking Extract</div>
        <h1 style="margin:16px 0 8px 0;font-size:28px;line-height:1.2;color:#f8fafc;">GL Opening Balance Report</h1>
        <p style="margin:0;color:#cbd5e1;font-size:15px;line-height:1.7;">
          The latest opening balance extraction has completed successfully and the Excel report is attached for operational review.
        </p>
      </div>
      <div style="padding:24px 30px;">
        <div style="display:flex;flex-wrap:wrap;gap:14px;margin-bottom:22px;">
          <div style="flex:1;min-width:160px;background:rgba(15,23,42,0.65);border:1px solid rgba(148,163,184,0.14);border-radius:18px;padding:16px;">
            <div style="font-size:12px;color:#94a3b8;text-transform:uppercase;letter-spacing:1.2px;">Generated</div>
            <div style="margin-top:8px;font-size:18px;color:#f8fafc;">{escape(generated_at.strftime('%d %b %Y %H:%M'))}</div>
          </div>
          <div style="flex:1;min-width:160px;background:rgba(15,23,42,0.65);border:1px solid rgba(148,163,184,0.14);border-radius:18px;padding:16px;">
            <div style="font-size:12px;color:#94a3b8;text-transform:uppercase;letter-spacing:1.2px;">Rows Extracted</div>
            <div style="margin-top:8px;font-size:18px;color:#f8fafc;">{row_count}</div>
          </div>
          <div style="flex:1;min-width:160px;background:rgba(15,23,42,0.65);border:1px solid rgba(148,163,184,0.14);border-radius:18px;padding:16px;">
            <div style="font-size:12px;color:#94a3b8;text-transform:uppercase;letter-spacing:1.2px;">Branches</div>
            <div style="margin-top:8px;font-size:18px;color:#f8fafc;">{branch_count}</div>
          </div>
        </div>
        <div style="margin-bottom:18px;color:#cbd5e1;font-size:14px;">
          <strong style="color:#f8fafc;">Currencies:</strong> {escape(currencies or 'No currency values returned')}
        </div>
        <div style="border:1px solid rgba(148,163,184,0.16);border-radius:20px;overflow:hidden;background:rgba(15,23,42,0.72);">
          <table style="width:100%;border-collapse:collapse;">
            <thead>
              <tr style="background:rgba(30,41,59,0.92);">
                <th style="padding:14px;text-align:left;font-size:12px;color:#93c5fd;text-transform:uppercase;letter-spacing:1px;">Branch Code</th>
                <th style="padding:14px;text-align:left;font-size:12px;color:#93c5fd;text-transform:uppercase;letter-spacing:1px;">Branch</th>
                <th style="padding:14px;text-align:left;font-size:12px;color:#93c5fd;text-transform:uppercase;letter-spacing:1px;">Currency</th>
                <th style="padding:14px;text-align:left;font-size:12px;color:#93c5fd;text-transform:uppercase;letter-spacing:1px;">GL Head</th>
                <th style="padding:14px;text-align:right;font-size:12px;color:#93c5fd;text-transform:uppercase;letter-spacing:1px;">Today Balance</th>
              </tr>
            </thead>
            <tbody>
              {preview_html}
            </tbody>
          </table>
        </div>
      </div>
      <div style="padding:18px 30px 28px 30px;color:#94a3b8;font-size:12px;line-height:1.7;">
        Automated message from the GL Opening Balance extraction service. The attached workbook contains the full dataset for this run.
      </div>
    </div>
  </div>
</body>
</html>
"""


def send_email(file_path: Path, df: pd.DataFrame, generated_at: datetime):
    msg = EmailMessage()
    msg["From"] = EMAIL_CONFIG["from"]
    msg["To"] = ", ".join(EMAIL_CONFIG["to"])
    msg["Cc"] = ", ".join(EMAIL_CONFIG["cc"])
    msg["Subject"] = APP_CONFIG["report_subject"]

    plain_text = (
        "Please find attached the GL Opening Balance Report.\n\n"
        f"Generated at: {generated_at:%Y-%m-%d %H:%M:%S}\n"
        f"Rows extracted: {len(df)}\n"
    )
    msg.set_content(plain_text)
    msg.add_alternative(build_email_html(df, generated_at), subtype="html")

    with open(file_path, "rb") as handle:
        msg.add_attachment(
            handle.read(),
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=file_path.name,
        )

    with smtplib.SMTP(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"]) as smtp:
        smtp.starttls()
        smtp.login(EMAIL_CONFIG["smtp_username"], EMAIL_CONFIG["smtp_password"])
        smtp.send_message(msg)

    logger.info(
        "Email sent to %s (cc: %s)",
        EMAIL_CONFIG["to"],
        EMAIL_CONFIG["cc"],
    )


def run_pipeline():
    banner()
    generated_at = datetime.now()
    output_dir = build_output_dir()
    report_file = output_dir / build_report_filename()

    logger.info("Starting GL opening balance extraction")
    logger.info("Connecting to Oracle core database")

    conn = get_connection()
    try:
        df = pd.read_sql(GL_OPENING_BALANCE_QUERY, conn)
        export_to_excel(df, report_file)
        logger.info("Report exported to %s (%s rows)", report_file.resolve(), len(df))
    finally:
        conn.close()

    send_email(report_file, df, generated_at)
    logger.info("Pipeline completed successfully")


def run_scheduler(run_time: str):
    schedule.clear()
    schedule.every().day.at(run_time).do(run_pipeline)
    logger.info("Scheduler armed for daily execution at %s", run_time)

    while True:
        schedule.run_pending()
        time.sleep(1)


def schedule_dry_run():
    run_at = datetime.now() + timedelta(minutes=2)
    run_time = run_at.strftime("%H:%M")
    logger.warning("Dry-run mode enabled, pipeline will trigger at %s", run_at.strftime("%H:%M:%S"))
    run_scheduler(run_time)


if __name__ == "__main__":
    args = parse_args()

    if args.run_now:
        logger.warning("Run-now mode enabled")
        run_pipeline()
    elif args.dry_run:
        schedule_dry_run()
    else:
        run_scheduler(APP_CONFIG["run_time"])
