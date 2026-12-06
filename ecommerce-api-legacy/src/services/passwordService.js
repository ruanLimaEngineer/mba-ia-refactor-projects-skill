const crypto = require('crypto');

const KEY_LENGTH = 64;

function hash(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = crypto.scryptSync(password, salt, KEY_LENGTH).toString('hex');
  return `${salt}:${derived}`;
}

function verify(password, stored) {
  const [salt, expected] = String(stored).split(':');
  if (!salt || !expected) return false;
  const derived = crypto.scryptSync(password, salt, KEY_LENGTH);
  const expectedBuffer = Buffer.from(expected, 'hex');
  return expectedBuffer.length === derived.length && crypto.timingSafeEqual(expectedBuffer, derived);
}

// Usuário criado no checkout sem senha informada recebe uma senha aleatória (inutilizável até redefinição).
function randomPassword() {
  return crypto.randomBytes(24).toString('hex');
}

module.exports = { hash, verify, randomPassword };
