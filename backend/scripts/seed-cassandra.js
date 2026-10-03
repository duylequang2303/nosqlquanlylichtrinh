import 'dotenv/config';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import cassandra from 'cassandra-driver';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const KEYSPACE = process.env.CASSANDRA_KEYSPACE || 'schedule_reminder';

const client = new cassandra.Client({
  contactPoints: [(process.env.CASSANDRA_CONTACT_POINTS || 'localhost').split(',')[0]],
  localDataCenter: process.env.CASSANDRA_DATACENTER || 'datacenter1',
});

function splitStatements(cql) {
  return cql
    .replace(/--.*$/gm, '')
    .split(';')
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
}

async function main() {
  const cqlPath = path.resolve(__dirname, '../../database/cassandra/schema.cql');
  const cql = fs.readFileSync(cqlPath, 'utf-8');
  const statements = splitStatements(cql);

  console.log(`[Cassandra] Executing ${statements.length} statements...`);
  for (const stmt of statements) {
    await client.execute(stmt);
  }
  console.log('[Cassandra] Schema created.');

  await client.execute(`USE ${KEYSPACE}`);

  // Du lieu mau: log hoat dong cho user demo 'u1' trong thang hien tai
  const now = new Date();
  const ym = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
  const samples = [
    ['login', 'e1'],
    ['create_event', 'e1'],
    ['list_events', null],
    ['complete_event', 'e2'],
    ['reminder_sent', 'e3'],
  ];
  for (let i = 0; i < samples.length; i++) {
    const t = new Date(now.getTime() - (samples.length - i) * 3600 * 1000);
    await client.execute(
      `INSERT INTO activity_logs (user_id, year_month, event_time, action, target_id, metadata)
       VALUES (?, ?, ?, ?, ?, ?)`,
      ['u1', ym, t, samples[i][0], samples[i][1], null],
      { prepare: true }
    );
  }
  console.log('[Cassandra] Seeded sample activity logs for user u1.');

  await client.shutdown();
}

main().catch((err) => {
  console.error('[Cassandra] Seed failed:', err.message);
  process.exit(1);
});
