import mongoose from 'mongoose';

export async function connectMongo() {
  const uri = process.env.MONGO_URI || 'mongodb://localhost:27017/schedule_reminder';
  mongoose.set('strictQuery', true);
  await mongoose.connect(uri, { serverSelectionTimeoutMS: 5000 });
  console.log('[MongoDB] connected:', mongoose.connection.name);
  return mongoose.connection;
}

export default connectMongo;
