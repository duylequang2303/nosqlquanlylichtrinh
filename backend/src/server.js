import 'dotenv/config';
import express from 'express';
import cors from 'cors';

import { connectMongo } from './config/mongodb.js';
import { connectRedis } from './config/redis.js';
import { connectCassandra } from './config/cassandra.js';
import { getNeo4j } from './config/neo4j.js';
import graphService from './services/graphService.js';

import authRoutes from './routes/authRoutes.js';
import eventRoutes from './routes/eventRoutes.js';
import noteRoutes from './routes/noteRoutes.js';
import graphRoutes from './routes/graphRoutes.js';
import logRoutes from './routes/logRoutes.js';
import leaderboardRoutes from './routes/leaderboardRoutes.js';
import aiRoutes from './routes/aiRoutes.js';
import { startReminderJob } from './jobs/reminderJob.js';

const app = express();
app.use(cors());
app.use(express.json());

app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', service: 'schedule-reminder-backend', time: new Date().toISOString() });
});

app.use('/api/auth', authRoutes);
app.use('/api/events', eventRoutes);
app.use('/api/notes', noteRoutes);
app.use('/api/graph', graphRoutes);
app.use('/api/logs', logRoutes);
app.use('/api/leaderboard', leaderboardRoutes);
app.use('/api/ai', aiRoutes);

// 404
app.use((req, res) => res.status(404).json({ error: 'Không tìm thấy đường dẫn' }));

// Error handler
app.use((err, req, res, next) => {
  console.error('[ERROR]', err.message);
  res.status(err.status || 500).json({ error: err.message || 'Internal error' });
});

async function connectDatabases() {
  const results = {};

  try {
    await connectMongo();
    results.mongo = 'ok';
  } catch (e) {
    results.mongo = `fail: ${e.message}`;
  }

  try {
    connectRedis();
    results.redis = 'ok';
  } catch (e) {
    results.redis = `fail: ${e.message}`;
  }

  try {
    await connectCassandra().connect();
    results.cassandra = 'ok';
  } catch (e) {
    results.cassandra = `fail: ${e.message}`;
  }

  try {
    await getNeo4j().verifyConnectivity();
    results.neo4j = 'ok';
  } catch (e) {
    results.neo4j = `fail: ${e.message}`;
  }

  // Rang buoc UNIQUE + index cho cac thuoc tinh MERGE (P0.6). Loi o day chi canh bao.
  if (results.neo4j === 'ok') {
    try {
      await graphService.ensureConstraints();
      results.neo4jConstraints = 'ok';
    } catch (e) {
      results.neo4jConstraints = `fail: ${e.message}`;
    }
  }

  console.log('[BOOTSTRAP] Database status:', results);
}

function bootstrap() {
  const port = process.env.PORT || 3001;
  app.listen(port, () => console.log(`[SERVER] http://localhost:${port}`));

  connectDatabases()
    .then(() => startReminderJob())
    .catch((err) => console.error('[BOOTSTRAP] error:', err.message));
}

bootstrap();
