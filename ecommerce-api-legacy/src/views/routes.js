const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

// Views/Routes: só mapeia método + caminho para o controller.
function createRoutes({ checkoutController, reportController, userController }) {
  const router = Router();
  router.post('/api/checkout', asyncHandler(checkoutController));
  router.get('/api/admin/financial-report', asyncHandler(reportController));
  router.delete('/api/users/:id', asyncHandler(userController));
  return router;
}

module.exports = createRoutes;
