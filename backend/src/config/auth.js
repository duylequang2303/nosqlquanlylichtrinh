import 'dotenv/config';

// JWT_SECRET bat buoc tu env: khong fallback ngam. File .env.example moi clone co san
// gia tri mau change-me-in-production; dung nguyen gia tri do cung khong duoc chap nhan
// vi bat ky ai doc repo cung ky duoc token.
const PLACEHOLDER_SECRETS = new Set(['change-me-in-production', 'dev-secret', 'secret']);

function loadJwtSecret() {
  const value = String(process.env.JWT_SECRET || '').trim();
  if (!value) {
    throw new Error('Thiếu JWT_SECRET trong biến môi trường (xem backend/.env.example)');
  }
  if (PLACEHOLDER_SECRETS.has(value)) {
    throw new Error('JWT_SECRET đang dùng giá trị mẫu công khai, hãy đổi sang chuỗi bí mật riêng');
  }
  return value;
}

export const JWT_SECRET = loadJwtSecret();

// Khong dat JWT_VERIFY=0 duoc: o production chu ky luon duoc kiem tra
export const JWT_VERIFY = process.env.NODE_ENV === 'production'
  ? true
  : process.env.JWT_VERIFY !== '0';

// Ma OTP chi tra ve response khi bat tuong minh va khong o production.
export const OTP_RETURN_CODE = process.env.OTP_RETURN_CODE === '1' && process.env.NODE_ENV !== 'production';
