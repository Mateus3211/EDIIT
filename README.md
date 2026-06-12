# Auto Clipper V7 - Multi-Niche Content Discovery Engine

Plataforma de descoberta, analise e edicao automatica de conteudo para Shorts/Reels/TikTok.

O sistema agora inicia com um wizard inteligente e nao assume mais que o usuario quer apenas politica.

## Wizard inicial

Antes de qualquer download, o programa pergunta:

1. Tipo de conteudo: politica, economia, noticias, tecnologia, IA, curiosidades, motivacao, esportes, games, cinema e series ou personalizado.
2. Objetivo: maximo alcance, maxima retencao, maximo engajamento, crescimento rapido do canal ou equilibrio geral.

A escolha gera um `ContentPlan` com:

- palavras-chave
- canais relevantes
- topicos em tendencia
- assuntos emergentes
- fontes dinamicas
- pesos do motor de viralidade
- threshold semantico para cortes

O plano fica salvo em `logs/content_plan_v7.json`.

## Motor de viralidade

Para cada candidato encontrado no YouTube, o sistema coleta metadados via `yt-dlp`:

- views
- likes
- comentarios
- data de publicacao
- inscritos do canal
- duracao
- tags
- titulo

O score calcula:

- views por hora
- likes por hora
- comentarios por hora
- ratio views/inscritos
- engajamento total
- retencao estimada
- viral_score com pesos por estrategia

## Filtro extremo

O sistema rejeita automaticamente videos:

- sem engajamento
- sem comentarios
- antigos demais
- com aceleracao baixa
- com baixa retencao estimada
- fora da janela ideal de duracao
- com status ou disponibilidade inadequados

Apenas candidatos aprovados sao baixados.

## Modo Cinema e Series

Ao escolher `Cinema e Series`, o sistema muda para fluxo local e cria:

```text
Projeto/
├── Fonte/
├── Clips/
├── Shorts/
├── Thumb/
├── Legendas/
└── Exportados/
```

Use esse modo somente com filme, serie, documentario ou conteudo proprio/licenciado.

O motor organiza o arquivo fonte, transcreve, detecta cenas e ranqueia:

- cenas impactantes
- dialogos fortes
- momentos emocionais
- cenas de acao
- plot twists

## Pipeline de clipping

1. Whisper
2. Analise semantica
3. Deteccao de ganchos
4. Loop Engine
5. Legendas premium
6. Branding
7. Renderizacao

## Inteligencia de conteudo

Cada trecho recebe classificacao por:

- choque
- curiosidade
- emocao
- humor
- conflito
- suspense
- autoridade

Somente trechos acima do threshold da estrategia sao aprovados.

## Banco de oportunidades

O historico fica em `logs/opportunity_bank.jsonl` com:

- videos aprovados
- videos rejeitados
- cortes aprovados
- scores previstos
- espaco para desempenho real futuro

## Modulos principais

- `wizard.py`: wizard, estrategia, nichos e fontes dinamicas.
- `downloader.py`: descoberta, coleta de metadados, viral_score e filtro extremo.
- `scorer.py`: motor semantico multi-sinal.
- `analyzer.py`: heatmap, janelas de retencao e classificacao de trechos.
- `cinema_engine.py`: estrutura local e ranking narrativo para cinema/series.
- `opportunity_bank.py`: historico de oportunidades e aprendizado futuro.
- `loop_engine.py`: engenharia de loop e reordenacao de legendas.
- `subtitle_engine.py`: geracao de legendas ASS premium.
- `branding.py`: configuracao de marca e watermark.
- `renderer.py`: renderizacao FFmpeg.
- `clipper.py`: API de corte com fallback simples.
- `main.py`: orquestracao V7.

## Requisitos

- Python 3.10+
- FFmpeg disponivel no PATH
- Whisper instalado (`python -m whisper`)
- yt-dlp

Opcional: adicione `logo.png` na raiz do projeto para watermark automatico.
