# Auto Clipper V7 — Descoberta e edição de vídeos curtos

O Auto Clipper V7 é um projeto em Python para encontrar vídeos com potencial de gerar cortes e automatizar etapas da edição para Shorts, Reels e TikTok. A proposta é adaptar a busca e a seleção de trechos ao nicho e ao objetivo escolhido pelo usuário.

> Os recursos descritos abaixo representam a proposta do projeto. Como não havia arquivos de código disponíveis para consulta, confira se cada recurso já está implementado antes de publicar este README.

## Como funciona

Antes de iniciar a busca, o programa apresenta um assistente de configuração. Nele, o usuário escolhe o tipo de conteúdo — como tecnologia, economia, esportes ou cinema e séries — e o objetivo do canal, como alcance, retenção ou engajamento.

Com essas escolhas, o sistema monta um `ContentPlan` com palavras-chave, fontes, tópicos de interesse e parâmetros para avaliar vídeos e cortes. O plano é salvo em `logs/content_plan_v7.json`.

## Descoberta e avaliação de vídeos

No fluxo do YouTube, o projeto usa `yt-dlp` para obter informações sobre os vídeos encontrados, como visualizações, curtidas, comentários, data de publicação, duração e dados do canal.

Esses dados alimentam uma pontuação que considera sinais como atividade recente, engajamento e relação entre visualizações e inscritos. O filtro também pode descartar vídeos que não atendam aos critérios definidos para a estratégia selecionada. Em princípio, somente os candidatos aprovados seguem para download.

## Modo local para cinema e séries

Para filmes, séries, documentários ou material próprio e licenciado, o modo local organiza os arquivos do projeto nesta estrutura:

```text
Projeto/
├── Fonte/
├── Clips/
├── Shorts/
├── Thumb/
├── Legendas/
└── Exportados/
```

A proposta desse fluxo é transcrever o material, identificar cenas e destacar trechos com características como emoção, ação, diálogos marcantes ou reviravoltas.

Use esse modo somente com conteúdo que você tenha direito de utilizar.

## Pipeline de edição

O fluxo de clipping combina as seguintes etapas:

1. Transcrição com Whisper
2. Análise semântica dos trechos
3. Identificação de possíveis ganchos
4. Ajuste do loop e da ordem das legendas
5. Geração de legendas em formato ASS
6. Aplicação de marca d’água
7. Renderização com FFmpeg

Os trechos podem ser avaliados por sinais como curiosidade, emoção, humor, conflito, suspense e autoridade. A seleção final depende do limite configurado para a estratégia.

## Registro de oportunidades

O arquivo `logs/opportunity_bank.jsonl` mantém registros de vídeos e cortes avaliados, incluindo decisões de aprovação ou rejeição e pontuações previstas. O formato também reserva espaço para associar resultados reais no futuro.

## Principais módulos

| Arquivo | Responsabilidade |
|---|---|
| `wizard.py` | Configuração do nicho, objetivo e plano de conteúdo |
| `downloader.py` | Busca de vídeos, coleta de metadados e aplicação de filtros |
| `scorer.py` | Cálculo de pontuações para vídeos e trechos |
| `analyzer.py` | Análise de transcrição, momentos e janelas de corte |
| `cinema_engine.py` | Organização e análise local de filmes e séries |
| `opportunity_bank.py` | Registro de vídeos e cortes avaliados |
| `loop_engine.py` | Ajustes para criar transições em loop |
| `subtitle_engine.py` | Geração de legendas ASS |
| `branding.py` | Configuração da identidade visual e da marca d’água |
| `renderer.py` | Renderização dos vídeos com FFmpeg |
| `clipper.py` | Funções de corte e alternativa simplificada |
| `main.py` | Coordenação do fluxo principal |

## Requisitos

- Python 3.10 ou superior
- FFmpeg disponível no `PATH`
- Whisper instalado e executável por `python -m whisper`
- `yt-dlp`

Para aplicar uma marca d’água automaticamente, coloque um arquivo chamado `logo.png` na pasta principal do projeto.

## Executar

Depois de instalar os requisitos, inicie o programa com:

```bash
python main.py
```

Confirme o comando de inicialização e os passos de instalação com a estrutura atual do projeto antes de incluir instruções adicionais.

## Sobre o projeto

O Auto Clipper V7 explora como combinar descoberta de conteúdo, análise de metadados e processamento de vídeo em um fluxo configurável por nicho. É um projeto de portfólio voltado à automação com Python e ferramentas de mídia.
