import redisService from '../services/redisService.js';

export async function requireAuth(req, res, next) {
  try {
    const header = req.headers.authorization || '';
    const token = header.startsWith('Bearer ') ? header.slice(7) : null;
    if (!token) return res.status(401).json({ error: 'Thieu token' });

    const userId = await redisService.getSession(token);
    if (!userId) return res.status(401).json({ error: 'Token khong hop le hoac het han' });

    req.userId = userId;
    req.token = token;
    next();
  } catch (err) {
    next(err);
  }
}

export default requireAuth;
