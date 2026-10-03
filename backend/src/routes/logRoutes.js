import { Router } from 'express';
import { getActivityHistory, getActivityByAction, getDailyCounts } from '../services/cassandraService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();
router.use(requireAuth);

function currentYearMonth() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
}

// Lich su hoat dong theo user + thang
router.get('/history', async (req, res, next) => {
  try {
    const ym = req.query.month || currentYearMonth();
    const limit = Number(req.query.limit) || 50;
    const rows = await getActivityHistory(req.userId, ym, limit);
    res.json(rows);
  } catch (err) {
    next(err);
  }
});

// Loc theo loai hanh dong
router.get('/history/:action', async (req, res, next) => {
  try {
    const ym = req.query.month || currentYearMonth();
    const limit = Number(req.query.limit) || 50;
    const rows = await getActivityByAction(req.userId, ym, req.params.action, limit);
    res.json(rows);
  } catch (err) {
    next(err);
  }
});

// Thong ke theo ngay
router.get('/daily-stats', async (req, res, next) => {
  try {
    const ym = req.query.month || currentYearMonth();
    const rows = await getDailyCounts(req.userId, ym);
    res.json(rows);
  } catch (err) {
    next(err);
  }
});

export default router;
