from neo4j import Driver


class GraphService:
    def __init__(self, driver: Driver) -> None:
        self.driver = driver

    def upsert_photo_relations(self, payload: dict) -> None:
        query = """
        MERGE (photo:Photo {photoId: $photo_id})
        SET photo.title = $title,
            photo.filePath = $file_path,
            photo.mediaId = $media_id

        MERGE (person:Person {personId: $person_id})
        SET person.name = $person_name,
            person.relationToPatient = $relation_to_patient

        MERGE (time:Time {timeId: $time_id})
        SET time.label = $time_label,
            time.year = $year

        MERGE (place:Place {placeId: $place_id})
        SET place.name = $place_name,
            place.city = $city

        MERGE (photo)-[:HAS_PERSON]->(person)
        MERGE (photo)-[:TAKEN_AT_TIME]->(time)
        MERGE (photo)-[:TAKEN_AT_PLACE]->(place)
        """
        with self.driver.session() as session:
            session.run(query, payload)

    def get_photo_relations(self, photo_id: str) -> dict:
        query = """
        MATCH (photo:Photo {photoId: $photo_id})
        OPTIONAL MATCH (photo)-[:HAS_PERSON]->(person:Person)
        OPTIONAL MATCH (photo)-[:TAKEN_AT_TIME]->(time:Time)
        OPTIONAL MATCH (photo)-[:TAKEN_AT_PLACE]->(place:Place)
        RETURN photo.photoId AS photoId,
               collect(DISTINCT person{.personId, .name, .relationToPatient}) AS persons,
               collect(DISTINCT time{.timeId, .label, .year}) AS times,
               collect(DISTINCT place{.placeId, .name, .city}) AS places
        """
        with self.driver.session() as session:
            record = session.run(query, {"photo_id": photo_id}).single()

        if record is None:
            return {"photo_id": photo_id, "persons": [], "times": [], "places": []}

        return {
            "photo_id": record["photoId"],
            "persons": [p for p in record["persons"] if p.get("personId")],
            "times": [t for t in record["times"] if t.get("timeId")],
            "places": [l for l in record["places"] if l.get("placeId")],
        }
