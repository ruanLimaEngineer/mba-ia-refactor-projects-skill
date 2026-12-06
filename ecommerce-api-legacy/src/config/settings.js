// Única camada que lê o ambiente. Segredos vêm de variáveis de ambiente, nunca do código.
module.exports = {
  port: Number(process.env.PORT) || 3000,
  databaseFile: process.env.DATABASE_FILE || ':memory:',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',

  // Regras de negócio
  approvedCardPrefix: '4',
  paymentStatus: { paid: 'PAID', denied: 'DENIED' },
  fallbackPassword: process.env.FALLBACK_USER_PASSWORD || null,
};
