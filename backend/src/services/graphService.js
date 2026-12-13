import neo4j from 'neo4j-driver';
import { getNeo4jSession } from '../config/neo4j.js';

// Driver JS gui so nguyen cua JS sang Neo4j duoi dang FLOAT (vi du 10.0), nen cac
// tham so dung trong LIMIT/SKIP phai duoc doi sang Int cua driver.
function toNeo4jParams(params) {
  const out = {};
  for (const [key, value] of Object.entries(params)) {
    out[key] = Number.isInteger(value) ? neo4j.int(value) : value;
  }
  return out;
}

// Integer cua driver la object {low, high}, neu tra thang ra JSON se thanh {"low":2,"high":0}.
function toPlain(value) {
  if (neo4j.isInt(value)) return value.toNumber();
  if (Array.isArray(value)) return value.map(toPlain);
  if (value && typeof value === 'object') {
    const out = {};
    for (const [key, item] of Object.entries(value)) out[key] = toPlain(item);
    return out;
  }
  return value;
}

async function run(cypher, params = {}) {
  const session = getNeo4jSession();
  try {
    const res = await session.run(cypher, toNeo4jParams(params));
    return res.records.map((r) => toPlain(r.toObject()));
  } finally {
    await session.close();
  }
}

export const graphService = {
  // ---- Tao node ----
  async upsertUser(user) {
    await run(
      `MERGE (u:User {id: $id})
       SET u.username = $username, u.fullName = $fullName`,
      { id: user.id, username: user.username, fullName: user.fullName || '' }
    );
  },

  async upsertEvent(event) {
    await run(
      `MERGE (e:Event {id: $id})
       SET e.title = $title, e.startAt = $startAt`,
      { id: event.id, title: event.title, startAt: event.startAt?.toISOString?.() || String(event.startAt) }
    );
    // Quan he CREATED
    await run(
      `MATCH (u:User {id: $userId}), (e:Event {id: $eventId})
       MERGE (u)-[:CREATED]->(e)`,
      { userId: event.userId, eventId: event.id }
    );
  },

  async upsertTag(name) {
    await run(`MERGE (t:Tag {name: $name})`, { name });
  },

  // Xoa han node Event cung moi quan he cua no (CREATED, TAGGED_WITH...)
  async deleteEvent(eventId) {
    await run(`MATCH (e:Event {id: $eventId}) DETACH DELETE e`, { eventId });
  },

  // Dong bo lai toan bo canh TAGGED_WITH theo danh sach tag moi (PUT sua su kien).
  // Lam trong mot cau lenh de Neo4j thuc thi nhu mot giao dich: khong the roi vao
  // trang thai da xoa canh cu ma chua gan canh moi.
  async replaceEventTags(eventId, tags = []) {
    await run(
      `MATCH (e:Event {id: $eventId})-[r:TAGGED_WITH]->() DELETE r
       WITH e
       UNWIND $tags AS name
       MERGE (t:Tag {name: name})
       MERGE (e)-[:TAGGED_WITH]->(t)`,
      { eventId, tags }
    );
  },

  // Rang buoc toan ven + index cho cac thuoc tinh duoc MERGE (P0.6)
  async ensureConstraints() {
    const statements = [
      `CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE`,
      `CREATE CONSTRAINT event_id_unique IF NOT EXISTS FOR (e:Event) REQUIRE e.id IS UNIQUE`,
      `CREATE CONSTRAINT tag_name_unique IF NOT EXISTS FOR (t:Tag) REQUIRE t.name IS UNIQUE`,
      `CREATE INDEX user_username IF NOT EXISTS FOR (u:User) ON (u.username)`,
    ];
    for (const statement of statements) await run(statement);
  },

  // ---- Tao quan he ----
  async linkEventTag(eventId, tagName) {
    await run(
      `MATCH (e:Event {id: $eventId}), (t:Tag {name: $tagName})
       MERGE (e)-[:TAGGED_WITH]->(t)`,
      { eventId, tagName }
    );
  },

  async follow(followerId, followeeId) {
    await run(
      `MATCH (a:User {id: $followerId}), (b:User {id: $followeeId})
       MERGE (a)-[:FOLLOWS]->(b)`,
      { followerId, followeeId }
    );
  },

  async interestedIn(userId, tagName) {
    await run(`MERGE (t:Tag {name: $tagName})`, { tagName });
    await run(
      `MATCH (u:User {id: $userId}), (t:Tag {name: $tagName})
       MERGE (u)-[:INTERESTED_IN]->(t)`,
      { userId, tagName }
    );
  },

  // ---- Truy van goi y ----

  // Goi y su kien theo tag ma user quan tam (chua tao)
  async suggestEvents(userId, limit = 10) {
    return run(
      `MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)
       WHERE NOT (u)-[:CREATED]->(e)
       RETURN e.id AS eventId, e.title AS title, collect(t.name) AS matchedTags, count(t) AS score
       ORDER BY score DESC
       LIMIT $limit`,
      { userId, limit }
    );
  },

  // Nguoi dung tuong tu: cung quan tam >= 2 tag
  async similarUsers(userId, limit = 10) {
    return run(
      `MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:INTERESTED_IN]-(other:User)
       WHERE other.id <> $userId
       RETURN other.id AS userId, other.username AS username, collect(t.name) AS commonTags, count(t) AS common
       ORDER BY common DESC
       LIMIT $limit`,
      { userId, limit }
    );
  },

  // Su kien lien quan: chia se tag
  async relatedEvents(eventId, limit = 10) {
    return run(
      `MATCH (e:Event {id: $eventId})-[:TAGGED_WITH]->(t:Tag)<-[:TAGGED_WITH]-(other:Event)
       WHERE other.id <> $eventId
       RETURN other.id AS eventId, other.title AS title, collect(t.name) AS sharedTags, count(t) AS score
       ORDER BY score DESC
       LIMIT $limit`,
      { eventId, limit }
    );
  },

  // Duong di quan he giua 2 user (toi da 3 buoc)
  async findConnection(userA, userB) {
    return run(
      `MATCH path = shortestPath((a:User {id: $userA})-[:FOLLOWS*..3]-(b:User {id: $userB}))
       RETURN [n IN nodes(path) | n.username] AS chain, length(path) AS hops`,
      { userA, userB }
    );
  },
};

export default graphService;
