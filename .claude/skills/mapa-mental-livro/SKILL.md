---
name: mapa-mental-livro
description: "Transforma um LIVRO inteiro (PDF, ePub, fotos ou texto) em mapas mentais coloridos no Mindomo — um mapa de visão geral + 1 a 3 mapas por capítulo — e entrega um PDF único com capa, índice clicável, páginas numeradas e marcadores por capítulo. Também junta num PDF assim os mapas de um livro que já estão no Mindomo. Use quando Luiz enviar um livro (ou capítulos de um livro) e pedir 'mapa mental', 'mapas mentais', 'mindmap' ou 'Mindomo', ou pedir o PDF/índice/capa dos mapas de um livro. Para apostila, slides ou aula avulsa (não livro), use a skill mapa-mental-mindomo."
---

# Livro → mapas mentais no Mindomo → PDF único com capa e índice

Entrega final = **um único PDF** `Mapas_Mentais_<Livro>.pdf`:
1. **Capa** — título, subtítulo, autor, emoji do livro, imagem da capa original (se houver), nº de mapas, data.
2. **Índice** — agrupado por capítulo, com emoji, título do mapa, pontilhado e **nº da página**, cada linha **clicável**.
3. **Mapas em sequência**, um por página A4 (retrato ou paisagem automático), com rodapé "Livro · Cap. N" e "página / total".
4. **Marcadores** (bookmarks) do PDF: Capa, Índice, cada capítulo → seus mapas.

E, no Mindomo, um diagrama por mapa, no mesmo estilo (raiz azul-marinho, ramos coloridos com emoji).

Os scripts ficam em `scripts/`, na pasta desta skill (onde está este SKILL.md). Abaixo, `$SK` = essa pasta `scripts` e `$W` = pasta de trabalho do livro (no Claude Code: scratchpad/`<slug-do-livro>`; no claude.ai: `/home/claude/livro`).

## Regras de conteúdo
1. Tudo em **português do Brasil**, mesmo que o livro esteja em outro idioma (traduzir com precisão).
2. Usar **só o texto impresso**; ignorar anotações/sublinhados à mão.
3. **Plano de mapas** (mostrar a lista ao Luiz só se ele pedir; senão, seguir direto):
   - **1 mapa de visão geral** do livro: o que é, ideia central, autor/origem, estrutura (partes e capítulos), conceitos-chave. Título: `<Livro> (<Autor>): visão geral`, emoji 📘 (ou temático).
   - **1 mapa por capítulo**. Capítulo longo/denso (> ~8 ramos principais ou > ~45 folhas) → dividir em **A/B** (até **C**), por seções do próprio capítulo.
   - Tabelas, glossários e apêndices importantes → mapas próprios (ex.: `Cap. 11 — Tabela: …`, `Glossário — Olhos`), agrupados por tema.
   - Prefácio/introdução curtos entram na visão geral; se forem substanciais, mapa próprio.
4. **Título do mapa** = `Cap. N — <título do capítulo>` (com `A`/`B` e um subtítulo da parte quando dividido: `Cap. 12A — Sistema ósseo: ossos e articulações`). Um emoji temático por mapa (vai na raiz).
5. **Ramos principais** = seções/ideias do capítulo, na ordem do livro (6–9 por mapa). Subtópicos = itens; **no máximo 3 níveis** abaixo da raiz.
6. Preciso e detalhista: tópicos curtos (até ~12 palavras), mantendo **todos os números, doses, datas, nomes de autores/estudos, termos técnicos, condições, contraindicações e avisos**. Citações marcantes entre aspas curtas.
7. **Ícones**: emoji no início de cada ramo principal e de cada subgrupo; nas folhas quando ajudar (1⃣ 2⃣ passos, ✅ indicado, ⛔ contraindicado, ⚠️ aviso, ⭐ ideia-chave).
8. Sem relações, contornos ou resumos no Mindomo, a menos que Luiz peça.
9. Livro grande: trabalhar em lotes de capítulos, mas **sempre acrescentar** ao mesmo `livro.json` e regenerar o PDF inteiro no fim (o PDF é cumulativo: nunca entregar PDFs separados por capítulo).

## Passo a passo

### 0. Preparar
```bash
mkdir -p $W && cd $W
which dot || (apt-get install -y graphviz || (apt-get update && apt-get install -y graphviz))
python3 -c "import pypdf, reportlab, PIL" || pip install pypdf reportlab pillow --break-system-packages
```
(Também precisa da fonte Noto Color Emoji — `fc-list | grep -i emoji`; sem ela os emojis somem do PDF.)

### 1. Ler o livro
- **PDF**: `pdftotext -layout livro.pdf livro.txt`; achar o sumário e os inícios de capítulo (`grep -n -i -E "^ *(cap[íi]tulo|chapter) " livro.txt`). Ler capítulo por capítulo (`sed -n 'a,bp'`). PDF escaneado sem texto → OCR (skill pdf) ou ler as páginas como imagem.
- **Capa**: `pdftoppm -r 80 -f 1 -l 1 -png livro.pdf capa` → renomear para `$W/capa.png` (só se a pág. 1 for de fato a capa).
- **ePub**: `unzip -o livro.epub -d epub/` e ler os `.xhtml` na ordem do `content.opf`.
- **Fotos**: abrir cada uma; ordenar pelas páginas.

### 2. Montar `$W/livro.json`
```json
{
 "livro": {"titulo": "A Metamedicina — Cada sintoma é uma mensagem", "titulo_curto": "A Metamedicina",
           "subtitulo": "Mapas mentais capítulo a capítulo", "autor": "Claudia Rainville",
           "emoji": "📘", "capa": "capa.png"},
 "mapas": [
  {"titulo": "A Metamedicina (Claudia Rainville): visão geral", "emoji": "📘", "grupo": "Visão geral",
   "ramos": [
     ["🔤 O que é a Metamedicina", ["Meta = «ir além» + medicina", "⭐ A única cura autêntica é a autocura"]],
     ["🤝 Papel do terapeuta", [["Perguntas para:", ["1⃣ Buscar a situação", "2⃣ Conectar com a emoção"]], "Clima de confiança"]]
   ]},
  {"titulo": "Cap. 1 — Responsabilizar-nos pela nossa saúde", "emoji": "⚖️", "grupo": "Cap. 1", "ramos": [ ... ]},
  {"titulo": "Cap. 12A — Sistema ósseo: ossos e articulações", "emoji": "🦴", "grupo": "Cap. 12", "ramos": [ ... ]}
 ]
}
```
- Nó com filhos = `["título", [filhos]]`; folha = `"texto"`.
- `grupo` = linha do índice/marcador que agrupa os mapas (`"Cap. 12"` junta 12A e 12B; `"Glossário"`, `"Visão geral"`, `"1ª Parte"`…). Os mapas aparecem no PDF **na ordem da lista**.
- Opcional por mapa: `"img": {"🦴 Ossos": "thumbs/p12.png"}` (miniatura recortada do livro no ramo principal; nunca fotos de rostos de pessoas reais) e `"mindomo": "<link>"` (preenchido no passo 3).
- Se `livro.json` já existir na sessão, **acrescentar** — nunca apagar mapas anteriores.

### 3. Criar no Mindomo (colorido)
Carregar: ToolSearch `select:mcp__Mindomo__create_diagram,mcp__Mindomo__edit_topics` (não usar `build_diagram`: ele ignora estilos).
1. `python3 $SK/mm.py $W` → gera `mm/NN.json` (ramos já com cores, na ordem de `mapas`).
2. `create_diagram {title: "<emoji> <titulo>"}` para cada mapa, em paralelo. Guardar `diagramId`, `rootTopicId` e o link; gravar o link em `"mindomo"` no `livro.json`.
3. Para cada mapa, **uma** chamada `edit_topics {op:"create", diagramId, branches: <conteúdo de mm/NN.json>}`, em paralelo.
4. Estilizar cada raiz: `edit_topics {op:"update", diagramId, topics:[{id: rootTopicId, title: "<emoji> <titulo>", style:{fill:{mode:"solid",color:"#1F2A44",pattern:"flat-border-dropshadow"}, font:{color:"#FFFFFF",bold:true,size:20}}}]}`.

### 4. Gerar o PDF
```bash
python3 $SK/render.py $W        # out/NN.pdf, um por mapa (Graphviz, bilateral, mesmas cores)
python3 $SK/livro_pdf.py $W     # capa + índice + mapas → $W/Mapas_Mentais_<Livro>.pdf
```
Conferir: `pdftoppm -r 40 -png Mapas_Mentais_*.pdf chk` + `montage chk-*.png -tile 6x -geometry +4+4 folha.png` e olhar a folha de contato; dar zoom (`-r 120 -f N -l N`) numa página com números e emojis. Mapa ilegível de tão denso → dividir em A/B no `livro.json` e rodar de novo.

### 5. Entregar
- Enviar **somente** o PDF final (SendUserFile, `display: attach`; no claude.ai, salvar em `/mnt/user-data/outputs/`).
- Resposta curta: nº de mapas e páginas, lista `título → link do Mindomo`, e observações (capítulos divididos, tabelas viradas mapa, trechos ilegíveis). Avisar se algum mapa ficou denso para A4 impresso (oferecer A3).

## Livro que já está no Mindomo (só juntar no PDF)
Quando Luiz pedir "junta / converte os mapas do livro X do Mindomo num PDF":
1. Carregar `mcp__Mindomo__search_diagrams` e `mcp__Mindomo__read_diagram`. Achar os mapas pelo título (`search_diagrams {query: "<palavra do título>"}`; ou `list_diagrams` e filtrar por nome — a saída é grande, filtrar com `jq` no arquivo salvo).
2. `read_diagram` de cada um (em paralelo). Salvar cada resposta JSON em `$W/mindomo/` sem redigitar: no Claude Code, `python3 -I $SK/extract_transcript.py ~/.claude/projects/<projeto>/<sessão>.jsonl $W/mindomo` extrai todas as respostas do registro da sessão (apagar depois as de outros livros); se a ferramenta salvou a saída num arquivo, usar esse arquivo direto.
3. `python3 $SK/from_mindomo.py $W $W/mindomo/*.json` → monta/atualiza `livro.json` (separa o emoji do título, deduz o grupo `Cap. N`, ordena: visão geral → capítulos → resto; mesmo título = substitui).
4. Completar `livro.json → livro` (título, autor, emoji, capa) e conferir a ordem dos mapas; depois passo 4 e 5 acima.

## Observações
- A exportação em PDF do próprio Mindomo devolve Base64 grande demais, sem índice nem numeração; por isso o PDF é gerado localmente a partir da mesma árvore.
- Graphviz: não listar a fonte de emoji no `fontname` (os dígitos somem); o fallback do fontconfig já pega a Noto Color Emoji.
- O nome do arquivo pode ser fixado com `"arquivo": "Nome.pdf"` na raiz do `livro.json`.
