import neo4j from 'neo4j-driver';

let driver;

export function connectNeo4j() {
  if (driver) return driver;
  const uri = process.env.NEO4J_URI || 'bolt://localhost:7687';
  driver = neo4j.driver(
    uri,
    neo4j.auth.basic(
      process.env.NEO4J_USER || 'neo4j',
      process.env.NEO4J_PASSWORD || 'password123'
    )
  );
  return driver;
}

export function getNeo4j() {
  if (!driver) return connectNeo4j();
  return driver;
}

export function getNeo4jSession() {
  return getNeo4j().session();
}

export default getNeo4j;
