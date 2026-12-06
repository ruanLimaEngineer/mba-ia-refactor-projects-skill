function createUserController({ userModel }) {
  return async function deleteUser(req, res) {
    await userModel.deleteWithDependents(req.params.id);
    res.send('Usuário deletado, junto com suas matrículas e pagamentos.');
  };
}

module.exports = createUserController;
