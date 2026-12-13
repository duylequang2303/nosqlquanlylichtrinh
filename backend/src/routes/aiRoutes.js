import { Router } from 'express';
import Event from '../models/Event.js';
import Note from '../models/Note.js';
import { requireAuth } from '../middleware/auth.js';

const router = Router();
router.use(requireAuth);

const BASE_URL = (process.env.AI_BASE_URL || 'https://tokenharbor.ai/v1').replace(/\/+$/, '');
const MODEL = process.env.AI_MODEL || 'deepseek-v4.1-flash:free';
const API_KEY = process.env.AI_API_KEY || '';
const TIMEOUT_MS = 30000;

const SYSTEM_PROMPT = [
  'Bạn là trợ lý lập lịch cá nhân, trả lời bằng tiếng Việt.',
  'Dựa vào các việc và ghi chú của người dùng, đề xuất đúng 3 việc nên thêm vào lịch.',
  'Mỗi việc viết trên một dòng theo mẫu: "- Tiêu đề — dd/MM/yyyy HH:mm — lý do ngắn".',
  'Lý do không quá 12 từ. Không dùng Markdown, không thêm lời mở đầu.',
  'Không đề xuất lại đúng tiêu đề đã có trong danh sách việc.',
  'Chỉ chọn thời điểm sau thời điểm hiện tại.',
  'Ưu tiên việc sát ngày hôm nay và các nhãn người dùng đã dùng.',
].join('\n');

// Doc cau tra loi dang "- Tieu de — dd/MM/yyyy HH:mm — ly do" thanh du lieu de bam them vao lich
function parseSuggestions(text) {
  const items = [];
  for (const raw of String(text).split('\n')) {
    const line = raw.trim().replace(/^[-*•]\s*/, '');
    if (!line) continue;
    const m = line.match(
      /^(.+?)\s+[—–]\s+(\d{1,2})\/(\d{1,2})\/(\d{4})\s+(\d{1,2}):(\d{2})\s*(?:[—–]\s*(.*))?$/
    );
    if (!m) continue;
    const [, title, d, mo, y, h, mi, reason = ''] = m;
    const startAt = new Date(Number(y), Number(mo) - 1, Number(d), Number(h), Number(mi));
    if (Number.isNaN(startAt.getTime()) || startAt.getTime() <= Date.now()) continue;
    // AI co the ghi nhan dang [hoc-tap] trong ly do: tach ra thanh tag cua su kien
    const tags = (reason.match(/\[([^\]]+)\]/g) || [])
      .flatMap((m) => m.slice(1, -1).split(/[,;]/))
      .map((t) => t.trim().replace(/^#/, ''))
      .filter(Boolean);
    items.push({
      title: title.trim(),
      startAt: startAt.toISOString(),
      reason: reason.replace(/\[[^\]]*\]/g, '').trim(),
      tags,
    });
  }
  return items.slice(0, 5);
}

function listEvents(events) {
  if (events.length === 0) return '(chưa có việc nào)';
  return events
    .map((e) => {
      const tags = (e.tags || []).length ? ` [${e.tags.join(', ')}]` : '';
      return `- ${e.title} | ${new Date(e.startAt).toLocaleString('vi-VN')} | ${e.priority}${tags}`;
    })
    .join('\n');
}

router.post('/suggestions', async (req, res) => {
  if (!API_KEY) {
    return res.status(503).json({ error: 'Chưa cấu hình AI trên máy chủ' });
  }

  try {
    const now = new Date();
    const [events, notes] = await Promise.all([
      Event.find({ userId: req.userId, status: { $ne: 'done' } })
        .sort({ startAt: 1 })
        .limit(20)
        .lean(),
      Note.find({ userId: req.userId }).sort({ createdAt: -1 }).limit(8).lean(),
    ]);

    const noteLines = notes.length
      ? notes.map((n) => `- ${n.title || '(không tiêu đề)'}: ${(n.content || '').slice(0, 120)}`).join('\n')
      : '(chưa có ghi chú)';

    const userPrompt = [
      `Hôm nay: ${now.toLocaleString('vi-VN')}`,
      '',
      'Việc đang mở:',
      listEvents(events),
      '',
      'Ghi chú gần đây:',
      noteLines,
    ].join('\n');

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    let response;
    try {
      response = await fetch(`${BASE_URL}/chat/completions`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${API_KEY}`,
        },
        body: JSON.stringify({
          model: MODEL,
          messages: [
            { role: 'system', content: SYSTEM_PROMPT },
            { role: 'user', content: userPrompt },
          ],
          temperature: 0.6,
          max_tokens: 400,
          stream: false,
        }),
        signal: controller.signal,
      });
    } finally {
      clearTimeout(timer);
    }

    if (!response.ok) {
      if (response.status === 429) {
        return res.status(502).json({ error: 'AI đang bận, thử lại sau ít phút' });
      }
      return res.status(502).json({ error: `Dịch vụ AI lỗi (${response.status})` });
    }

    const body = await response.json();
    const text = (body?.choices?.[0]?.message?.content || '').trim();
    if (!text) return res.status(502).json({ error: 'AI trả lời rỗng, thử lại' });

    res.json({ text, items: parseSuggestions(text), model: MODEL });
  } catch (err) {
    if (err.name === 'AbortError') {
      return res.status(504).json({ error: 'AI phản hồi quá lâu, thử lại' });
    }
    console.error('[AI] suggestion error:', err.message);
    res.status(502).json({ error: 'Không gọi được AI, thử lại sau' });
  }
});

export default router;
