import Redis from 'ioredis';

let client;

export function connectRedis() {
  if (client) return client;
  const url = process.env.REDIS_URL || 'redis://localhost:6379';
  client = new Redis(url, { maxRetriesPerRequest: 2, lazyConnect: false });
  client.on('connect', () => console.log('[Redis] connected'));
  client.on('error', (err) => console.error('[Redis] error:', err.message));
  return client;
}

export function getRedis() {
  if (!client) return connectRedis();
  return client;
}

export default getRedis;
