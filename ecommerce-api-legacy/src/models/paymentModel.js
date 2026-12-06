class PaymentModel {
  constructor(db) {
    this.db = db;
  }

  async create(enrollmentId, amount, status, db = this.db) {
    const { lastID } = await db.run(
      'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
      [enrollmentId, amount, status],
    );
    return lastID;
  }
}

module.exports = PaymentModel;
