import jwt from 'jsonwebtoken';
import redisService from '../services/redisService.js';
import { JWT_SECRET, JWT_VERIFY } from '../config/auth.js';

// Hai lop: (1) token phai co chu ky hop le va chua het han; (2) phien phai con trong Redis,
// nen token da logout (bi xoa khoi Redis) van bi chan du chu ky con dung.
function verifySignature(token) {
  if (!JWT_VERIFY) return;
  let payload;
  try {
    payload = jwt.verify(token, JWT_SECRET);
  } catch (err) {
    const expired = err.name === 'TokenExpiredError';
    const error = new Error(expired ? 'Phiên đăng nhập đã hết hạn' : 'Token không hợp lệ');
    error.status = 401;
    throw error;
  }
  const claim = String(payload.sub || '');
  if (!claim) {
    const error = new Error('Token không hợp lệ');
    error.status = 401;
    throw error;
  }
  return claim;
}

export async function requireAuth(req, res, next) {
  try {
    const header = req.headers.authorization || '';
    const token = header.startsWith('Bearer ') ? header.slice(7) : null;
    if (!token) return res.status(401).json({ error: 'Thiếu token' });

    const claim = verifySignature(token);
    const userId = await redisService.getSession(token);
    if (!userId) return res.status(401).json({ error: 'Phiên đăng nhập không hợp lệ hoặc đã hết hạn' });
    if (claim && claim !== userId) {
      return res.status(401).json({ error: 'Token không khớp phiên đăng nhập' });
    }

    req.userId = userId;
    req.token = token;
    next();
  } catch (err) {
    if (err.status === 401) return res.status(401).json({ error: err.message });
    next(err);
  }
}

export default requireAuth;
