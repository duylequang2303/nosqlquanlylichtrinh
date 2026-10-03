import mongoose from 'mongoose';

const userSchema = new mongoose.Schema(
  {
    username: { type: String, required: true, unique: true, index: true },
    email: { type: String, required: true, unique: true, index: true },
    passwordHash: { type: String, required: true },
    fullName: { type: String, default: '' },
    avatarUrl: { type: String, default: '' },
    timezone: { type: String, default: 'Asia/Ho_Chi_Minh' },
    settings: {
      theme: { type: String, enum: ['light', 'dark'], default: 'light' },
      reminderChannels: { type: [String], default: ['push'] },
      dailyDigest: { type: Boolean, default: true },
    },
    tags: { type: [String], default: [] },
  },
  { timestamps: true }
);

export default mongoose.model('User', userSchema);
