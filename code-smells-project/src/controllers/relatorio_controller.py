from flask import jsonify

from src.config.settings import Settings
from src.models import pedido_model


def _calcular_desconto(faturamento):
    for minimo, percentual in Settings.FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * percentual
    return 0


def relatorio_vendas():
    total_pedidos, faturamento, por_status = pedido_model.totais_para_relatorio()
    desconto = _calcular_desconto(faturamento)

    relatorio = {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": por_status["pendente"],
        "pedidos_aprovados": por_status["aprovado"],
        "pedidos_cancelados": por_status["cancelado"],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
    return jsonify({"dados": relatorio, "sucesso": True}), 200
