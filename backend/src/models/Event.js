import mongoose from 'mongoose';

const reminderSchema = new mongoose.Schema(
  {
    minutesBefore: { type: Number, required: true },
    channel: { type: String, enum: ['push', 'email', 'sms'], default: 'push' },
    sent: { type: Boolean, default: false },
    sentAt: { type: Date, default: null },
  },
  { _id: false }
);

const eventSchema = new mongoose.Schema(
  {
    userId: { type: String, required: true, index: true },
    title: { type: String, required: true },
    description: { type: String, default: '' },
    location: { type: String, default: '' },
    startAt: { type: Date, required: true, index: true },
    endAt: { type: Date, required: true },
    allDay: { type: Boolean, default: false },
    categoryId: { type: String, default: null, index: true },
    tags: { type: [String], default: [], index: true },
    priority: { type: String, enum: ['low', 'medium', 'high'], default: 'medium' },
    status: { type: String, enum: ['pending', 'done', 'cancelled'], default: 'pending' },
    recurrence: {
      rule: { type: String, enum: ['none', 'daily', 'weekly', 'monthly'], default: 'none' },
      until: { type: Date, default: null },
    },
    reminders: { type: [reminderSchema], default: [] },
    checklist: {
      type: [{ text: String, done: { type: Boolean, default: false } }],
      default: [],
    },
    attachments: { type: [String], default: [] },
  },
  { timestamps: true }
);

eventSchema.index({ userId: 1, startAt: 1 });
eventSchema.index({ title: 'text', description: 'text' });

export default mongoose.model('Event', eventSchema);
