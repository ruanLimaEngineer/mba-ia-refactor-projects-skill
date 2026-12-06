const settings = require('../config/settings');
const { HttpError } = require('../errors');
const passwordService = require('../services/passwordService');
const paymentGateway = require('../services/paymentGateway');
const logger = require('../services/logger');

function createCheckoutController({ db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel }) {
  return async function checkout(req, res) {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card } = req.body || {};

    if (!name || !email || !courseId || !card) throw new HttpError(400, 'Bad Request');

    const course = await courseModel.findActiveById(courseId);
    if (!course) throw new HttpError(404, 'Curso não encontrado');

    // Cobra antes de gravar qualquer coisa: pagamento recusado não deixa usuário órfão.
    const status = paymentGateway.charge(card);
    if (status === settings.paymentStatus.denied) throw new HttpError(400, 'Pagamento recusado');

    const enrollmentId = await db.transaction(async (tx) => {
      const user = await userModel.findByEmail(email, tx);
      let userId = user && user.id;
      if (!userId) {
        const passwordHash = passwordService.hash(password || settings.fallbackPassword || passwordService.randomPassword());
        userId = await userModel.create({ name, email, passwordHash }, tx);
      }

      const newEnrollmentId = await enrollmentModel.create(userId, courseId, tx);
      await paymentModel.create(newEnrollmentId, course.price, status, tx);
      await auditLogModel.create(`Checkout curso ${courseId} por ${userId}`, tx);
      logger.info(`Checkout concluído: matrícula ${newEnrollmentId} (curso ${courseId}, usuário ${userId})`);
      return newEnrollmentId;
    });

    res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
  };
}

module.exports = createCheckoutController;
