const settings = require('../config/settings');
const logger = require('./logger');

const maskCard = (card) => `****${String(card).slice(-4)}`;

// Simulação do gateway: cartões que começam com o prefixo aprovado são pagos.
function charge(card) {
  logger.info(`Processando cartão ${maskCard(card)}${settings.paymentGatewayKey ? ' (gateway configurado)' : ''}`);
  return String(card).startsWith(settings.approvedCardPrefix)
    ? settings.paymentStatus.paid
    : settings.paymentStatus.denied;
}

module.exports = { charge };
