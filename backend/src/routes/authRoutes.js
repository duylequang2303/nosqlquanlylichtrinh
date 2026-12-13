import { Router } from 'express';
import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import User from '../models/User.js';
import redisService from '../services/redisService.js';
import graphService from '../services/graphService.js';
import { logActivity, logLogin } from '../services/cassandraService.js';
import { requireAuth } from '../middleware/auth.js';
import { JWT_SECRET, OTP_RETURN_CODE } from '../config/auth.js';

const router = Router();

router.post('/register', async (req, res, next) => {
  try {
    const { username, email, password, fullName } = req.body;
    if (!username || !email || !password) {
      return res.status(400).json({ error: 'Thiếu tên đăng nhập, email hoặc mật khẩu' });
    }
    const exists = await User.findOne({ $or: [{ username }, { email }] });
    if (exists) return res.status(409).json({ error: 'Tên đăng nhập đã tồn tại' });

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
    const { username, password } = req.body || {};
    if (!username || !password) {
      return res.status(400).json({ error: 'Thiếu tên đăng nhập hoặc mật khẩu' });
    }
    const ip = req.ip || null;
    const device = (req.headers['user-agent'] || '').slice(0, 200) || null;
    const user = await User.findOne({ $or: [{ username }, { email: username }] });
    if (!user) {
      // Tai khoan khong ton tai: ghi vao phan vung 'unknown' de van co dau vet thu dang nhap
      await logLogin({ userId: 'unknown', ip, device, success: false });
      return res.status(401).json({ error: 'Sai tên đăng nhập hoặc mật khẩu' });
    }

    const ok = await bcrypt.compare(password, user.passwordHash);
    if (!ok) {
      await logLogin({ userId: String(user._id), ip, device, success: false });
      return res.status(401).json({ error: 'Sai tên đăng nhập hoặc mật khẩu' });
    }

    await logLogin({ userId: String(user._id), ip, device, success: true });

    const token = jwt.sign({ sub: String(user._id) }, JWT_SECRET, { expiresIn: '1d' });
    await redisService.setSession(token, String(user._id));
    // Dong bo node User sang Neo4j de cac thao tac do thi (so thich, goi y) co cho bam.
    await graphService.upsertUser({
      id: String(user._id),
      username: user.username,
      fullName: user.fullName,
    });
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
    const email = String(req.body?.email || '').trim();
    if (!email) return res.status(400).json({ error: 'Thiếu email' });
    const code = String(Math.floor(100000 + Math.random() * 900000));
    await redisService.setOtp(email, code, 300);
    // TODO: gui email that. Chua co kenh gui: chi in ma khi duoc bat tuong minh.
    if (OTP_RETURN_CODE) console.log(`[OTP] Ma cho ${email}: ${code} (het han sau 300 giay)`);
    const body = { ok: true };
    if (OTP_RETURN_CODE) body.devCode = code;
    res.json(body);
  } catch (err) {
    next(err);
  }
});

router.post('/otp/verify', async (req, res, next) => {
  try {
    const email = String(req.body?.email || '').trim();
    const code = String(req.body?.code || '').trim();
    if (!email || !code) return res.status(400).json({ error: 'Thiếu email hoặc mã OTP' });
    const ok = await redisService.verifyOtp(email, code);
    if (!ok) return res.status(400).json({ error: 'Mã OTP không đúng hoặc đã hết hạn' });
    await redisService.deleteOtp(email);
    res.json({ ok: true });
  } catch (err) {
    next(err);
  }
});

export default router;
