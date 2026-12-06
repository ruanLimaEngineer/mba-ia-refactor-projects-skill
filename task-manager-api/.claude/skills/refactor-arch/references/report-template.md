# Template do relatório de auditoria (Fase 2)

Gere o relatório exatamente neste formato, imprima no terminal e salve em `reports/`.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome da pasta>
Stack:   <linguagem> + <framework>
Files:   <N> analyzed | ~<L> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] <nome do anti-pattern>
File: <caminho>:<linha-inicial>-<linha-final>
Description: <o que está errado, citando o código real>
Impact: <consequência concreta>
Recommendation: <transformação do playbook a aplicar>

(... demais findings, ordenados CRITICAL -> HIGH -> MEDIUM -> LOW ...)

## Deprecated APIs
- <API obsoleta> em <arquivo>:<linha> -> <equivalente moderno>
(ou "Nenhuma encontrada")

================================
Total: <N> findings
================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Regras de preenchimento
- Todo finding tem `File` com caminho relativo e linhas exatas (nunca "vários arquivos" sem listar).
- Ordene por severidade; dentro da severidade, por impacto.
- Use apenas anti-patterns que você de fato confirmou lendo o código.
- Termine sempre com a pergunta de confirmação e NÃO modifique nada antes do "y".
