import oracledb
from config import ORACLE_CONFIG

def get_connection():
    """
    Establishes a connection to the Oracle ALM database using explicit Host, Port, and SID.
    """
    try:
        dsn = oracledb.makedsn(
            host=ORACLE_CONFIG["host"],   # e.g., "10.0.0.5"
            port=ORACLE_CONFIG["port"],   # e.g., 1521
            sid=ORACLE_CONFIG["sid"]      # e.g., "ALMDB"
        )
        conn = oracledb.connect(
            user=ORACLE_CONFIG["user"],
            password=ORACLE_CONFIG["password"],
            dsn=dsn
        )
        return conn
    except Exception as e:
        raise ConnectionError(f"Failed to connect to Oracle DB: {e}")
