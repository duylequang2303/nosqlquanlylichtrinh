import { Router } from 'express';
import redisService from '../services/redisService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();

// Leaderboard cong khai (khong can dang nhap)
router.get('/', async (req, res, next) => {
  try {
    const top = Number(req.query.top) || 10;
    res.json(await redisService.getLeaderboard(top));
  } catch (err) {
    next(err);
  }
});

// Diem ca nhan
router.get('/me', requireAuth, async (req, res, next) => {
  try {
    const board = await redisService.getLeaderboard(1000);
    const mine = board.find((b) => b.userId === req.userId);
    res.json({ userId: req.userId, points: mine ? mine.points : 0 });
  } catch (err) {
    next(err);
  }
});

export default router;
