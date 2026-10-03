-- ============================================================
-- Neo4j seed - Graph database
-- Vai tro: quan he nguoi dung - su kien - tag, goi y & ket noi
-- Node: User, Event, Tag  |  Relation: CREATED, TAGGED_WITH,
--       INTERESTED_IN, FOLLOWS
-- ============================================================

// ---- Xoa du lieu demo cu (chi node co property demo=true) ----
MATCH (n) WHERE n.demo = true DETACH DELETE n;

// ---- Tao User ----
MERGE (u1:User {id: 'u1'}) SET u1.username = 'an', u1.fullName = 'Nguyen Van An', u1.demo = true
MERGE (u2:User {id: 'u2'}) SET u2.username = 'binh', u2.fullName = 'Tran Thi Binh', u2.demo = true
MERGE (u3:User {id: 'u3'}) SET u3.username = 'chi', u3.fullName = 'Le Thi Chi', u3.demo = true
MERGE (u4:User {id: 'u4'}) SET u4.username = 'dung', u4.fullName = 'Pham Van Dung', u4.demo = true

// ---- Tao Tag ----
MERGE (tWork:Tag {name: 'cong-viec'}) SET tWork.demo = true
MERGE (tStudy:Tag {name: 'hoc-tap'}) SET tStudy.demo = true
MERGE (tSport:Tag {name: 'the-thao'}) SET tSport.demo = true
MERGE (tHealth:Tag {name: 'suc-khoe'}) SET tHealth.demo = true
MERGE (tFamily:Tag {name: 'gia-dinh'}) SET tFamily.demo = true

// ---- Tao Event ----
MERGE (e1:Event {id: 'e1'}) SET e1.title = 'Hop nhom do an', e1.startAt = '2026-10-10T09:00:00', e1.demo = true
MERGE (e2:Event {id: 'e2'}) SET e2.title = 'Di boi', e2.startAt = '2026-10-11T06:00:00', e2.demo = true
MERGE (e3:Event {id: 'e3'}) SET e3.title = 'On thi NoSQL', e3.startAt = '2026-10-12T19:00:00', e3.demo = true
MERGE (e4:Event {id: 'e4'}) SET e4.title = 'Kham suc khoe', e4.startAt = '2026-10-13T08:00:00', e4.demo = true

// ---- Quan he CREATED ----
MATCH (u1:User {id: 'u1'}), (e1:Event {id: 'e1'}) MERGE (u1)-[:CREATED]->(e1)
MATCH (u1:User {id: 'u1'}), (e2:Event {id: 'e2'}) MERGE (u1)-[:CREATED]->(e2)
MATCH (u2:User {id: 'u2'}), (e3:Event {id: 'e3'}) MERGE (u2)-[:CREATED]->(e3)
MATCH (u3:User {id: 'u3'}), (e4:Event {id: 'e4'}) MERGE (u3)-[:CREATED]->(e4)

// ---- Quan he TAGGED_WITH ----
MATCH (e1:Event {id: 'e1'}), (tWork:Tag {name: 'cong-viec'}) MERGE (e1)-[:TAGGED_WITH]->(tWork)
MATCH (e1:Event {id: 'e1'}), (tStudy:Tag {name: 'hoc-tap'}) MERGE (e1)-[:TAGGED_WITH]->(tStudy)
MATCH (e2:Event {id: 'e2'}), (tSport:Tag {name: 'the-thao'}) MERGE (e2)-[:TAGGED_WITH]->(tSport)
MATCH (e3:Event {id: 'e3'}), (tStudy:Tag {name: 'hoc-tap'}) MERGE (e3)-[:TAGGED_WITH]->(tStudy)
MATCH (e4:Event {id: 'e4'}), (tHealth:Tag {name: 'suc-khoe'}) MERGE (e4)-[:TAGGED_WITH]->(tHealth)

// ---- Quan he INTERESTED_IN ----
MATCH (u1:User {id: 'u1'}), (tStudy:Tag {name: 'hoc-tap'}) MERGE (u1)-[:INTERESTED_IN]->(tStudy)
MATCH (u1:User {id: 'u1'}), (tSport:Tag {name: 'the-thao'}) MERGE (u1)-[:INTERESTED_IN]->(tSport)
MATCH (u2:User {id: 'u2'}), (tStudy:Tag {name: 'hoc-tap'}) MERGE (u2)-[:INTERESTED_IN]->(tStudy)
MATCH (u2:User {id: 'u2'}), (tWork:Tag {name: 'cong-viec'}) MERGE (u2)-[:INTERESTED_IN]->(tWork)
MATCH (u3:User {id: 'u3'}), (tHealth:Tag {name: 'suc-khoe'}) MERGE (u3)-[:INTERESTED_IN]->(tHealth)
MATCH (u3:User {id: 'u3'}), (tStudy:Tag {name: 'hoc-tap'}) MERGE (u3)-[:INTERESTED_IN]->(tStudy)

// ---- Quan he FOLLOWS ----
MATCH (u1:User {id: 'u1'}), (u2:User {id: 'u2'}) MERGE (u1)-[:FOLLOWS]->(u2)
MATCH (u2:User {id: 'u2'}), (u3:User {id: 'u3'}) MERGE (u2)-[:FOLLOWS]->(u3)
MATCH (u1:User {id: 'u1'}), (u3:User {id: 'u3'}) MERGE (u1)-[:FOLLOWS]->(u3)
