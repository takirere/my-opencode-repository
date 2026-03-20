from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.response_docs import ERROR_500
from app.db.mysql import get_db
from app.db.neo4j import verify_neo4j

router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "",
    summary="Health check for MySQL and Neo4j",
    operation_id="healthCheck",
    responses={**ERROR_500},
)
def health(db: Session = Depends(get_db)) -> dict:
    mysql_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        mysql_ok = False
    return {
        "status": "ok" if mysql_ok else "degraded",
        "mysql": mysql_ok,
        "neo4j": verify_neo4j(),
    }
