import { Router } from 'express';
import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import User from '../models/User.js';
import redisService from '../services/redisService.js';
import graphService from '../services/graphService.js';
import { logActivity } from '../services/cassandraService.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();
const JWT_SECRET = process.env.JWT_SECRET || 'dev-secret';

router.post('/register', async (req, res, next) => {
  try {
    const { username, email, password, fullName } = req.body;
    if (!username || !email || !password) {
      return res.status(400).json({ error: 'Thieu username/email/password' });
    }
    const exists = await User.findOne({ $or: [{ username }, { email }] });
    if (exists) return res.status(409).json({ error: 'User da ton tai' });

    const passwordHash = await bcrypt.hash(password, 10);
    const user = await User.create({ username, email, passwordHash, fullName });
    await graphService.upsertUser({
      id: String(user._id),
      username: user.username,
      fullName: user.fullName,
    });
    await logActivity({ userId: String(user._id), action: 'register', metadata: { email } });

    res.status(201).json({ id: user._id, username: user.username, email: user.email });
  } catch (err) {
    next(err);
  }
});

router.post('/login', async (req, res, next) => {
  try {
    const { username, password } = req.body;
    const user = await User.findOne({ $or: [{ username }, { email: username }] });
    if (!user) return res.status(401).json({ error: 'Sai thong tin dang nhap' });

    const ok = await bcrypt.compare(password, user.passwordHash);
    if (!ok) return res.status(401).json({ error: 'Sai thong tin dang nhap' });

    const token = jwt.sign({ sub: String(user._id) }, JWT_SECRET, { expiresIn: '1d' });
    await redisService.setSession(token, String(user._id));
    await logActivity({ userId: String(user._id), action: 'login' });

    res.json({ token, user: { id: user._id, username: user.username, fullName: user.fullName } });
  } catch (err) {
    next(err);
  }
});

router.post('/logout', requireAuth, async (req, res, next) => {
  try {
    await redisService.destroySession(req.token);
    await logActivity({ userId: req.userId, action: 'logout' });
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

router.get('/me', requireAuth, async (req, res, next) => {
  try {
    const user = await User.findById(req.userId).select('-passwordHash');
    res.json(user);
  } catch (err) {
    next(err);
  }
});

// ---- OTP (Redis TTL) ----
router.post('/otp/request', async (req, res, next) => {
  try {
    const { email } = req.body;
    const code = String(Math.floor(100000 + Math.random() * 900000));
    await redisService.setOtp(email, code, 300);
    // TODO: gui email that. Tra ve de demo.
    res.json({ ok: true, devCode: code });
  } catch (err) {
    next(err);
  }
});

router.post('/otp/verify', async (req, res, next) => {
  try {
    const { email, code } = req.body;
    const ok = await redisService.verifyOtp(email, code);
    if (!ok) return res.status(400).json({ error: 'OTP sai hoac het han' });
    await redisService.deleteOtp(email);
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

export default router;
