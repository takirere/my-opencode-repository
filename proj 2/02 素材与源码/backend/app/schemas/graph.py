from pydantic import BaseModel, Field


class GraphRelationUpsertRequest(BaseModel):
    media_id: int = Field(ge=1)
    photo_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=128)
    file_path: str = Field(min_length=1, max_length=500)
    person_id: str = Field(min_length=1, max_length=128)
    person_name: str = Field(min_length=1, max_length=64)
    relation_to_patient: str = Field(default="未知", max_length=64)
    time_id: str = Field(min_length=1, max_length=128)
    time_label: str = Field(min_length=1, max_length=128)
    year: int | None = None
    place_id: str = Field(min_length=1, max_length=128)
    place_name: str = Field(min_length=1, max_length=128)
    city: str | None = Field(default=None, max_length=64)


class GraphRelationQueryResponse(BaseModel):
    photo_id: str
    persons: list[dict]
    times: list[dict]
    places: list[dict]
