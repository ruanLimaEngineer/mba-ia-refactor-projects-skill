class ReportModel {
  constructor(db) {
    this.db = db;
  }

  // Uma única consulta com JOIN no lugar de uma query por curso/matrícula/usuário/pagamento (N+1).
  financialRows() {
    return this.db.all(`
      SELECT c.id AS course_id, c.title AS course_title,
             e.id AS enrollment_id, u.name AS user_name,
             p.amount AS amount, p.status AS status
      FROM courses c
      LEFT JOIN enrollments e ON e.course_id = c.id
      LEFT JOIN users u ON u.id = e.user_id
      LEFT JOIN payments p ON p.enrollment_id = e.id
      ORDER BY c.id, e.id
    `);
  }
}

module.exports = ReportModel;
