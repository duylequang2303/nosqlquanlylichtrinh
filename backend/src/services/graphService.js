import { getNeo4jSession } from '../config/neo4j.js';

async function run(cypher, params = {}) {
  const session = getNeo4jSession();
  try {
    const res = await session.run(cypher, params);
    return res.records.map((r) => r.toObject());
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

  // ---- Tao quan he ----
  async linkEventTag(eventId, tagName) {
    await run(
      `MATCH (e:Event {id: $eventId}), (t:Tag {name: $name})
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
    await run(`MERGE (t:Tag {name: $name})`, { name: tagName });
    await run(
      `MATCH (u:User {id: $userId}), (t:Tag {name: $name})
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
