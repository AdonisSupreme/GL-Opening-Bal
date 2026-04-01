import logging
import time

import oracledb
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel

from config import ORACLE_CONFIG

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[RichHandler(rich_tracebacks=True)],
)
logger = logging.getLogger("GL-CORE-DB-TEST")
console = Console()


def test_direct_connection():
    console.print(Panel.fit("[bold cyan]TESTING CORE ORACLE DB CONNECTION[/bold cyan]"))

    start_time = time.time()
    try:
        conn = oracledb.connect(
            user=ORACLE_CONFIG["user"],
            password=ORACLE_CONFIG["password"],
            dsn=oracledb.makedsn(
                host=ORACLE_CONFIG["host"],
                port=ORACLE_CONFIG["port"],
                sid=ORACLE_CONFIG["sid"],
            ),
        )
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM dual")
        result = cursor.fetchone()
        if result and result[0] == 1:
            logger.info("Direct connection test succeeded.")
        else:
            logger.warning("Unexpected test result: %s", result)
        cursor.close()
        conn.close()
    except Exception as exc:
        logger.error("Direct connection test failed")
        logger.exception(exc)
    finally:
        elapsed = round(time.time() - start_time, 2)
        logger.info("Time taken: %s seconds\n", elapsed)


if __name__ == "__main__":
    console.print("[bold yellow]Starting Oracle DB connection test...[/bold yellow]\n")
    test_direct_connection()
    console.print("[bold green]Test completed.[/bold green]")
