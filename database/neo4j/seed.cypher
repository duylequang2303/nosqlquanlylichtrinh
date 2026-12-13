// ============================================================
// Neo4j seed - Graph database
// Vai tro: quan he nguoi dung - su kien - tag, goi y & ket noi
// Node: User, Event, Tag  |  Relation: CREATED, TAGGED_WITH,
//       INTERESTED_IN, FOLLOWS
//
// Tep nay chi con phan rang buoc. Du lieu demo (nut User, Event, Tag va
// cac canh) duoc seed-neo4j.js sinh ra tu MongoDB de bon CSDL dung cung
// mot ma dinh danh (ObjectId cua user trong MongoDB).
// ============================================================

// ---- Rang buoc toan ven + index (P0.6) ----
// MERGE tren thuoc tinh khong co UNIQUE se quet toan bo node va co the sinh node trung.
CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE;
CREATE CONSTRAINT event_id_unique IF NOT EXISTS FOR (e:Event) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT tag_name_unique IF NOT EXISTS FOR (t:Tag) REQUIRE t.name IS UNIQUE;
CREATE INDEX user_username IF NOT EXISTS FOR (u:User) ON (u.username);
