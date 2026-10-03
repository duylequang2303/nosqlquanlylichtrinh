import mongoose from 'mongoose';

const noteSchema = new mongoose.Schema(
  {
    userId: { type: String, required: true, index: true },
    eventId: { type: String, default: null, index: true },
    title: { type: String, default: '' },
    content: { type: String, default: '' },
    mood: { type: String, default: '' },
    tags: { type: [String], default: [], index: true },
    pinned: { type: Boolean, default: false },
    images: { type: [String], default: [] },
  },
  { timestamps: true }
);

noteSchema.index({ title: 'text', content: 'text' });

export default mongoose.model('Note', noteSchema);
