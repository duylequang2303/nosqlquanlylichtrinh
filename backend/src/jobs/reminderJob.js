import cron from 'node-cron';
import { processDueReminders } from '../services/reminderService.js';

export function startReminderJob() {
  // Chay moi phut
  cron.schedule('* * * * *', async () => {
    try {
      const result = await processDueReminders(new Date());
      if (result.processed > 0) {
        console.log(`[CRON] Da xu ly ${result.processed} nhac nho`);
      }
    } catch (err) {
      console.error('[CRON] Loi xu ly nhac nho:', err.message);
    }
  });
  console.log('[CRON] Reminder job da khoi dong (moi phut)');
}
