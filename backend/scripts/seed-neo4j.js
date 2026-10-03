import 'dotenv/config';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import neo4j from 'neo4j-driver';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function main() {
  const driver = neo4j.driver(
    process.env.NEO4J_URI || 'bolt://localhost:7687',
    neo4j.auth.basic(process.env.NEO4J_USER || 'neo4j', process.env.NEO4J_PASSWORD || 'password123')
  );
  const session = driver.session();

  const cypherPath = path.resolve(__dirname, '../../database/neo4j/seed.cypher');
  const cypher = fs.readFileSync(cypherPath, 'utf-8');
  const statements = cypher
    .replace(/\/\/.*$/gm, '')
    .split(';')
    .map((s) => s.trim())
    .filter((s) => s.length > 0);

  console.log(`[Neo4j] Executing ${statements.length} statements...`);
  for (const stmt of statements) {
    await session.run(stmt);
  }

  const count = await session.run('MATCH (n) RETURN count(n) AS c');
  console.log('[Neo4j] Seeded. Total nodes:', count.records[0].get('c').toString());

  await session.close();
  await driver.close();
}

main().catch((err) => {
  console.error('[Neo4j] Seed failed:', err.message);
  process.exit(1);
});
