# Engenharia Digital Business (beta)

Duas ferramentas em Python do sistema que uso para produzir vídeos curtos de Engenharia Civil.

![Viga com cortante e momento](exemplos/viga.png)

## diagrama_vertical.py

Calcula e desenha diagramas em 1080 × 1920, prontos para vídeo vertical: comparação de seções, viga biapoiada com cortante e momento, e resultante de carga distribuída.

```
pip install -r requirements.txt
python scripts/diagrama_vertical.py viga --L 6 --q 10 --P 20 --a 2 --saida viga.png
python scripts/diagrama_vertical.py viga --L 6 --q 10 --P 20 --a 2 --verificar
```

A opção `--verificar` compara as fórmulas com integração numérica.

## contar_palavras.py

Conta as palavras de uma narração e estima a duração do vídeo.

```
python scripts/contar_palavras.py exemplos/narracao.txt
```

## O que a beta não inclui

Os agentes de IA, a montagem automática e o controle de qualidade dos vídeos ficam na versão completa, que não é pública.

© 2026 Vitor. Todos os direitos reservados.
