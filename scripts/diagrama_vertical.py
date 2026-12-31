#!/usr/bin/env python3
"""Gera diagramas técnicos em formato vertical (1080x1920) para vídeos curtos.

Os desenhos são calculados a partir dos dados — nunca "a olho".
Versão 0.3.0: acrescenta carga triangular distribuída (modos "viga" e "resultante").
Os modos e argumentos da versão anterior continuam funcionando sem alteração.

Uso:
  python diagrama_vertical.py secoes --b 20 --h 40 --unidade cm --saida secoes.png
  python diagrama_vertical.py viga --L 6 --q 10 --P 20 --a 2 --saida viga.png
  python diagrama_vertical.py viga --L 6 --qt 12 --sentido crescente --saida viga_tri.png
  python diagrama_vertical.py resultante --L 6 --qt 12 --sentido crescente --saida resultante.png
  python diagrama_vertical.py viga --L 6 --qt 12 --verificar     (só confere, sem desenhar)

Modo "secoes": compara a mesma seção retangular em pé e deitada (I e W).
Modo "viga": viga biapoiada (A = apoio fixo em x = 0, B = apoio móvel em x = L) com
  carga uniforme q (kN/m), carga triangular de pico qt (kN/m) e carga concentrada P (kN)
  em x = a (m), em qualquer combinação; gera DEC e DMF.
  --sentido crescente: q = 0 em A e qt em B; decrescente: qt em A e 0 em B.
Modo "resultante": desenha a viga com a carga distribuída, a resultante F no centroide
  da área do diagrama de carga, as cotas a partir de A e de B e as reações.
--verificar: compara as fórmulas fechadas com integração numérica (Simpson) e falha se
  houver divergência; imprime os valores. Usar antes de qualquer render.
Convenções: x a partir de A, positivo para a direita; cargas para baixo; momento positivo
traciona a fibra inferior; DMF desenhado do lado tracionado.
Requer: matplotlib, numpy.
"""
import argparse
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

AZUL, LARANJA, CINZA, VERDE = "#1f5fbf", "#e07b00", "#444444", "#1b7f3b"
FIG = dict(figsize=(10.8, 19.2), dpi=100)  # 1080 x 1920 px


def fmt(v, casas=1):
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


# ----------------------------------------------------------------------------- seções
def secoes(b, h, unidade, saida):
    I_pe, I_dt = b * h**3 / 12, h * b**3 / 12
    W_pe, W_dt = b * h**2 / 6, h * b**2 / 6
    fig = plt.figure(**FIG)
    ax = fig.add_axes([0.08, 0.30, 0.84, 0.55])
    escala = 1.0 / max(b, h)
    for x0, (w, hh), cor, nome in [(0.1, (b, h), AZUL, "Em pé"), (0.6, (h, b), LARANJA, "Deitada")]:
        w_, h_ = w * escala * 0.35, hh * escala * 0.35
        ax.add_patch(plt.Rectangle((x0, 0.25), w_, h_, color=cor, alpha=0.85))
        ax.text(x0 + w_ / 2, 0.25 - 0.04, f"{fmt(w,0)} × {fmt(hh,0)} {unidade}", ha="center",
                va="top", fontsize=30, color=CINZA)
        ax.text(x0 + w_ / 2, 0.25 + h_ + 0.03, nome, ha="center", fontsize=40, weight="bold", color=cor)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 0.8)
    ax.axis("off")
    fig.text(0.5, 0.93, "I = b·h³/12", ha="center", fontsize=64, weight="bold")
    fig.text(0.5, 0.24, f"Em pé: I = {fmt(I_pe)} {unidade}⁴", ha="center", fontsize=40, color=AZUL)
    fig.text(0.5, 0.19, f"Deitada: I = {fmt(I_dt)} {unidade}⁴", ha="center", fontsize=40, color=LARANJA)
    fig.text(0.5, 0.12, f"Rigidez: {fmt(I_pe / I_dt, 1)}×   ·   Momento resistente: {fmt(W_pe / W_dt, 1)}×",
             ha="center", fontsize=34, weight="bold")
    fig.savefig(saida)
    print(f"I_pe={I_pe:.1f} I_dt={I_dt:.1f} razao_I={I_pe / I_dt:.2f} razao_W={W_pe / W_dt:.2f} -> {saida}")


# ----------------------------------------------------------------------------- mecânica
def carga(x, L, q, qt, sentido):
    """Intensidade da carga distribuída total (kN/m) na abscissa x."""
    tri = qt * x / L if sentido == "crescente" else qt * (1 - x / L)
    return q + tri


def resultantes_distribuidas(L, q, qt, sentido):
    """Lista de (força kN, posição m a partir de A, rótulo) das parcelas distribuídas."""
    out = []
    if q:
        out.append((q * L, L / 2, "uniforme"))
    if qt:
        xb = 2 * L / 3 if sentido == "crescente" else L / 3
        out.append((qt * L / 2, xb, "triangular"))
    return out


def reacoes(L, q, qt, sentido, P, a):
    mom_A = sum(F * xb for F, xb, _ in resultantes_distribuidas(L, q, qt, sentido)) + P * a
    total = sum(F for F, _, _ in resultantes_distribuidas(L, q, qt, sentido)) + P
    RB = mom_A / L
    return total - RB, RB


def esforcos(x, L, q, qt, sentido, P, a):
    """V(x) e M(x) em forma fechada (só a carga à esquerda do corte)."""
    RA, _ = reacoes(L, q, qt, sentido, P, a)
    if sentido == "crescente":
        W_tri = qt * x**2 / (2 * L)          # resultante da parte triangular à esquerda
        M_tri = qt * x**3 / (6 * L)          # momento dessa parte em relação ao corte
    else:
        W_tri = qt * (x - x**2 / (2 * L))
        M_tri = qt * (x**2 / 2 - x**3 / (6 * L))
    V = RA - q * x - W_tri - P * (x > a)
    M = RA * x - q * x**2 / 2 - M_tri - P * (x - a) * (x > a)
    return V, M


def simpson(f, a, b, n=2000):
    xs = np.linspace(a, b, n + 1)
    ys = f(xs)
    h = (b - a) / n
    return h / 3 * (ys[0] + ys[-1] + 4 * ys[1:-1:2].sum() + 2 * ys[2:-1:2].sum())


def verificar(L, q, qt, sentido, P, a, tol=1e-6):
    """Confere fórmulas fechadas contra integração numérica. Retorna dict de valores."""
    f = lambda x: carga(x, L, q, qt, sentido)  # noqa: E731
    F_num = simpson(f, 0, L)
    xb_num = simpson(lambda x: x * f(x), 0, L) / F_num if F_num else 0.0
    parc = resultantes_distribuidas(L, q, qt, sentido)
    F_fec = sum(F for F, _, _ in parc)
    xb_fec = sum(F * xb for F, xb, _ in parc) / F_fec if F_fec else 0.0
    RA, RB = reacoes(L, q, qt, sentido, P, a)
    erros = []
    if abs(F_num - F_fec) > tol * max(1, F_fec):
        erros.append(f"F: fechada {F_fec} x numérica {F_num}")
    if F_fec and abs(xb_num - xb_fec) > tol * L:
        erros.append(f"x_barra: fechada {xb_fec} x numérica {xb_num}")
    if abs(RA + RB - (F_fec + P)) > tol * max(1, F_fec + P):
        erros.append("equilíbrio vertical não fecha")
    # momento por integração da carga à esquerda, em pontos de controle
    for xc in np.linspace(0.1 * L, 0.9 * L, 9):
        _, M_fec = esforcos(np.array([xc]), L, q, qt, sentido, P, a)
        M_num = RA * xc - simpson(lambda s: f(s) * (xc - s), 0, xc) - P * (xc - a) * (xc > a)
        if abs(M_fec[0] - M_num) > 1e-5 * max(1, abs(M_num)):
            erros.append(f"M({xc:.3f}): fechada {M_fec[0]} x numérica {M_num}")
    _, M_L = esforcos(np.array([L]), L, q, qt, sentido, P, a)
    if abs(M_L[0]) > 1e-9 * max(1, F_fec * L):
        erros.append(f"M(L) = {M_L[0]} (deveria ser 0)")
    x = np.linspace(0, L, 200001)
    _, M = esforcos(x, L, q, qt, sentido, P, a)
    i = int(np.argmax(M))
    res = dict(F=F_fec, x_barra=xb_fec, dist_B=L - xb_fec, RA=RA, RB=RB, Mmax=M[i], x_Mmax=x[i])
    linha = " ".join(f"{k}={v:.4f}" for k, v in res.items())
    if erros:
        print("VERIFICAÇÃO FALHOU:\n  " + "\n  ".join(erros), file=sys.stderr)
        sys.exit(2)
    print(f"verificação OK: {linha}")
    return res


# ----------------------------------------------------------------------------- modo viga
def viga(L, q, P, a, saida, qt=0.0, sentido="crescente"):
    res = verificar(L, q, qt, sentido, P, a)
    RA, RB = res["RA"], res["RB"]
    x = np.linspace(0, L, 2001)
    V, M = esforcos(x, L, q, qt, sentido, P, a)
    i = int(np.argmax(M))
    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, **FIG)
    fig.subplots_adjust(top=0.82, bottom=0.12, hspace=0.25, left=0.16, right=0.94)
    fig.text(0.5, 0.92, f"Viga biapoiada · L = {fmt(L,1)} m", ha="center", fontsize=46, weight="bold")
    partes = []
    if q:
        partes.append(f"q = {fmt(q,1)} kN/m")
    if qt:
        partes.append(f"triangular 0 → {fmt(qt,1)} kN/m" if sentido == "crescente"
                      else f"triangular {fmt(qt,1)} → 0 kN/m")
    if P:
        partes.append(f"P = {fmt(P,1)} kN em x = {fmt(a,1)} m")
    fig.text(0.5, 0.87, " · ".join(partes) or "sem carga", ha="center", fontsize=30)
    for ax, y, cor, rot in [(ax1, V, AZUL, "V (kN)"), (ax2, M, LARANJA, "M (kN·m)")]:
        ax.fill_between(x, y, color=cor, alpha=0.3)
        ax.plot(x, y, color=cor, lw=4)
        ax.axhline(0, color="k", lw=1.5)
        ax.set_ylabel(rot, fontsize=30)
        ax.tick_params(labelsize=24)
    ax1.annotate(f"{fmt(RA,2)}", (0, RA), fontsize=28, xytext=(5, 10), textcoords="offset points")
    ax1.annotate(f"{fmt(-RB,2)}", (L, -RB), fontsize=28, xytext=(-150, 15), textcoords="offset points")
    ax2.invert_yaxis()  # DMF do lado tracionado (positivo para baixo)
    ax2.plot([x[i]], [M[i]], "o", color="k", ms=10)
    ax2.text(L / 2, M[i] * 0.35, f"Mmax = {fmt(M[i],2)}\nem x = {fmt(x[i],2)} m", fontsize=30,
             ha="center", va="center", weight="bold")
    ax2.set_xlabel("x (m) a partir de A", fontsize=30)
    fig.text(0.5, 0.04, "DMF desenhado do lado tracionado", ha="center", fontsize=24, color=CINZA)
    fig.savefig(saida)
    print(f"RA={RA:.3f} RB={RB:.3f} Mmax={M[i]:.3f} x={x[i]:.3f} -> {saida}")


# ----------------------------------------------------------------------------- modo resultante
def resultante(L, q, qt, sentido, saida, reacoes_on=True, selo=True):
    res = verificar(L, q, qt, sentido, 0.0, 0.0)
    F, xb, RA, RB = res["F"], res["x_barra"], res["RA"], res["RB"]
    fig = plt.figure(**FIG)
    fig.patch.set_facecolor("white")
    # área útil: margem direita (~930 px) e base (~1450 px) livres para a interface
    ax = fig.add_axes([0.06, 0.32, 0.80, 0.40])
    qmax = max(carga(np.array([0.0, L]), L, q, qt, sentido))
    esc = 2.2 / qmax if qmax else 1.0
    ax.add_patch(Rectangle((0, -0.12), L, 0.12, color=CINZA))
    ax.add_patch(Polygon([[0, -0.12], [-0.3, -0.62], [0.3, -0.62]], fill=False, lw=3, color="k"))
    ax.plot([-0.45, 0.45], [-0.66, -0.66], color="k", lw=3)
    ax.add_patch(Polygon([[L, -0.12], [L - 0.3, -0.55], [L + 0.3, -0.55]], fill=False, lw=3, color="k"))
    ax.plot([L - 0.45, L + 0.45], [-0.66, -0.66], color="k", lw=3)
    for cx in (L - 0.18, L + 0.18):
        ax.add_patch(plt.Circle((cx, -0.6), 0.06, fill=False, lw=2, color="k"))
    ax.text(-0.5, -0.3, "A", fontsize=40, weight="bold", ha="right")
    ax.text(L + 0.5, -0.3, "B", fontsize=40, weight="bold", ha="left")
    xs = np.linspace(0, L, 400)
    ys = carga(xs, L, q, qt, sentido) * esc + 0.05
    ax.add_patch(Polygon(np.column_stack([np.r_[0, xs, L], np.r_[0.05, ys, 0.05]]),
                         color=AZUL, alpha=0.18, lw=0))
    ax.plot(xs, ys, color=AZUL, lw=3)
    qa, qb = carga(np.array([0.0, L]), L, q, qt, sentido)
    ax.text(0.0, max(ys[0], 0.05) + 0.55, f"{fmt(qa,0)} kN/m", fontsize=26, color=AZUL)
    ax.text(L - 0.05, ys[-1] + 0.15, f"{fmt(qb,0)} kN/m", fontsize=26, color=AZUL, ha="right")
    topo = ys.max() + 0.9
    ax.annotate("", xy=(xb, 0.02), xytext=(xb, topo), arrowprops=dict(arrowstyle="-|>", lw=6,
                color=LARANJA, mutation_scale=40))
    ax.text(xb - 0.1, topo, f"F = {fmt(F,0)} kN", fontsize=40, color=LARANJA, weight="bold",
            ha="right", va="center")
    yc = -1.05
    for x0, x1, txt in [(0, xb, f"{fmt(xb,2).rstrip('0').rstrip(',')} m"),
                        (xb, L, f"{fmt(L-xb,2).rstrip('0').rstrip(',')} m")]:
        ax.annotate("", xy=(x0, yc), xytext=(x1, yc), arrowprops=dict(arrowstyle="<|-|>", lw=2.5))
        ax.text((x0 + x1) / 2, yc - 0.25, txt, fontsize=34, weight="bold", ha="center", va="top")
    for xv in (0, xb, L):
        ax.plot([xv, xv], [yc - 0.1, -0.15 if xv != xb else 0.0], ls="--", lw=1.2, color=CINZA)
    if reacoes_on:
        for xv, R, nome in [(0, RA, "R_A"), (L, RB, "R_B")]:
            ax.annotate("", xy=(xv, -0.7), xytext=(xv, -0.7 - 0.08 * R), arrowprops=dict(
                arrowstyle="-|>", lw=4, color=VERDE, mutation_scale=30))
        fig.text(0.5, 0.245, f"R_A = {fmt(RA,0)} kN   ·   R_B = {fmt(RB,0)} kN   ·   "
                 f"{fmt(RA,0)} + {fmt(RB,0)} = {fmt(F,0)} kN", ha="center", fontsize=28, color=VERDE)
    ax.set_xlim(-1.0, L + 1.0)
    ax.set_ylim(min(-3.2, -0.7 - 0.08 * max(RA, RB) - 0.3), topo + 0.6)
    ax.set_aspect("equal")
    ax.axis("off")
    if qt and not q:
        fig.text(0.5, 0.90, "F = q₀·L/2", ha="center", fontsize=60, weight="bold")
        fig.text(0.5, 0.855, "a 2L/3 da ponta de carga zero", ha="center", fontsize=40)
        fig.text(0.5, 0.82, "(= L/3 da ponta de carga máxima)", ha="center", fontsize=34, color=CINZA)
    else:
        fig.text(0.5, 0.88, "F = área do diagrama de carga", ha="center", fontsize=46, weight="bold")
    fig.text(0.5, 0.285, "x̄ = centroide da área do diagrama de carga", ha="center", fontsize=28,
             color=CINZA)
    if selo:
        fig.text(0.5, 0.20, "  VÁLIDO PARA REAÇÕES  ", ha="center", fontsize=40, weight="bold",
                 color="white", bbox=dict(boxstyle="round,pad=0.4", fc=VERDE, ec="none"))
    fig.savefig(saida)
    print(f"F={F:.3f} x_barra={xb:.3f} (B: {L-xb:.3f}) RA={RA:.3f} RB={RB:.3f} -> {saida}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="modo", required=True)
    s = sub.add_parser("secoes")
    s.add_argument("--b", type=float, required=True)
    s.add_argument("--h", type=float, required=True)
    s.add_argument("--unidade", default="cm")
    s.add_argument("--saida", default="secoes.png")
    for nome in ("viga", "resultante"):
        v = sub.add_parser(nome)
        v.add_argument("--L", type=float, required=True)
        v.add_argument("--q", type=float, default=0.0, help="carga uniforme (kN/m)")
        v.add_argument("--qt", type=float, default=0.0, help="pico da carga triangular (kN/m)")
        v.add_argument("--sentido", choices=["crescente", "decrescente"], default="crescente")
        v.add_argument("--saida", default=f"{nome}.png")
        v.add_argument("--verificar", action="store_true", help="só conferir, sem desenhar")
        if nome == "viga":
            v.add_argument("--P", type=float, default=0.0)
            v.add_argument("--a", type=float, default=0.0)
        else:
            v.add_argument("--sem-reacoes", action="store_true")
            v.add_argument("--sem-selo", action="store_true")
    args = p.parse_args()
    if args.modo == "secoes":
        secoes(args.b, args.h, args.unidade, args.saida)
        return
    P = getattr(args, "P", 0.0)
    a = getattr(args, "a", 0.0)
    if args.verificar:
        verificar(args.L, args.q, args.qt, args.sentido, P, a)
    elif args.modo == "viga":
        viga(args.L, args.q, P, a, args.saida, args.qt, args.sentido)
    else:
        resultante(args.L, args.q, args.qt, args.sentido, args.saida,
                   not args.sem_reacoes, not args.sem_selo)


if __name__ == "__main__":
    main()
