import 'dotenv/config';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import neo4j from 'neo4j-driver';
import mongoose from 'mongoose';
import User from '../src/models/User.js';
import Event from '../src/models/Event.js';

// Do thi la du lieu dan xuat tu MongoDB: ma nguoi dung va ma su kien lay tu _id that,
// nho vay goi y / nguoi dung tuong tu / bang xep hang deu tro ve cung mot nguoi.
// seed.cypher chi con phan rang buoc; phan du lieu demo dung tu MongoDB.
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SEED_CYPHER = path.resolve(__dirname, '../../database/neo4j/seed.cypher');

// So thich va theo doi mau, gan theo username roi doi sang ma chuan
const DEMO_INTERESTS = {
  an: ['hoc-tap', 'the-thao'],
  binh: ['hoc-tap', 'cong-viec'],
  chi: ['suc-khoe', 'hoc-tap'],
  dung: [],
};

const DEMO_FOLLOWS = [
  ['an', 'binh'],
  ['binh', 'chi'],
  ['an', 'chi'],
];

function statementsOf(cypher) {
  return cypher
    .replace(/\/\/.*$/gm, '')
    .replace(/--.*$/gm, '')
    .split(';')
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
}

async function main() {
  await mongoose.connect(process.env.MONGO_URI || 'mongodb://localhost:27017/schedule_reminder');
  const users = await User.find().select('_id username fullName').lean();
  const events = await Event.find().select('_id userId title startAt tags').lean();
  await mongoose.disconnect();

  const idByUsername = new Map(users.map((u) => [u.username, String(u._id)]));

  const driver = neo4j.driver(
    process.env.NEO4J_URI || 'bolt://localhost:7687',
    neo4j.auth.basic(process.env.NEO4J_USER || 'neo4j', process.env.NEO4J_PASSWORD || 'password123')
  );
  const session = driver.session();

  const constraints = statementsOf(fs.readFileSync(SEED_CYPHER, 'utf-8'));
  for (const stmt of constraints) await session.run(stmt);
  console.log(`[Neo4j] Đã áp ${constraints.length} câu lệnh ràng buộc từ seed.cypher`);

  // Xoa cac nut demo cua bo seed cu (u1..u4, e1..e4)
  await session.run('MATCH (n) WHERE n.demo = true DETACH DELETE n');

  for (const u of users) {
    await session.run(
      `MERGE (u:User {id: $id})
       SET u.username = $username, u.fullName = $fullName`,
      { id: String(u._id), username: u.username, fullName: u.fullName || '' }
    );
  }

  // Xoa nut Event khong con trong MongoDB (su kien da bi xoa hoac do bo seed cu sinh ra)
  const eventIds = events.map((e) => String(e._id));
  await session.run(
    'MATCH (e:Event) WHERE NOT e.id IN $ids DETACH DELETE e',
    { ids: eventIds }
  );

  for (const ev of events) {
    await session.run(
      `MERGE (e:Event {id: $id})
       SET e.title = $title, e.startAt = $startAt
       WITH e
       MATCH (u:User {id: $userId})
       MERGE (u)-[:CREATED]->(e)`,
      {
        id: String(ev._id),
        title: ev.title,
        startAt: ev.startAt instanceof Date ? ev.startAt.toISOString() : String(ev.startAt),
        userId: String(ev.userId),
      }
    );
    for (const tag of ev.tags || []) {
      await session.run(
        `MERGE (t:Tag {name: $name})
         WITH t
         MATCH (e:Event {id: $eventId})
         MERGE (e)-[:TAGGED_WITH]->(t)`,
        { name: tag, eventId: String(ev._id) }
      );
    }
  }

  for (const [username, tags] of Object.entries(DEMO_INTERESTS)) {
    const userId = idByUsername.get(username);
    if (!userId) continue;
    for (const tag of tags) {
      await session.run(
        `MERGE (t:Tag {name: $name})
         WITH t
         MATCH (u:User {id: $userId})
         MERGE (u)-[:INTERESTED_IN]->(t)`,
        { name: tag, userId }
      );
    }
  }

  for (const [follower, followee] of DEMO_FOLLOWS) {
    const a = idByUsername.get(follower);
    const b = idByUsername.get(followee);
    if (!a || !b) continue;
    await session.run(
      `MATCH (x:User {id: $a}), (y:User {id: $b}) MERGE (x)-[:FOLLOWS]->(y)`,
      { a, b }
    );
  }

  const count = await session.run(
    'MATCH (u:User) WITH count(u) AS users MATCH (e:Event) RETURN users, count(e) AS events'
  );
  const record = count.records[0];
  console.log(`[Neo4j] ${record.get('users')} nút User, ${record.get('events')} nút Event (mã lấy từ MongoDB)`);

  await session.close();
  await driver.close();
}

main().catch((err) => {
  console.error('[Neo4j] Seed failed:', err.message);
  process.exit(1);
});
