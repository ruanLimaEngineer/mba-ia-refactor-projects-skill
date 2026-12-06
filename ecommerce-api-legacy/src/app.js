// Entry point / composition root: monta dependências, rotas e middlewares.
const express = require('express');
const settings = require('./config/settings');
const logger = require('./services/logger');
const { Database, initDb } = require('./database/connection');
const { errorHandler } = require('./middlewares/errorHandler');

const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const PaymentModel = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const ReportModel = require('./models/reportModel');

const createCheckoutController = require('./controllers/checkoutController');
const createReportController = require('./controllers/reportController');
const createUserController = require('./controllers/userController');
const createRoutes = require('./views/routes');

async function createApp() {
  const db = new Database(settings.databaseFile);
  await initDb(db);

  const userModel = new UserModel(db);
  const models = {
    db,
    userModel,
    courseModel: new CourseModel(db),
    enrollmentModel: new EnrollmentModel(db),
    paymentModel: new PaymentModel(db),
    auditLogModel: new AuditLogModel(db),
    reportModel: new ReportModel(db),
  };

  const app = express();
  app.use(express.json());
  app.use(createRoutes({
    checkoutController: createCheckoutController(models),
    reportController: createReportController(models),
    userController: createUserController(models),
  }));
  app.use(errorHandler);
  return app;
}

if (require.main === module) {
  createApp()
    .then((app) => app.listen(settings.port, () => logger.info(`LMS API rodando na porta ${settings.port}...`)))
    .catch((err) => {
      logger.error(err.stack || String(err));
      process.exit(1);
    });
}

module.exports = { createApp };
