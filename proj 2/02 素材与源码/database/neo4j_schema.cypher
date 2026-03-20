// =============================================
// 项目：时空回响 (Echoes of Time)
// 文件：neo4j_schema.cypher
// 说明：患者记忆图谱的约束与示例数据
// 适用：Neo4j 5.x
// =============================================

// -----------------------------------------------------
// 1) 唯一约束：人物、时间、地点、老照片节点
// -----------------------------------------------------
CREATE CONSTRAINT person_person_id_unique IF NOT EXISTS
FOR (p:Person)
REQUIRE p.personId IS UNIQUE;

CREATE CONSTRAINT time_time_id_unique IF NOT EXISTS
FOR (t:Time)
REQUIRE t.timeId IS UNIQUE;

CREATE CONSTRAINT place_place_id_unique IF NOT EXISTS
FOR (l:Place)
REQUIRE l.placeId IS UNIQUE;

CREATE CONSTRAINT photo_photo_id_unique IF NOT EXISTS
FOR (m:Photo)
REQUIRE m.photoId IS UNIQUE;

// -----------------------------------------------------
// 2) 示例插入：将人物、时间、地点关联到某张老照片
// -----------------------------------------------------
MERGE (photo:Photo {
  photoId: 'photo_0001',
  title: '老家院子合影',
  filePath: '/assets/photos/photo_0001.jpg'
})
MERGE (person:Person {
  personId: 'person_zhang_san',
  name: '张三',
  relationToPatient: '本人'
})
MERGE (time:Time {
  timeId: 'time_1988_spring_festival',
  label: '1988年春节',
  year: 1988
})
MERGE (place:Place {
  placeId: 'place_henan_xinye_old_home',
  name: '河南新野老宅',
  city: '南阳'
})
MERGE (photo)-[:HAS_PERSON]->(person)
MERGE (photo)-[:TAKEN_AT_TIME]->(time)
MERGE (photo)-[:TAKEN_AT_PLACE]->(place);
