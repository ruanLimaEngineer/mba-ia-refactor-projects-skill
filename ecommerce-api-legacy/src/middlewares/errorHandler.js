const { HttpError } = require('../errors');
const logger = require('../services/logger');

// Encaminha rejeições de handlers async para o middleware de erro.
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

function errorHandler(err, req, res, next) {
  if (err instanceof HttpError) return res.status(err.status).send(err.message);
  logger.error(err && err.stack ? err.stack : String(err));
  return res.status(500).send('Erro interno');
}

module.exports = { asyncHandler, errorHandler };
