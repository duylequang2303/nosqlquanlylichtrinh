import { Router } from 'express';
import mongoose from 'mongoose';
import User from '../models/User.js';
import redisService from '../services/redisService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();

// Diem nang suat cua chinh nguoi dang dang nhap (Redis sorted set, khong xep hang)
router.get('/me', requireAuth, async (req, res, next) => {
  try {
    const points = await redisService.getPoints(req.userId);
    let user = null;
    if (mongoose.Types.ObjectId.isValid(req.userId)) {
      user = await User.findById(req.userId).select('username fullName').lean();
    }
    res.json({
      userId: req.userId,
      username: user?.username || null,
      displayName: user ? user.fullName || user.username : null,
      points,
    });
  } catch (err) {
    next(err);
  }
});

export default router;
