from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, require_roles
from app.api.response_docs import ERROR_401, ERROR_403, ERROR_422, ERROR_500
from app.db.neo4j import driver
from app.models.user import UserRole
from app.schemas.graph import GraphRelationQueryResponse, GraphRelationUpsertRequest
from app.services.graph_service import GraphService

router = APIRouter(prefix="/graph", tags=["graph"])


@router.post(
    "/relations",
    summary="Upsert memory graph relations for photo",
    operation_id="graphUpsertRelations",
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def upsert_relations(
    payload: GraphRelationUpsertRequest,
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> dict:
    GraphService(driver).upsert_photo_relations(payload.model_dump())
    return {"code": 0, "message": "ok"}


@router.get(
    "/relations/{photo_id}",
    summary="Get memory graph relations for photo",
    operation_id="graphGetRelations",
    response_model=GraphRelationQueryResponse,
    responses={**ERROR_500},
)
def get_relations(photo_id: str) -> GraphRelationQueryResponse:
    data = GraphService(driver).get_photo_relations(photo_id)
    return GraphRelationQueryResponse(**data)
