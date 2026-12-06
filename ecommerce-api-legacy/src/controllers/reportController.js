const settings = require('../config/settings');

function createReportController({ reportModel }) {
  return async function financialReport(req, res) {
    const rows = await reportModel.financialRows();
    const coursesById = new Map();

    for (const row of rows) {
      if (!coursesById.has(row.course_id)) {
        coursesById.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
      }
      if (row.enrollment_id === null) continue; // curso sem matrículas

      const entry = coursesById.get(row.course_id);
      if (row.status === settings.paymentStatus.paid) entry.revenue += row.amount;
      entry.students.push({
        student: row.user_name || 'Unknown',
        paid: row.amount === null ? 0 : row.amount,
      });
    }

    res.json([...coursesById.values()]);
  };
}

module.exports = createReportController;
