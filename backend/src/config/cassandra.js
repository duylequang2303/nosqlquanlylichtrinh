import cassandra from 'cassandra-driver';

let client;

export function connectCassandra() {
  if (client) return client;
  const auth = process.env.CASSANDRA_USERNAME
    ? new cassandra.auth.PlainTextAuthProvider(
        process.env.CASSANDRA_USERNAME,
        process.env.CASSANDRA_PASSWORD || ''
      )
    : undefined;

  client = new cassandra.Client({
    contactPoints: [(process.env.CASSANDRA_CONTACT_POINTS || 'localhost').split(',')[0]],
    localDataCenter: process.env.CASSANDRA_DATACENTER || 'datacenter1',
    keyspace: process.env.CASSANDRA_KEYSPACE || 'schedule_reminder',
    authProvider: auth,
  });
  return client;
}

export function getCassandra() {
  if (!client) return connectCassandra();
  return client;
}

export default getCassandra;
