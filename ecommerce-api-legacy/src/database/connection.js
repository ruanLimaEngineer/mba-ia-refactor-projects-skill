const sqlite3 = require('sqlite3');
const passwordService = require('../services/passwordService');

class Database {
  constructor(filename) {
    this.raw = new sqlite3.Database(filename);
    this.queue = Promise.resolve(); // serializa transações na única conexão
  }

  run(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.run(sql, params, function onRun(err) {
        if (err) return reject(err);
        resolve({ lastID: this.lastID, changes: this.changes });
      });
    });
  }

  get(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
  }

  all(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
  }

  // Executa fn dentro de BEGIN/COMMIT, com ROLLBACK em falha; transações nunca se intercalam.
  transaction(fn) {
    const result = this.queue.then(async () => {
      await this.run('BEGIN');
      try {
        const value = await fn(this);
        await this.run('COMMIT');
        return value;
      } catch (err) {
        await this.run('ROLLBACK');
        throw err;
      }
    });
    this.queue = result.catch(() => {});
    return result;
  }
}

async function initDb(db) {
  await db.run('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)');
  await db.run('CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)');
  await db.run('CREATE TABLE enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)');
  await db.run('CREATE TABLE payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)');
  await db.run('CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)');

  await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
    ['Leonan', 'leonan@fullcycle.com.br', passwordService.hash('123')]);
  await db.run("INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)");
  await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
  await db.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID')");
}

module.exports = { Database, initDb };
