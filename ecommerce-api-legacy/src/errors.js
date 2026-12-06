// Exceções de domínio; o middleware de erro as converte em respostas HTTP.
class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

module.exports = { HttpError };
