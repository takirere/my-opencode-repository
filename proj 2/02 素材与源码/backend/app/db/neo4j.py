from neo4j import GraphDatabase

from app.core.config import settings

driver = GraphDatabase.driver(
    settings.neo4j_uri,
    auth=(settings.neo4j_user, settings.neo4j_password),
)


def verify_neo4j() -> bool:
    try:
        with driver.session() as session:
            session.run("RETURN 1 AS ok")
        return True
    except Exception:
        return False
