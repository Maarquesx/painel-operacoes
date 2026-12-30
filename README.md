# Painel de operações

Painel web que transforma uma lista de solicitações em uma **fila de prioridades**: mostra o que fazer primeiro e explica o motivo.

![Painel com indicadores, fila por prioridade e pendências por área](docs/painel.png)

**Python · Flask · SQLite · HTML e CSS, sem framework**

## O que ele resolve

Quando os pedidos chegam por vários canais, a equipe atende quem cobra mais, não o que é mais urgente. O painel junta prazo e impacto em uma nota única e ordena a fila.

| Recurso | Para que serve |
|---|---|
| **Prioridade explicada** | Cada item diz por que está naquela posição, como "vence hoje, impacto alto" |
| **Indicadores** | Pendentes, vencidas, próximas do prazo e percentual concluído no prazo |
| **Trabalho em equipe** | Se duas pessoas mexem no mesmo item, a segunda é avisada em vez de sobrescrever |
| **Histórico** | Toda mudança de situação fica registrada com data e hora |
| **Celular** | A mesma tela se adapta a telas pequenas |

## Decisões de projeto

- **Regras fora da web.** `painel/regras.py` não conhece banco nem tela, e por isso é simples de testar e de mudar.
- **Controle de versão por registro.** Resolve o conflito entre duas pessoas sem travar ninguém.
- **Mudança e histórico na mesma transação.** Não existe alteração sem registro.

## Segurança

- Consultas com parâmetros, contra injeção de SQL
- Token em todo formulário, contra envio forjado
- Política de conteúdo restrita e textos sempre escapados
- Chave de sessão por variável de ambiente (`PAINEL_SECRET_KEY`), nunca no código
- Por padrão, responde só no próprio computador

O login não faz parte desta demonstração; em uso real, ele viria do provedor de identidade da empresa.

## Como rodar

Python 3.11 ou mais novo.

```
python -m pip install -r requirements.txt
python app.py
```

Abra `http://127.0.0.1:5000`. Os exemplos são criados na primeira execução.

## Testes

```
python -m unittest
```

São 13 testes, incluindo conflito entre usuários, injeção de SQL, formulário forjado e limites de prazo.

---

<sub>Projeto autoral, escrito do zero para demonstração. Todos os dados são inventados.</sub>
