"""
Verifica a conformidade enunciado x código dos itens sorteados usando a API da Anthropic
(chave de API, cobrança por uso).

Usa o mesmo prompt, o mesmo system prompt, a mesma validação e as mesmas planilhas de
verificar_conformidade_V3.py. Cada chamada recebe UM enunciado e UM código (um item da
amostra) e não tem memória das outras chamadas.

Pré-requisitos:
  - pip install -r requirements.txt
  - ANTHROPIC_API_KEY no arquivo .env da raiz do projeto (tem prioridade) ou definida no terminal.

Uso (de qualquer pasta):
  python scripts/verificar_conformidade_api.py --tamanho                     # sem custo, não usa a chave
  python scripts/verificar_conformidade_api.py --versao NOME --limite 20     # calibração com 20 itens
  python scripts/verificar_conformidade_api.py --versao NOME                 # todos (retoma de onde parou)
  python scripts/verificar_conformidade_api.py --versao NOME --so-relatorio  # só refaz as planilhas

Saídas (conformidade/<versao>/): resultados.jsonl, erros.jsonl, itens.csv, desvios.csv,
execucao.json.

Se o modelo recusar um item, ele é registrado em erros.jsonl. Não há troca automática para
outro modelo, para que cada versão tenha resultados de um único modelo.
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from verificar_conformidade_V3 import (RAIZ_PROJETO, SISTEMA, carregar_resultados, checar_versao,
                                       extrair_json, gerar_planilhas, montar_prompt, mostrar_tamanhos,
                                       pasta_da_versao, resolver_caminho, validar)

FERRAMENTA = "API da Anthropic (verificar_conformidade_api.py)"
MAX_TOKENS = 16000  # teto por resposta (inclui o raciocínio do modelo)

# US$ por milhão de tokens: (entrada, escrita de cache, leitura de cache, saída).
# Usado só para estimar o custo; confira os preços atuais no site da Anthropic.
PRECOS = {
    "claude-opus-5-5": (4.00, 5.00, 0.20, 20.00),
    "claude-sonnet-5-5": (2.00, 2.50, 0.10, 10.00),
}


def somar_uso(total, uso):
    for chave, campo in (("entrada", "input_tokens"), ("cache_escrita", "cache_creation_input_tokens"),
                         ("cache_leitura", "cache_read_input_tokens"), ("saida", "output_tokens")):
        total[chave] += getattr(uso, campo, 0) or 0


def custo_estimado(modelo, uso):
    if modelo not in PRECOS:
        return None
    precos = PRECOS[modelo]
    tokens = (uso["entrada"], uso["cache_escrita"], uso["cache_leitura"], uso["saida"])
    return round(sum(p * t for p, t in zip(precos, tokens)) / 1_000_000, 5)


def chamar_api(cliente, modelo, prompt, esforco):
    pedido = {"model": modelo, "max_tokens": MAX_TOKENS, "system": SISTEMA,
              "messages": [{"role": "user", "content": prompt}]}
    if esforco != "padrao":
        pedido["output_config"] = {"effort": esforco}
    with cliente.messages.stream(**pedido) as fluxo:
        return fluxo.get_final_message()


def processar(item, cliente, args, modelo_prompt, prompt_sha, parar, tentativas=2):
    """Devolve None se a execução foi interrompida antes deste item."""
    import anthropic

    if parar.is_set():
        return None
    prompt = montar_prompt(modelo_prompt, item)
    uso = {"entrada": 0, "cache_escrita": 0, "cache_leitura": 0, "saida": 0}
    ultimo_erro, fatal = "", False
    for t in range(tentativas):
        try:
            resposta = chamar_api(cliente, args.modelo, prompt, args.esforco)
            somar_uso(uso, resposta.usage)
            if resposta.stop_reason == "refusal":
                ultimo_erro = "o modelo recusou o item (stop_reason=refusal)"
                break
            if resposta.stop_reason == "max_tokens":
                raise ValueError("resposta cortada (max_tokens)")
            r = extrair_json("".join(b.text for b in resposta.content if b.type == "text"))
            validar(r)
            r["uid"] = item["uid"]
            meta = {k: item[k] for k in ("disciplina", "categoria", "subtema", "titulo", "linguagem",
                                         "exercicio_id", "aluno_id", "caminho_codigo")}
            return {"ok": True, "registro": {**r, "_meta": meta, "_modelo": args.modelo,
                                             "_modelo_resposta": resposta.model, "_esforco": args.esforco,
                                             "_prompt_sha": prompt_sha,
                                             "_custo_estimado_usd": custo_estimado(args.modelo, uso),
                                             "_uso": uso, "_tentativas": t + 1,
                                             "_prompt_caracteres": len(prompt)}}
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError,
                anthropic.NotFoundError, anthropic.BadRequestError) as e:
            # chave, créditos, modelo ou parâmetro inválido: repetiria em todos os itens
            ultimo_erro, fatal = f"{e.__class__.__name__}: {e.message}", True
            parar.set()
            break
        except (anthropic.APIError, ValueError) as e:  # o SDK já repete 429, 5xx e falhas de rede
            ultimo_erro = str(e)
        if t + 1 < tentativas:
            time.sleep(5 * (t + 1))
    return {"ok": False, "fatal": fatal,
            "registro": {"uid": item["uid"], "erro": ultimo_erro,
                         "_custo_estimado_usd": custo_estimado(args.modelo, uso), "_uso": uso}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--versao", help="nome desta execução (pasta em conformidade/)")
    ap.add_argument("--amostra", default=os.path.join(RAIZ_PROJETO, "selecao", "amostra.jsonl"))
    ap.add_argument("--prompt", default=os.path.join(RAIZ_PROJETO, "prompt", "prompt_conformidade_V2.txt"))
    ap.add_argument("--modelo", default="claude-opus-5-5", help="id do modelo na API")
    ap.add_argument("--esforco", default="low", choices=["low", "medium", "high", "padrao"],
                    help="raciocínio do modelo; 'padrao' não envia o parâmetro (padrão: low)")
    ap.add_argument("--tamanho", action="store_true", help="mostra o tamanho dos prompts e sai, sem chamar a API")
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--uids", default="", help="lista separada por vírgula")
    ap.add_argument("--paralelo", type=int, default=2, help="chamadas simultâneas (padrão 2)")
    ap.add_argument("--so-relatorio", action="store_true")
    args = ap.parse_args()
    args.prompt = resolver_caminho(args.prompt, "prompt")
    args.amostra = resolver_caminho(args.amostra, "selecao")

    if args.tamanho:
        mostrar_tamanhos(args)
        return
    if not args.versao:
        ap.error("informe --versao (ex.: --versao 2026-11-26_claude-opus-api_prompt-v2)")
    pasta = pasta_da_versao(args.versao)
    if args.so_relatorio:
        gerar_planilhas(pasta)
        return

    try:
        import anthropic
        from dotenv import dotenv_values
    except ImportError as e:
        sys.exit(f"Dependência ausente ({e.name}). Rode: pip install -r requirements.txt")
    # valores preenchidos no .env valem mais que os já definidos no terminal; vazios são ignorados
    os.environ.update({k: v for k, v in dotenv_values(os.path.join(RAIZ_PROJETO, ".env")).items() if v})
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY não definida. Preencha o arquivo .env (veja .env.example).")

    modelo_prompt = open(args.prompt, encoding="utf-8").read()
    prompt_sha = hashlib.sha256(modelo_prompt.encode("utf-8")).hexdigest()
    anterior = checar_versao(pasta, prompt_sha, args.modelo, args.esforco)
    if anterior and anterior.get("ferramenta") != FERRAMENTA:
        sys.exit(f"A versão '{args.versao}' foi rodada com outra ferramenta ({anterior.get('ferramenta')}).\n"
                 "Use outra --versao.")

    itens = [json.loads(l) for l in open(args.amostra, encoding="utf-8") if l.strip()]
    if args.uids:
        alvo = {u.strip() for u in args.uids.split(",")}
        itens = [i for i in itens if i["uid"] in alvo]
    if args.limite:
        itens = itens[: args.limite]

    feitos = set(carregar_resultados(pasta))
    pendentes = [i for i in itens if i["uid"] not in feitos]
    print(f"Versão {args.versao} | modelo {args.modelo} | {len(itens)} itens selecionados, "
          f"{len(itens) - len(pendentes)} já feitos, {len(pendentes)} pendentes.")

    os.makedirs(pasta, exist_ok=True)
    agora = datetime.now(timezone.utc).isoformat()
    with open(os.path.join(pasta, "execucao.json"), "w", encoding="utf-8") as f:
        json.dump({"versao": args.versao, "ferramenta": FERRAMENTA, "modelo": args.modelo,
                   "esforco": args.esforco, "max_tokens": MAX_TOKENS, "prompt_arquivo": args.prompt,
                   "prompt_sha256": prompt_sha, "system_prompt": SISTEMA,
                   "primeira_execucao_utc": (anterior or {}).get("primeira_execucao_utc", agora),
                   "execucoes_utc": (anterior or {}).get("execucoes_utc", []) + [agora],
                   "prompt": modelo_prompt}, f, ensure_ascii=False, indent=2)

    cliente = anthropic.Anthropic(max_retries=5)
    parar = threading.Event()
    arq_res, arq_err = os.path.join(pasta, "resultados.jsonl"), os.path.join(pasta, "erros.jsonl")
    ok = falhas = 0
    custo = 0.0
    erro_fatal = ""
    with ThreadPoolExecutor(max_workers=max(1, args.paralelo)) as pool:
        futuros = [pool.submit(processar, i, cliente, args, modelo_prompt, prompt_sha, parar)
                   for i in pendentes]
        for n, fut in enumerate(as_completed(futuros), 1):
            res = fut.result()
            if res is None:
                continue
            r = res["registro"]
            with open(arq_res if res["ok"] else arq_err, "a", encoding="utf-8") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            ok += res["ok"]
            falhas += not res["ok"]
            custo += r.get("_custo_estimado_usd") or 0
            erro_fatal = r["erro"] if res.get("fatal") else erro_fatal
            status = f'{r["veredito"]} (confianca {r["confianca"]})' if res["ok"] else f'ERRO: {r["erro"][:120]}'
            u = r["_uso"]
            status += (f' | tokens: entrada {u["entrada"] + u["cache_escrita"] + u["cache_leitura"]:,}'
                       f', saída {u["saida"]:,}')
            if r.get("_custo_estimado_usd") is not None:
                status += f' | ~US$ {r["_custo_estimado_usd"]:.3f}'
            print(f"[{n}/{len(pendentes)}] {r['uid']}: {status}")

    print(f"\nConcluído: {ok} ok, {falhas} com erro"
          + (f" (veja {arq_err} e rode de novo)" if falhas else ""))
    if args.modelo in PRECOS:
        print(f"Custo estimado desta execução: US$ {custo:.2f}")
    if erro_fatal:
        sys.exit(f"Execução interrompida: {erro_fatal}")
    gerar_planilhas(pasta)


if __name__ == "__main__":
    main()
