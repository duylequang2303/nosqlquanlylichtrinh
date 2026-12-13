import { Router } from 'express';
import mongoose from 'mongoose';
import Event from '../models/Event.js';
import redisService from '../services/redisService.js';
import graphService from '../services/graphService.js';
import { logActivity } from '../services/cassandraService.js';
import { scheduleEventReminders, cancelEventReminders } from '../services/reminderService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();
router.use(requireAuth);

// Ma sai dinh dang -> 400 thay vi de driver nem loi 500
router.param('id', (req, res, next, id) => {
  if (!mongoose.isValidObjectId(id)) {
    return res.status(400).json({ error: 'Mã sự kiện không hợp lệ' });
  }
  next();
});

// Chi cho phep client ghi cac truong nghiep vu. userId, _id, status, createdAt... do server quyet dinh.
const EVENT_FIELDS = [
  'title', 'description', 'location', 'startAt', 'endAt', 'allDay', 'categoryId',
  'tags', 'priority', 'recurrence', 'reminders', 'checklist', 'attachments',
];

function pickEventFields(body = {}) {
  const out = {};
  for (const key of EVENT_FIELDS) {
    if (body[key] !== undefined) out[key] = body[key];
  }
  return out;
}

// Lan lap ke tiep cua su kien dinh ky (neu con trong han 'until')
function nextStartAt(event) {
  const rule = event.recurrence?.rule;
  if (!rule || rule === 'none') return null;
  const next = new Date(event.startAt);
  if (rule === 'daily') next.setDate(next.getDate() + 1);
  else if (rule === 'weekly') next.setDate(next.getDate() + 7);
  else if (rule === 'monthly') next.setMonth(next.getMonth() + 1);
  else return null;
  const until = event.recurrence?.until ? new Date(event.recurrence.until) : null;
  if (until && next > until) return null;
  return next;
}

// Khi hoan thanh su kien lap lai: tao lan ke tiep de nguoi dung khong phai nhap lai
async function createNextOccurrence(event) {
  const startAt = nextStartAt(event);
  if (!startAt) return null;
  const duration = new Date(event.endAt).getTime() - new Date(event.startAt).getTime();
  const next = await Event.create({
    userId: event.userId,
    title: event.title,
    description: event.description,
    location: event.location,
    tags: event.tags,
    categoryId: event.categoryId,
    priority: event.priority,
    startAt,
    endAt: new Date(startAt.getTime() + Math.max(duration, 0)),
    recurrence: { rule: event.recurrence.rule, until: event.recurrence.until },
    reminders: (event.reminders || []).map((r) => ({ minutesBefore: r.minutesBefore, channel: r.channel })),
  });
  await redisService.invalidateEvents(event.userId);
  await scheduleEventReminders(next);
  try {
    await graphService.upsertEvent({
      id: String(next._id),
      userId: next.userId,
      title: next.title,
      startAt: next.startAt,
    });
    for (const tag of next.tags || []) {
      await graphService.upsertTag(tag);
      await graphService.linkEventTag(String(next._id), tag);
    }
  } catch (graphErr) {
    console.warn('[SYNC] Neo4j next_occurrence', String(next._id), graphErr.message);
  }
  await logActivity({
    userId: event.userId,
    action: 'create_event',
    targetId: String(next._id),
    metadata: { recurringFrom: String(event._id) },
  });
  return next;
}

const ALLOWED_SORTS = new Set(['startAt', 'endAt', 'createdAt', 'priority', 'title']);

function invalidDateMessage(data, requireRange = false) {
  for (const [key, label] of [['startAt', 'Thời gian bắt đầu'], ['endAt', 'Thời gian kết thúc']]) {
    if (data[key] !== undefined && Number.isNaN(new Date(data[key]).getTime())) {
      return `${label} không hợp lệ`;
    }
  }
  if (requireRange && (!data.startAt || !data.endAt)) {
    return 'Thiếu thời gian bắt đầu hoặc kết thúc';
  }
  if (data.startAt !== undefined && data.endAt !== undefined) {
    if (new Date(data.endAt).getTime() < new Date(data.startAt).getTime()) {
      return 'Thời gian kết thúc phải sau thời gian bắt đầu';
    }
  }
  return null;
}

// Danh sach + loc/tim kiem/sap xep + cache Redis
router.get('/', async (req, res, next) => {
  try {
    const { from, to, status, tag, q, sort = 'startAt' } = req.query;
    const sortField = ALLOWED_SORTS.has(String(sort)) ? String(sort) : 'startAt';
    const filter = { userId: req.userId };
    if (from || to) {
      filter.startAt = {};
      if (from) filter.startAt.$gte = new Date(from);
      if (to) filter.startAt.$lte = new Date(to);
    }
    if (status) filter.status = status;
    if (tag) filter.tags = tag;
    if (q) filter.$text = { $search: q };

    const useCache = !from && !to && !q && !status && !tag && sortField === 'startAt';
    if (useCache) {
      const cached = await redisService.getCachedEvents(req.userId);
      if (cached) return res.json({ source: 'redis-cache', items: cached });
    }

    const items = await Event.find(filter).sort({ [sortField]: 1 }).limit(200).lean();
    if (useCache) await redisService.cacheEvents(req.userId, items, 120);

    // Khong ghi nhat ky cho thao tac doc: log chi danh cho hanh dong ghi (P0.7)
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
    if (!event) return res.status(404).json({ error: 'Không tìm thấy sự kiện' });
    res.json(event);
  } catch (err) {
    next(err);
  }
});

router.post('/', async (req, res, next) => {
  try {
    const data = pickEventFields(req.body);
    if (!String(data.title || '').trim()) {
      return res.status(400).json({ error: 'Thiếu tiêu đề sự kiện' });
    }
    const dateError = invalidDateMessage(data, true);
    if (dateError) return res.status(400).json({ error: dateError });

    const event = await Event.create({ ...data, userId: req.userId });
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
    // Doc ban ghi CU truoc khi update de biet nhung nhac nho nao can huy (tranh mo coi trong sorted set)
    const before = await Event.findOne({ _id: req.params.id, userId: req.userId });
    if (!before) return res.status(404).json({ error: 'Không tìm thấy sự kiện' });

    const data = pickEventFields(req.body);
    const dateError = invalidDateMessage(data);
    if (dateError) return res.status(400).json({ error: dateError });

    const event = await Event.findByIdAndUpdate(
      before._id,
      { $set: data },
      { new: true, runValidators: true }
    );
    // Bi xoa boi request khac trong luc dang cap nhat
    if (!event) return res.status(404).json({ error: 'Không tìm thấy sự kiện' });
    await redisService.invalidateEvents(req.userId);
    // Chi huy nhac cu sau khi ban ghi da cap nhat hop le: neu update loi (400/500) thi
    // hang doi giu nguyen, khong mat nhac cua su kien chua bi sua.
    await cancelEventReminders(before);
    await scheduleEventReminders(event);

    // Dong bo Neo4j: cap nhat thuoc tinh node va relink TAGGED_WITH theo tag moi (P0.4).
    // Loi Neo4j khong duoc chan thao tac chinh da ghi xong o MongoDB (P0.7).
    try {
      await graphService.upsertEvent({
        id: String(event._id),
        userId: event.userId,
        title: event.title,
        startAt: event.startAt,
      });
      await graphService.replaceEventTags(String(event._id), event.tags || []);
    } catch (graphErr) {
      console.warn('[SYNC] Neo4j update_event', String(event._id), graphErr.message);
    }

    await logActivity({ userId: req.userId, action: 'update_event', targetId: String(event._id) });
    res.json(event);
  } catch (err) {
    next(err);
  }
});

// Danh dau hoan thanh -> cong diem leaderboard Redis
router.patch('/:id/complete', async (req, res, next) => {
  try {
    // Chi cong diem khi co chuyen trang thai that (idempotent)
    const event = await Event.findOneAndUpdate(
      { _id: req.params.id, userId: req.userId, status: { $ne: 'done' } },
      { $set: { status: 'done' } },
      { new: true }
    );
    if (!event) {
      const existing = await Event.findOne({ _id: req.params.id, userId: req.userId });
      if (!existing) return res.status(404).json({ error: 'Không tìm thấy sự kiện' });
      return res.json({ event: existing, points: 0, alreadyDone: true });
    }
    await redisService.invalidateEvents(req.userId);
    await cancelEventReminders(event);
    const points = event.priority === 'high' ? 15 : event.priority === 'low' ? 5 : 10;
    await redisService.addProductivityPoints(req.userId, points);
    await logActivity({ userId: req.userId, action: 'complete_event', targetId: String(event._id), metadata: { points } });
    const nextEvent = await createNextOccurrence(event);
    res.json({ event, points, nextEvent: nextEvent ? { _id: String(nextEvent._id), startAt: nextEvent.startAt } : null });
  } catch (err) {
    next(err);
  }
});

router.delete('/:id', async (req, res, next) => {
  try {
    const event = await Event.findOneAndDelete({ _id: req.params.id, userId: req.userId });
    if (!event) return res.status(404).json({ error: 'Không tìm thấy sự kiện' });
    await redisService.invalidateEvents(req.userId);
    await cancelEventReminders(event);

    // Xoa node Event trong Neo4j de trang Goi y khong tra ve su kien "ma" (P0.4)
    try {
      await graphService.deleteEvent(String(event._id));
    } catch (graphErr) {
      console.warn('[SYNC] Neo4j delete_event', String(event._id), graphErr.message);
    }

    await logActivity({ userId: req.userId, action: 'delete_event', targetId: String(event._id) });
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

export default router;
