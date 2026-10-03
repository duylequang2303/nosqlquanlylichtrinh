import { Router } from 'express';
import Note from '../models/Note.js';
import { logActivity } from '../services/cassandraService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();
router.use(requireAuth);

router.get('/', async (req, res, next) => {
  try {
    const { q, tag, eventId } = req.query;
    const filter = { userId: req.userId };
    if (tag) filter.tags = tag;
    if (eventId) filter.eventId = eventId;
    if (q) filter.$text = { $search: q };
    const items = await Note.find(filter).sort({ pinned: -1, createdAt: -1 }).limit(200);
    res.json(items);
  } catch (err) {
    next(err);
  }
});

router.post('/', async (req, res, next) => {
  try {
    const note = await Note.create({ ...req.body, userId: req.userId });
    await logActivity({ userId: req.userId, action: 'create_note', targetId: String(note._id) });
    res.status(201).json(note);
  } catch (err) {
    next(err);
  }
});

router.put('/:id', async (req, res, next) => {
  try {
    const note = await Note.findOneAndUpdate(
      { _id: req.params.id, userId: req.userId },
      { $set: req.body },
      { new: true }
    );
    if (!note) return res.status(404).json({ error: 'Khong tim thay' });
    res.json(note);
  } catch (err) {
    next(err);
  }
});

router.delete('/:id', async (req, res, next) => {
  try {
    const note = await Note.findOneAndDelete({ _id: req.params.id, userId: req.userId });
    if (!note) return res.status(404).json({ error: 'Khong tim thay' });
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

export default router;
