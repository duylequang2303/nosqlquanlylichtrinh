import { Router } from 'express';
import Event from '../models/Event.js';
import graphService from '../services/graphService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();
router.use(requireAuth);

// Nhan pho bien (de goi y so thich nhanh)
router.get('/tags', async (req, res, next) => {
  try {
    const limit = Math.min(Number(req.query.limit) || 12, 30);
    const rows = await Event.aggregate([
      { $unwind: '$tags' },
      { $match: { tags: { $type: 'string', $ne: '' } } },
      { $group: { _id: '$tags', count: { $sum: 1 } } },
      { $sort: { count: -1, _id: 1 } },
      { $limit: limit },
    ]);
    res.json(rows.map((r) => ({ tag: r._id, count: r.count })));
  } catch (err) {
    next(err);
  }
});

// Goi y su kien theo so thich
router.get('/suggest-events', async (req, res, next) => {
  try {
    const limit = Number(req.query.limit) || 10;
    const data = await graphService.suggestEvents(req.userId, limit);
    res.json(data);
  } catch (err) {
    next(err);
  }
});

// Nguoi dung tuong tu
router.get('/similar-users', async (req, res, next) => {
  try {
    const limit = Number(req.query.limit) || 10;
    const data = await graphService.similarUsers(req.userId, limit);
    res.json(data);
  } catch (err) {
    next(err);
  }
});

// Su kien lien quan
router.get('/related-events/:eventId', async (req, res, next) => {
  try {
    const limit = Number(req.query.limit) || 10;
    const data = await graphService.relatedEvents(req.params.eventId, limit);
    res.json(data);
  } catch (err) {
    next(err);
  }
});

// Danh dau quan tam tag
router.post('/interest', async (req, res, next) => {
  try {
    await graphService.interestedIn(req.userId, req.body.tag);
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

// Theo doi user khac
router.post('/follow/:userId', async (req, res, next) => {
  try {
    await graphService.follow(req.userId, req.params.userId);
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

// Tim duong ket noi
router.get('/connection/:userId', async (req, res, next) => {
  try {
    const data = await graphService.findConnection(req.userId, req.params.userId);
    res.json(data);
  } catch (err) {
    next(err);
  }
});

export default router;
