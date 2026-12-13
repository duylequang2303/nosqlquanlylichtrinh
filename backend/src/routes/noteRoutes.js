import { Router } from 'express';
import mongoose from 'mongoose';
import Note from '../models/Note.js';
import Event from '../models/Event.js';
import { logActivity } from '../services/cassandraService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();
router.use(requireAuth);

// Ma sai dinh dang -> 400 thay vi de driver nem loi 500
router.param('id', (req, res, next, id) => {
  if (!mongoose.isValidObjectId(id)) {
    return res.status(400).json({ error: 'Mã ghi chú không hợp lệ' });
  }
  next();
});

// Chi cho phep client ghi cac truong nghiep vu; userId do server gan.
const NOTE_FIELDS = ['eventId', 'title', 'content', 'mood', 'tags', 'pinned', 'images'];

function pickNoteFields(body = {}) {
  const out = {};
  for (const key of NOTE_FIELDS) {
    if (body[key] !== undefined) out[key] = body[key];
  }
  return out;
}

router.get('/', async (req, res, next) => {
  try {
    const { q, tag, eventId } = req.query;
    const filter = { userId: req.userId };
    if (tag) filter.tags = tag;
    if (eventId) {
      // Loc theo su kien chi trong pham vi cua chinh nguoi dung: id cua nguoi khac
      // tra ve danh sach rong thay vi lo viec su kien do co ton tai. Ma sai dinh dang
      // cung coi la khong thuoc nguoi dung (khong de Mongoose nem CastError 500).
      const owned = mongoose.isValidObjectId(eventId)
        && await Event.exists({ _id: eventId, userId: req.userId });
      if (!owned) return res.json([]);
      filter.eventId = eventId;
    }
    if (q) filter.$text = { $search: q };
    const items = await Note.find(filter).sort({ pinned: -1, createdAt: -1 }).limit(200);
    res.json(items);
  } catch (err) {
    next(err);
  }
});

router.post('/', async (req, res, next) => {
  try {
    const note = await Note.create({ ...pickNoteFields(req.body), userId: req.userId });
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
      { $set: pickNoteFields(req.body) },
      { new: true, runValidators: true }
    );
    if (!note) return res.status(404).json({ error: 'Không tìm thấy ghi chú' });
    await logActivity({ userId: req.userId, action: 'update_note', targetId: String(note._id) });
    res.json(note);
  } catch (err) {
    next(err);
  }
});

router.delete('/:id', async (req, res, next) => {
  try {
    const note = await Note.findOneAndDelete({ _id: req.params.id, userId: req.userId });
    if (!note) return res.status(404).json({ error: 'Không tìm thấy ghi chú' });
    await logActivity({ userId: req.userId, action: 'delete_note', targetId: String(note._id) });
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

export default router;
