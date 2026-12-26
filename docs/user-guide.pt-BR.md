# Guia de uso do Mathix

Tudo sobre *usar* o Mathix que não cabe na página inicial. [English](user-guide.md) · [Voltar ao README](../README.pt-BR.md)

## Edições que o Mathix faz nas suas notas
Na primeira execução o Mathix faz duas perguntas Sim / Não (ou você pula, o que vale como Não). Elas
decidem se o Mathix pode (1) alinhar as colunas de tabelas quando você sai delas e (2) corrigir links
de imagens quando você move uma nota. Com Não, seu texto nunca é mudado sozinho. A barra de status mostra
**Edição automática: ligada / desligada**; clique para revisar. Mude as respostas quando quiser em
Configurações > Comportamento > Edições nas minhas notas. Suas notas continuam arquivos `.md` simples:
o Mathix não acrescenta dados ocultos nem sintaxe especial. O que você mesmo inicia, como Ctrl+Shift+T, sempre funciona.

## Atalhos

| Teclas | O que faz |
| --- | --- |
| Ctrl+N | Nova nota (na pasta selecionada) |
| Ctrl+S | Salvar agora |
| Ctrl+B / Ctrl+I | Negrito / itálico no texto selecionado |
| Ctrl+\ | Mostrar ou ocultar a barra lateral |
| Ctrl+Enter | Desenhar a fórmula sob o cursor na hora |
| Ctrl+E | Alternar entre o editor e a pré-visualização somente leitura (fórmulas e imagens desenhadas). Clicar na pré-visualização volta ao editor naquele ponto (dá para desligar nas Configurações) |
| Ctrl+F | Buscar na nota aberta |
| Ctrl+Shift+F | Buscar em todas as notas |
| Ctrl+Shift+T | Deixar as colunas da tabela Markdown sob o cursor com a mesma largura |
| Ctrl + roda, Ctrl+`+` / `-` / `0` | Aumentar ou diminuir o texto, voltar ao tamanho |
| F2 / Del | Renomear / mover para a lixeira (na barra lateral) |
| Arrastar e soltar | Mover uma nota, imagem ou pasta para outra pasta (na barra lateral) |

## Escrevendo código e imagens

- Código: `` `no texto` `` e blocos com três crases, ou, em teclados onde a crase é tecla morta (como o ABNT2), `'no texto'` e blocos com três apóstrofos. O apóstrofo só começa código depois de espaço ou pontuação, então `it's` e `d'água` continuam texto comum.
- Código colorido: escreva a linguagem depois da cerca de abertura, por exemplo ` ```python ` ou ` ```c ` (também `py`; maiúsculas ou minúsculas). Palavras-chave, textos entre aspas, números, comentários e nomes conhecidos ganham cores, e o texto da nota nunca é alterado. Outras linguagens aparecem como código simples. Num bloco cercado por apóstrofos, uma string `'''` de Python fecharia o bloco; para Python use crases.
- Tabelas: escreva com barras `|`. As linhas de tabela usam fonte de largura fixa, então as barras ficam alinhadas. **Ctrl+Shift+T** com o cursor numa tabela deixa cada coluna tão larga quanto sua maior célula (um único passo de desfazer; barras dentro de `código` ou `$fórmulas$` e `\|` nunca são tratadas como divisão de coluna). Se você permitir (Configurações > Comportamento), quando o cursor sai de uma tabela o Mathix alinha as colunas sozinho (Ctrl+Z desfaz só isso; e o menu de clique direito tem "Formatar tabela"). Texto somente leitura e tabelas dentro de blocos de código nunca são alteradas.
- Imagens: cole com Ctrl+V. O link é relativo à nota, então os arquivos continuam funcionando em qualquer outro programa de Markdown. Os backups incluem as imagens também.

## A barra lateral

- **Mover:** arraste uma nota, imagem ou pasta sobre uma pasta para movê-la para lá (solte no espaço vazio para mover ao nível principal da biblioteca). Nada é sobrescrito: se a pasta já tiver um item com esse nome, aparece uma mensagem e nada se move. Ao mover uma nota, os links das imagens dela são ajustados (`![](Anexos/a.png)` vira `![](../Anexos/a.png)`, e assim por diante) para as figuras continuarem aparecendo.
- **Redimensionar:** arraste a borda direita da barra lateral (o ponteiro vira uma seta dupla). A largura é lembrada.

## Fórmulas

- `$...$` é uma fórmula no meio da linha. O `$` de abertura não é seguido de espaço e o de fechamento não vem depois de espaço, então `custa $5 e $6` não é matemática. `\$` é um cifrão comum.
- `$$...$$` é uma fórmula em destaque e pode ocupar várias linhas.
- Suportado: frações, raízes, potências e índices, somatórios, produtórios, integrais, limites, letras gregas, vetores, `\text{...}`, `\mathbb`, `\mathbf`, e as grades `matrix`, `pmatrix`, `bmatrix`, `Bmatrix`, `vmatrix`, `Vmatrix`, `cases`, `align` e `aligned`.
- Se uma fórmula não puder ser desenhada, o popup mostra o texto bruto. Nada se perde e nenhuma janela de erro aparece.
- Ainda não: grades dentro de grades, `array`, `\left\{ ... \right.` em volta de um bloco `aligned`. Mais detalhes em [`docs/development/formula-rendering.md`](development/formula-rendering.md) (em inglês).

## Esquemas de cores

Em Configurações > Aparência > **Esquema de cores** há cinco visuais prontos, cada um com versão escura e clara: Gruvbox (o padrão), Catppuccin, E-Ink, Ecology Green e Gran Turismo. Escolha um e o Mathix se repinta na hora, antes de apertar OK (Cancelar desfaz). Abaixo, as cores são agrupadas em primárias (fundos e texto), secundárias (botões, linhas, títulos) e destaque (realces e avisos): clique num quadrado para mudar, use o botão **Restaurar** da linha para voltar, ou **Restaurar cores do esquema** para todas. A caixa de busca da janela encontra qualquer opção, toda opção tem uma dica (tooltip) e **Restaurar esta página** devolve uma página aos padrões. As opções ficam em Geral, Aparência, Editor, Comportamento e Backup. A escolha escuro / claro / sistema, logo acima, continua decidindo qual versão você vê.

Um esquema é só um `appearance.toml` completo, então aplicar um **substitui o seu arquivo de aparência**. Se o arquivo tiver edições suas, o Mathix pergunta antes e guarda o arquivo antigo ao lado, como `appearance.toml.bak`. Depois de aplicar, você pode continuar editando o arquivo à mão ("Editar arquivo de aparência"). Para voltar ao padrão, aplique o Gruvbox.

Dá para criar o seu próprio esquema: copie qualquer arquivo de `src/mathix/ui/resources/themes/` (ou o arquivo que o Mathix gera), mude as cores e use como seu `appearance.toml`.

## Animações suaves
Fades, deslizes e o retorno visual dos botões são curtos e discretos. Se preferir uma interface
instantânea, desligue Configurações > Aparência > **Animações suaves**.

## Onde ficam as coisas

| O quê | Onde |
| --- | --- |
| Suas notas | A pasta da biblioteca que você escolheu |
| Backups | `~/.mathix/backups/<biblioteca>/` (fora da biblioteca; dá para mudar nas Configurações) |
| Configurações | `~/.config/mathix/config.json` (Windows: `%APPDATA%\mathix\config.json`) |
| Cores, fontes, tamanhos de título | `appearance.toml`, na mesma pasta das configurações (criado pelo botão nas Configurações) |
| Imagens coladas | A pasta de anexos dentro da sua biblioteca (`Anexos` por padrão) |

## Como restaurar um backup

Os backups são arquivos `.zip` comuns, com suas notas e imagens, em `~/.mathix/backups/<biblioteca>-<código>/`, a menos que você tenha escolhido outra pasta (Configurações > Backup abre a pasta).

1. Feche o Mathix.
2. Escolha o zip pela data e hora no nome.
3. Extraia em uma **pasta nova e vazia**, não por cima da sua biblioteca.
4. Abra o Mathix, use **Abrir biblioteca** e escolha essa pasta. Compare antes de apagar qualquer coisa.

## A partir do código-fonte

Você precisa de **Linux** e **Python 3.11 ou mais novo** (feito e testado no Zorin OS / Ubuntu 24.04).

```bash
sudo apt install python3-venv          # só se o próximo comando reclamar do venv
git clone https://github.com/adamjeiel/mathix.git
cd mathix
python3 -m venv .venv
source .venv/bin/activate
pip install .
mathix
```

Toda vez que abrir um terminal novo, rode `source .venv/bin/activate` dentro da pasta `mathix` antes de usar o `mathix`.

Se o Qt disser que não consegue carregar o plugin de plataforma `xcb`, instale uma biblioteca do sistema que falta e tente de novo:

```bash
sudo apt install libxcb-cursor0
```

**Colocar o Mathix no menu de aplicativos** (só para o seu usuário, sem precisar de administrador):

```bash
mathix --install-desktop      # para desfazer: mathix --uninstall-desktop
```

Outras opções: `mathix --version`, `mathix --help`.
