// Tao dung 15 index cua MongoDB (3 index _id_ mac dinh + 12 index ben duoi).
// Chay: docker exec -i sr_mongodb mongosh schedule_reminder < scripts/mongo-indexes.js
const db = db.getSiblingDB('schedule_reminder');

db.users.createIndex({ username: 1 }, { unique: true, name: 'username_1' });
db.users.createIndex({ email: 1 }, { unique: true, name: 'email_1' });

db.events.createIndex({ userId: 1 }, { name: 'userId_1' });
db.events.createIndex({ startAt: 1 }, { name: 'startAt_1' });
db.events.createIndex({ categoryId: 1 }, { name: 'categoryId_1' });
db.events.createIndex({ tags: 1 }, { name: 'tags_1' });
db.events.createIndex({ userId: 1, startAt: 1 }, { name: 'userId_1_startAt_1' });
db.events.createIndex({ title: 'text', description: 'text' }, { name: 'title_text_description_text' });

db.notes.createIndex({ userId: 1 }, { name: 'userId_1' });
db.notes.createIndex({ eventId: 1 }, { name: 'eventId_1' });
db.notes.createIndex({ tags: 1 }, { name: 'tags_1' });
db.notes.createIndex({ title: 'text', content: 'text' }, { name: 'title_text_content_text' });

print('MongoDB: da tao 12 index nghiep vu (tong 15 index voi _id_).');
