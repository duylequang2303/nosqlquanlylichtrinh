import { Router } from 'express';
import mongoose from 'mongoose';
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
    if (!mongoose.isValidObjectId(req.params.eventId)) {
      return res.status(400).json({ error: 'Mã sự kiện không hợp lệ' });
    }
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
    const tag = String(req.body?.tag || '').trim();
    if (!tag) return res.status(400).json({ error: 'Thiếu nhãn quan tâm' });
    await graphService.interestedIn(req.userId, tag);
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

// Theo doi user khac
router.post('/follow/:userId', async (req, res, next) => {
  try {
    const targetId = req.params.userId;
    if (!mongoose.isValidObjectId(targetId)) {
      return res.status(400).json({ error: 'Mã người dùng không hợp lệ' });
    }
    if (targetId === req.userId) {
      return res.status(400).json({ error: 'Không thể tự theo dõi chính mình' });
    }
    await graphService.follow(req.userId, targetId);
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

// Tim duong ket noi
router.get('/connection/:userId', async (req, res, next) => {
  try {
    if (!mongoose.isValidObjectId(req.params.userId)) {
      return res.status(400).json({ error: 'Mã người dùng không hợp lệ' });
    }
    const data = await graphService.findConnection(req.userId, req.params.userId);
    res.json(data);
  } catch (err) {
    next(err);
  }
});

export default router;
