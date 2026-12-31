#!/usr/bin/env python3
"""Contagem oficial de palavras da narração e duração estimada (critério único do plugin).

Todos os agentes (roteirista, especialista técnico, produtor) usam ESTE script.
Nenhum agente conta com `wc -w` ou à mão.

CRITÉRIO
1. Entrada: arquivo só com o texto FALADO (narracao.txt), exatamente como será lido.
   Linhas vazias e linhas iniciadas por "#" são ignoradas (servem para marcar cenas).
2. Palavra = sequência separada por espaço que contém ao menos uma letra ou um algarismo.
   - Pontuação isolada ("—", "–", "-", "…", "/") não conta.
   - Palavra com hífen conta 1 ("guarda-chuva" = 1).
   - Sigla falada letra a letra conta como escrita: "R B" = 2 ("erre bê"); "RB" = 1.
3. Números e símbolos devem estar ESCRITOS POR EXTENSO, como serão falados
   ("trinta e seis quilonewtons", não "36 kN"). Se houver algarismo ou símbolo técnico,
   o script avisa e o roteiro deve ser corrigido antes da contagem valer.
4. Duração = palavras ÷ 2,5 palavras/s (referência), com faixa de 2,3 a 2,7 palavras/s.
5. Relatar sempre: palavras, duração de referência e faixa, e a versão do critério.

Uso:
  python contar_palavras.py narracao.txt
  python contar_palavras.py narracao.txt --json
  echo "texto" | python contar_palavras.py -
"""
import json
import re
import sys

VERSAO = "contagem-v1 (plugin 0.3.0)"
TAXA, TAXA_MIN, TAXA_MAX = 2.5, 2.3, 2.7
TEM_LETRA_OU_NUM = re.compile(r"[^\W_]", re.UNICODE)
SIMBOLOS = re.compile(r"[0-9=+×·÷/∫Σ≈≤≥%°²³⁴₀₁₂]")


def linhas_faladas(texto):
    for ln in texto.splitlines():
        s = ln.strip()
        if s and not s.startswith("#"):
            yield s


def contar(texto):
    palavras, avisos = 0, []
    for n, ln in enumerate(linhas_faladas(texto), 1):
        for tok in ln.split():
            if TEM_LETRA_OU_NUM.search(tok):
                palavras += 1
            if SIMBOLOS.search(tok):
                avisos.append(f"linha {n}: '{tok}' — escrever por extenso como será falado")
    return palavras, avisos


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(1)
    texto = sys.stdin.read() if args[0] == "-" else open(args[0], encoding="utf-8").read()
    p, avisos = contar(texto)
    res = {
        "criterio": VERSAO,
        "palavras": p,
        "duracao_ref_s": round(p / TAXA, 1),
        "faixa_s": [round(p / TAXA_MAX, 1), round(p / TAXA_MIN, 1)],
        "avisos": avisos,
    }
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"{VERSAO}: {p} palavras · ~{res['duracao_ref_s']} s "
              f"(faixa {res['faixa_s'][0]}–{res['faixa_s'][1]} s)")
        for a in avisos:
            print("AVISO:", a)
    sys.exit(3 if avisos else 0)


if __name__ == "__main__":
    main()
