import { Router } from 'express';
import Event from '../models/Event.js';
import redisService from '../services/redisService.js';
import graphService from '../services/graphService.js';
import { logActivity } from '../services/cassandraService.js';
import { scheduleEventReminders, cancelEventReminders } from '../services/reminderService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();
router.use(requireAuth);

// Danh sach + loc/tim kiem/sap xep + cache Redis
router.get('/', async (req, res, next) => {
  try {
    const { from, to, status, tag, q, sort = 'startAt' } = req.query;
    const filter = { userId: req.userId };
    if (from || to) {
      filter.startAt = {};
      if (from) filter.startAt.$gte = new Date(from);
      if (to) filter.startAt.$lte = new Date(to);
    }
    if (status) filter.status = status;
    if (tag) filter.tags = tag;
    if (q) filter.$text = { $search: q };

    const useCache = !from && !to && !q && !status && !tag;
    if (useCache) {
      const cached = await redisService.getCachedEvents(req.userId);
      if (cached) return res.json({ source: 'redis-cache', items: cached });
    }

    const items = await Event.find(filter).sort({ [sort]: 1 }).limit(200).lean();
    if (useCache) await redisService.cacheEvents(req.userId, items, 120);

    await logActivity({ userId: req.userId, action: 'list_events', metadata: { count: items.length } });
    res.json({ source: 'mongodb', items });
  } catch (err) {
    next(err);
  }
});

// Thong ke nhanh (Mongo aggregation)
router.get('/stats', async (req, res, next) => {
  try {
    const byStatus = await Event.aggregate([
      { $match: { userId: req.userId } },
      { $group: { _id: '$status', count: { $sum: 1 } } },
    ]);
    const byPriority = await Event.aggregate([
      { $match: { userId: req.userId } },
      { $group: { _id: '$priority', count: { $sum: 1 } } },
    ]);
    res.json({ byStatus, byPriority });
  } catch (err) {
    next(err);
  }
});

router.get('/:id', async (req, res, next) => {
  try {
    const event = await Event.findOne({ _id: req.params.id, userId: req.userId });
    if (!event) return res.status(404).json({ error: 'Khong tim thay' });
    res.json(event);
  } catch (err) {
    next(err);
  }
});

router.post('/', async (req, res, next) => {
  try {
    const event = await Event.create({ ...req.body, userId: req.userId });
    await redisService.invalidateEvents(req.userId);
    await scheduleEventReminders(event);

    // Dong bo Neo4j: Event + quan he CREATED + TAGGED_WITH
    await graphService.upsertEvent({
      id: String(event._id),
      userId: event.userId,
      title: event.title,
      startAt: event.startAt,
    });
    for (const tag of event.tags || []) {
      await graphService.upsertTag(tag);
      await graphService.linkEventTag(String(event._id), tag);
    }

    await logActivity({ userId: req.userId, action: 'create_event', targetId: String(event._id) });
    res.status(201).json(event);
  } catch (err) {
    next(err);
  }
});

router.put('/:id', async (req, res, next) => {
  try {
    const event = await Event.findOneAndUpdate(
      { _id: req.params.id, userId: req.userId },
      { $set: req.body },
      { new: true }
    );
    if (!event) return res.status(404).json({ error: 'Khong tim thay' });
    await redisService.invalidateEvents(req.userId);
    await cancelEventReminders(event);
    await scheduleEventReminders(event);
    await logActivity({ userId: req.userId, action: 'update_event', targetId: String(event._id) });
    res.json(event);
  } catch (err) {
    next(err);
  }
});

// Danh dau hoan thanh -> cong diem leaderboard Redis
router.patch('/:id/complete', async (req, res, next) => {
  try {
    const event = await Event.findOneAndUpdate(
      { _id: req.params.id, userId: req.userId },
      { $set: { status: 'done' } },
      { new: true }
    );
    if (!event) return res.status(404).json({ error: 'Khong tim thay' });
    await redisService.invalidateEvents(req.userId);
    const points = event.priority === 'high' ? 15 : event.priority === 'low' ? 5 : 10;
    await redisService.addProductivityPoints(req.userId, points);
    await logActivity({ userId: req.userId, action: 'complete_event', targetId: String(event._id), metadata: { points } });
    res.json({ event, points });
  } catch (err) {
    next(err);
  }
});

router.delete('/:id', async (req, res, next) => {
  try {
    const event = await Event.findOneAndDelete({ _id: req.params.id, userId: req.userId });
    if (!event) return res.status(404).json({ error: 'Khong tim thay' });
    await redisService.invalidateEvents(req.userId);
    await cancelEventReminders(event);
    await logActivity({ userId: req.userId, action: 'delete_event', targetId: String(event._id) });
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

export default router;
